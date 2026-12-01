"""Shared helpers for the site's data loaders. Every number on the site comes from the
tested dbt tables in the warehouse; loaders only select and reshape them."""
from __future__ import annotations

import json
import math
import os
import sys
from pathlib import Path

import duckdb

REPO = Path(__file__).resolve().parents[3]
DB = os.environ.get("SITE_DUCKDB", str(REPO / "warehouse.duckdb"))


def con():
    return duckdb.connect(DB, read_only=True)


def rows(sql: str, params=None) -> list[dict]:
    c = con()
    cur = c.execute(sql, params or [])
    cols = [d[0] for d in cur.description]
    return [dict(zip(cols, r, strict=True)) for r in cur.fetchall()]


def one(sql: str, params=None):
    return con().execute(sql, params or []).fetchone()[0]


def _clean(v):
    if isinstance(v, float) and (math.isnan(v) or math.isinf(v)):
        return None
    if hasattr(v, "isoformat"):
        return v.isoformat()
    if type(v).__name__ == "Decimal":
        return float(v)
    return v


def emit(obj) -> None:
    def walk(o):
        if isinstance(o, dict):
            return {k: walk(v) for k, v in o.items()}
        if isinstance(o, list):
            return [walk(v) for v in o]
        return _clean(o)
    json.dump(walk(obj), sys.stdout, ensure_ascii=False, separators=(",", ":"))

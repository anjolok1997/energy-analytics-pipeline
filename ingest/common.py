"""
Shared download and load helpers used by every source module.

- `fetch()` downloads a file with retries and exponential backoff. It sends the
  last ETag it saw, so an unchanged upstream file isn't downloaded again. It lands
  the file under data/raw/<source>/ and records a sha256 manifest.
- If a download fails and ALLOW_STALE_SOURCES=1 (the site build sets it), `fetch()`
  falls back to the last good copy already landed for that source and marks it
  stale, so one unreachable source doesn't stop the whole build. The site then shows
  a "stale" flag with the date of that copy. Without the variable (Airflow, tests) a
  failed download still fails the step.
- `fetch()` also accepts a local file path instead of a URL. CI uses that to run
  the pipeline on small sample files, without the network.
- `load_table()` replaces a raw table and adds load metadata columns
  (_loaded_at, _source_url, _source_sha256, _source_last_modified) so every row
  can be traced back to the exact file it came from.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import os
import shutil
from dataclasses import asdict, dataclass
from pathlib import Path

import pandas as pd
import requests
from requests.adapters import HTTPAdapter
from sqlalchemy import create_engine, text
from urllib3.util.retry import Retry

REPO_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_RAW_DIR = REPO_ROOT / "data" / "raw"
USER_AGENT = "energy-analytics-pipeline (+https://github.com/anjolok1997/energy-analytics-pipeline)"


class SchemaDriftError(RuntimeError):
    """The source file no longer has the columns this pipeline expects."""


@dataclass
class LandedFile:
    source: str
    url: str
    path: str
    sha256: str
    etag: str | None
    last_modified: str | None
    fetched_at: str
    from_cache: bool
    stale: bool = False
    stale_reason: str | None = None


def allow_stale_default() -> bool:
    return os.environ.get("ALLOW_STALE_SOURCES", "") == "1"


def stale_fallback(source: str, location: str | None, filename: str, reason: str,
                   raw_dir: Path | None = None) -> LandedFile | None:
    """The last good copy landed for `source`, marked stale, or None if there isn't one.
    `location` None accepts any previous location (sources built from an API)."""
    source_dir = Path(raw_dir or DEFAULT_RAW_DIR) / source
    previous = _read_manifest(source_dir)
    target = source_dir / filename
    if not previous or not target.exists() or sha256_of(target) != previous.get("sha256"):
        return None
    if location is not None and previous.get("url") != location:
        return None
    print(f"[ingest] {source}: SOURCE UNAVAILABLE ({reason}); using the last good copy "
          f"from {previous.get('fetched_at')} and marking it stale")
    return LandedFile(**{**previous, "from_cache": True, "stale": True, "stale_reason": reason})


def get_engine(url: str | None = None):
    url = url or os.environ.get("WAREHOUSE_URL", "duckdb:///warehouse.duckdb")
    print(f"[ingest] target warehouse: {url.split('@')[-1]}")
    return create_engine(url)


def make_session(retries: int = 4, backoff: float = 2.0) -> requests.Session:
    """A session that retries timeouts, 429s and 5xx with exponential backoff."""
    retry = Retry(
        total=retries,
        connect=retries,
        read=retries,
        status=retries,
        backoff_factor=backoff,
        status_forcelist=(429, 500, 502, 503, 504),
        allowed_methods=frozenset({"GET", "HEAD"}),
        respect_retry_after_header=True,
        raise_on_status=False,
    )
    session = requests.Session()
    session.mount("https://", HTTPAdapter(max_retries=retry))
    session.mount("http://", HTTPAdapter(max_retries=retry))
    session.headers["User-Agent"] = USER_AGENT
    return session


def sha256_of(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _manifest_path(source_dir: Path) -> Path:
    return source_dir / "manifest.json"


def _read_manifest(source_dir: Path) -> dict | None:
    p = _manifest_path(source_dir)
    return json.loads(p.read_text()) if p.exists() else None


def fetch(
    source: str,
    location: str,
    filename: str,
    raw_dir: Path | None = None,
    session: requests.Session | None = None,
    timeout: int = 120,
    allow_stale: bool | None = None,
) -> LandedFile:
    """Land `location` (an http(s) URL or a local path) under raw_dir/source/filename.
    With allow_stale (default: ALLOW_STALE_SOURCES=1), a failed download returns the
    last good copy marked stale instead of raising, if there is one."""
    if allow_stale is None:
        allow_stale = allow_stale_default()
    source_dir = Path(raw_dir or DEFAULT_RAW_DIR) / source
    source_dir.mkdir(parents=True, exist_ok=True)
    target = source_dir / filename
    now = dt.datetime.now(dt.UTC).isoformat(timespec="seconds")

    if not location.startswith(("http://", "https://")):
        src = Path(location)
        if not src.exists():
            raise FileNotFoundError(f"[ingest] local source file not found: {src}")
        if src.resolve() != target.resolve():
            shutil.copyfile(src, target)
        landed = LandedFile(source, f"file://{src.resolve()}", str(target), sha256_of(target),
                            None, None, now, from_cache=False)
        _manifest_path(source_dir).write_text(json.dumps(asdict(landed), indent=2))
        print(f"[ingest] {source}: using local file {src}")
        return landed

    session = session or make_session()
    previous = _read_manifest(source_dir)
    headers = {}
    if previous and previous.get("url") == location and previous.get("etag") and target.exists():
        headers["If-None-Match"] = previous["etag"]

    print(f"[ingest] {source}: downloading {location}")
    try:
        return _download(source, location, source_dir, target, previous, headers, session, timeout, now)
    except Exception as exc:
        if allow_stale:
            reason = f"{type(exc).__name__}: {str(exc)[:200]}"
            fallback = stale_fallback(source, location, filename, reason, raw_dir)
            if fallback is not None:
                return fallback
        raise


def _download(source, location, source_dir, target, previous, headers, session, timeout, now) -> LandedFile:
    resp = session.get(location, headers=headers, timeout=timeout, stream=True)

    if resp.status_code == 304:
        print(f"[ingest] {source}: unchanged upstream (ETag match), reusing {target.name}")
        landed = LandedFile(**{**previous, "fetched_at": now, "from_cache": True,
                                "stale": False, "stale_reason": None})
        _manifest_path(source_dir).write_text(json.dumps(asdict(landed), indent=2))
        return landed

    resp.raise_for_status()
    tmp = target.with_suffix(target.suffix + ".part")
    with open(tmp, "wb") as f:
        for chunk in resp.iter_content(1 << 20):
            f.write(chunk)
    tmp.replace(target)  # atomic: a failed download never leaves a half file behind

    landed = LandedFile(
        source=source,
        url=location,
        path=str(target),
        sha256=sha256_of(target),
        etag=resp.headers.get("ETag"),
        last_modified=resp.headers.get("Last-Modified"),
        fetched_at=now,
        from_cache=False,
    )
    _manifest_path(source_dir).write_text(json.dumps(asdict(landed), indent=2))
    size = target.stat().st_size
    print(f"[ingest] {source}: landed {target.name} ({size:,} bytes, sha256 {landed.sha256[:12]})")
    return landed


def require_columns(df_columns, expected, source: str) -> None:
    """Fail loudly, with the missing names, if upstream renamed or dropped columns."""
    missing = [c for c in expected if c not in set(df_columns)]
    if missing:
        raise SchemaDriftError(
            f"{source}: {len(missing)} expected column(s) missing from the source file: "
            f"{', '.join(missing)}. The upstream schema has changed; update the column list."
        )


def load_table(df: pd.DataFrame, table: str, engine, landed: LandedFile) -> int:
    """Replace `table` with df plus load-metadata columns. Returns the row count."""
    df = df.copy()
    df["_loaded_at"] = dt.datetime.now(dt.UTC).replace(tzinfo=None)
    df["_source_url"] = landed.url
    df["_source_sha256"] = landed.sha256
    df["_source_last_modified"] = landed.last_modified
    # If the table already exists with the same columns, empty it and append
    # (DELETE + INSERT). That keeps the table, so views built on it survive:
    # Postgres refuses to DROP a table that dbt's staging view depends on.
    # Otherwise drop and recreate. (Not to_sql(if_exists="replace"): it reflects the
    # table, which fails on DuckDB re-runs.) Everything runs in one transaction, so a
    # failed load leaves the previous rows in place.
    try:
        with engine.connect() as conn:
            existing = list(conn.execute(text(f"SELECT * FROM {table} LIMIT 0")).keys())
    except Exception:  # table doesn't exist yet
        existing = None
    with engine.begin() as conn:
        if existing == list(df.columns):
            conn.exec_driver_sql(f"DELETE FROM {table}")
        else:
            conn.exec_driver_sql(f"DROP TABLE IF EXISTS {table}")
        df.to_sql(table, conn, if_exists="append", index=False)
    with engine.connect() as conn:
        n = conn.execute(text(f"SELECT count(*) FROM {table}")).scalar()
    print(f"[ingest] loaded {n:,} rows into '{table}'")
    return n



# --- candidate / promote: only data that passed the quality gate reaches raw_* ---
#
# The orchestrated path (Airflow) never writes an unchecked file into the table
# that dbt's production models read. It loads each new file into
# <table>__candidate, runs the dbt tests against the candidate in a separate
# schema, and only if they all pass promotes the candidate into <table> and
# records the file's sha256 in pipeline_state. "Unchanged" means "same file as the
# last one that PASSED", so a file that failed the gate is re-checked (and fails
# again, visibly) on every run until upstream fixes it.

STATE_TABLE = "pipeline_state"


def candidate_table(table: str) -> str:
    return f"{table}__candidate"


def _ensure_state_table(conn) -> None:
    conn.exec_driver_sql(
        f"CREATE TABLE IF NOT EXISTS {STATE_TABLE} ("
        "source VARCHAR(100), sha256 VARCHAR(64), source_url TEXT, passed_at TIMESTAMP)"
    )


def last_passed_sha256(engine, source: str) -> str | None:
    """sha256 of the last file for `source` that passed the quality gate, if any."""
    with engine.begin() as conn:
        _ensure_state_table(conn)
        row = conn.execute(
            text(f"SELECT sha256 FROM {STATE_TABLE} WHERE source = :s"), {"s": source}
        ).fetchone()
    return row[0] if row else None


def _single_sha(conn, table: str) -> str:
    shas = [r[0] for r in conn.execute(text(f"SELECT DISTINCT _source_sha256 FROM {table}"))]
    if len(shas) != 1:
        raise RuntimeError(f"{table}: expected rows from exactly one source file, found {len(shas)}")
    return shas[0]


def _columns(conn, table: str) -> list[str]:
    return list(conn.execute(text(f"SELECT * FROM {table} LIMIT 0")).keys())


def promote_candidate(engine, table: str, source: str) -> str:
    """Copy <table>__candidate into <table> and record its sha256 as passed, in one
    transaction. Only call this after the quality gate passed. Returns the sha256."""
    cand = candidate_table(table)
    # Compare shapes outside the transaction: a failed lookup (target missing)
    # would abort the transaction on some engines.
    try:
        with engine.connect() as conn:
            same_shape = _columns(conn, table) == _columns(conn, cand)
    except Exception:  # target doesn't exist yet
        same_shape = False
    with engine.begin() as conn:
        _ensure_state_table(conn)
        sha = _single_sha(conn, cand)
        url = conn.execute(text(f"SELECT MIN(_source_url) FROM {cand}")).scalar()
        if same_shape:
            # DELETE + INSERT keeps the table (and any views on it, e.g. Postgres)
            conn.exec_driver_sql(f"DELETE FROM {table}")
            conn.exec_driver_sql(f"INSERT INTO {table} SELECT * FROM {cand}")
        else:
            conn.exec_driver_sql(f"DROP TABLE IF EXISTS {table}")
            conn.exec_driver_sql(f"CREATE TABLE {table} AS SELECT * FROM {cand}")
        conn.execute(text(f"DELETE FROM {STATE_TABLE} WHERE source = :s"), {"s": source})
        conn.execute(
            text(f"INSERT INTO {STATE_TABLE} VALUES (:s, :sha, :url, :ts)"),
            {"s": source, "sha": sha, "url": url,
             "ts": dt.datetime.now(dt.UTC).replace(tzinfo=None)},
        )
    print(f"[ingest] {source}: promoted {cand} -> {table} (sha256 {sha[:12]}), recorded as passed")
    return sha


# --- run triage: facts about every orchestrated step (written by run_step.py) ---

OPS_DDL = [
    "CREATE TABLE IF NOT EXISTS ops_run_steps ("
    "run_id VARCHAR(250), dag_id VARCHAR(250), source VARCHAR(100), step VARCHAR(100), "
    "try_number INTEGER, started_at TIMESTAMP, ended_at TIMESTAMP, exit_code INTEGER, "
    "status VARCHAR(20), cause VARCHAR(50), severity VARCHAR(20), failed_checks TEXT, "
    "error_excerpt TEXT)",
    "CREATE TABLE IF NOT EXISTS ops_dbt_results ("
    "run_id VARCHAR(250), step VARCHAR(100), unique_id VARCHAR(500), resource_type VARCHAR(50), "
    "status VARCHAR(50), failures INTEGER, message TEXT, recorded_at TIMESTAMP)",
    "CREATE TABLE IF NOT EXISTS ops_source_freshness ("
    "source VARCHAR(100), stale BOOLEAN, data_fetched_at VARCHAR(40), stale_reason TEXT, "
    "checked_at TIMESTAMP)",
]


def record_freshness(engine, landed: LandedFile) -> None:
    """One row per source: whether this run used fresh data or a stale last good copy."""
    with engine.begin() as conn:
        conn.exec_driver_sql(OPS_DDL[2])
        conn.execute(text("DELETE FROM ops_source_freshness WHERE source = :s"), {"s": landed.source})
        conn.execute(
            text("INSERT INTO ops_source_freshness VALUES (:s, :stale, :f, :r, :ts)"),
            {"s": landed.source, "stale": bool(landed.stale), "f": landed.fetched_at,
             "r": landed.stale_reason, "ts": dt.datetime.now(dt.UTC).replace(tzinfo=None)},
        )


def ensure_ops_tables(engine) -> None:
    """Create the run-triage tables if missing, so dbt's ops views always have sources."""
    with engine.begin() as conn:
        for ddl in OPS_DDL:
            conn.exec_driver_sql(ddl)

"""
Download and load the raw tables for one source or all of them. All the actual
transformation happens in dbt downstream.

    python ingest/load_sources.py                      # all sources -> raw_* tables
    python ingest/load_sources.py --source owid_co2    # one source

Sources: owid_energy, owid_co2, worldbank, ember, gistemp, noaa_roni. Each one can read a
local file instead of downloading (CI uses the samples in tests/fixtures/): --source-file, or the env vars
OWID_ENERGY_FILE / OWID_CO2_FILE / WORLDBANK_FILE / EMBER_FILE /
GISTEMP_FILE / NOAA_RONI_FILE.

Gated mode (what the Airflow DAGs use), so an unchecked file never replaces data
that passed the tests:

    python ingest/load_sources.py --source owid_co2 --candidate --skip-if-unchanged
        # loads into raw_owid_co2__candidate; exits 99 (skip) only if this exact file
        # (sha256) is the last one that PASSED the quality gate
    ... dbt tests the candidate in a separate schema ...
    python ingest/load_sources.py --source owid_co2 --promote
        # copies the candidate into raw_owid_co2 and records its sha256 as passed

The target warehouse comes from WAREHOUSE_URL (a SQLAlchemy URL): a local DuckDB
file by default, or Postgres.
"""
from __future__ import annotations

import argparse
import os
import sys
import tempfile

import ember
import gistemp
import noaa_roni
import owid_co2
import worldbank

import owid_energy
from common import (
    allow_stale_default,
    candidate_table,
    ensure_ops_tables,
    fetch,
    get_engine,
    last_passed_sha256,
    load_table,
    promote_candidate,
    record_freshness,
    stale_fallback,
)

UNCHANGED_EXIT_CODE = 99
SOURCES = {m.SOURCE: m for m in (owid_energy, owid_co2, worldbank, ember, gistemp, noaa_roni)}


def _land(module, source_file: str | None):
    location = source_file or os.environ.get(module.ENV_FILE)
    if location:
        return fetch(module.SOURCE, location, module.FILENAME)
    if module is worldbank:
        # The API is JSON across several calls: build one tidy CSV, then land it.
        with tempfile.TemporaryDirectory() as tmp:
            built = os.path.join(tmp, module.FILENAME)
            try:
                worldbank.build_csv(built)
            except Exception as exc:
                fallback = allow_stale_default() and stale_fallback(
                    module.SOURCE, None, module.FILENAME, f"{type(exc).__name__}: {str(exc)[:200]}")
                if fallback:
                    return fallback
                raise
            return fetch(module.SOURCE, built, module.FILENAME)
    return fetch(module.SOURCE, module.URL, module.FILENAME)


def load_one(engine, module, *, source_file=None, candidate=False, skip_if_unchanged=False) -> int:
    landed = _land(module, source_file)
    if skip_if_unchanged and last_passed_sha256(engine, module.SOURCE) == landed.sha256:
        print(f"[ingest] {module.SOURCE}: this file (sha256 {landed.sha256[:12]}) already "
              "passed the quality gate and is loaded; nothing to load.")
        return UNCHANGED_EXIT_CODE
    record_freshness(engine, landed)
    for table, df in module.read(landed.path).items():
        print(f"[ingest] {module.SOURCE}: read {len(df):,} rows, {len(df.columns)} columns")
        load_table(df, candidate_table(table) if candidate else table, engine, landed)
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[1])
    parser.add_argument("--source", choices=["all", *SOURCES], default="all")
    parser.add_argument("--source-file", help="load this local file instead of downloading (one source)")
    parser.add_argument("--candidate", action="store_true",
                        help="load into <raw table>__candidate instead of the raw table")
    parser.add_argument("--skip-if-unchanged", action="store_true",
                        help=f"exit {UNCHANGED_EXIT_CODE} if this exact file is the last one that passed")
    parser.add_argument("--promote", action="store_true",
                        help="promote the candidate into the raw table and record it as passed")
    args = parser.parse_args(argv)
    names = list(SOURCES) if args.source == "all" else [args.source]
    if args.source_file and len(names) > 1:
        parser.error("--source-file needs a single --source")
    if (args.candidate or args.promote or args.skip_if_unchanged) and len(names) > 1:
        parser.error("gated mode (--candidate / --skip-if-unchanged / --promote) needs a single --source")

    engine = get_engine()
    ensure_ops_tables(engine)
    if args.promote:
        promote_candidate(engine, SOURCES[names[0]].RAW_TABLE, names[0])
        return 0
    rc = 0
    for name in names:
        rc = load_one(engine, SOURCES[name], source_file=args.source_file,
                      candidate=args.candidate, skip_if_unchanged=args.skip_if_unchanged)
    print("[ingest] done.")
    return rc


if __name__ == "__main__":
    sys.exit(main())

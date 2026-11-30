"""
Download the OWID energy dataset and load a curated raw table. All the actual
transformation happens in dbt downstream.

The target warehouse comes from WAREHOUSE_URL (a SQLAlchemy URL), so the same code
loads a local DuckDB file or a Postgres instance:

    python ingest/load_energy_data.py
    WAREHOUSE_URL=postgresql+psycopg2://energy:energy@localhost:5432/energy \\
        python ingest/load_energy_data.py

Run on a local file instead of downloading (this is what CI does, with the small
sample in tests/fixtures/):

    python ingest/load_energy_data.py --source-file tests/fixtures/owid_energy_sample.csv
    # or: OWID_ENERGY_FILE=tests/fixtures/owid_energy_sample.csv python ingest/load_energy_data.py

Gated mode (what the Airflow DAG uses), so an unchecked file never replaces data
that passed the tests:

    python ingest/load_energy_data.py --candidate --skip-if-unchanged
        # loads into raw_energy__candidate; exits 99 (skip) only if this exact file
        # (sha256) is the last one that PASSED the quality gate
    ... dbt tests the candidate in a separate schema ...
    python ingest/load_energy_data.py --promote
        # copies the candidate into raw_energy and records its sha256 as passed
"""
from __future__ import annotations

import argparse
import os
import sys

import owid_energy
from common import (
    candidate_table,
    fetch,
    get_engine,
    last_passed_sha256,
    load_table,
    promote_candidate,
)

UNCHANGED_EXIT_CODE = 99


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[1])
    parser.add_argument(
        "--source-file",
        default=os.environ.get("OWID_ENERGY_FILE"),
        help="load this local CSV instead of downloading from OWID",
    )
    parser.add_argument(
        "--candidate",
        action="store_true",
        help=f"load into {candidate_table(owid_energy.RAW_TABLE)} instead of {owid_energy.RAW_TABLE}",
    )
    parser.add_argument(
        "--skip-if-unchanged",
        action="store_true",
        help=f"exit {UNCHANGED_EXIT_CODE} without loading if this exact file is the last one "
             "that passed the quality gate",
    )
    parser.add_argument(
        "--promote",
        action="store_true",
        help="promote the candidate table into the raw table and record it as passed (no download)",
    )
    args = parser.parse_args(argv)
    engine = get_engine()

    if args.promote:
        promote_candidate(engine, owid_energy.RAW_TABLE, owid_energy.SOURCE)
        return 0

    landed = fetch(owid_energy.SOURCE, args.source_file or owid_energy.URL, owid_energy.FILENAME)
    if args.skip_if_unchanged and last_passed_sha256(engine, owid_energy.SOURCE) == landed.sha256:
        print(f"[ingest] {owid_energy.SOURCE}: this file (sha256 {landed.sha256[:12]}) already "
              "passed the quality gate and is loaded; nothing to load.")
        return UNCHANGED_EXIT_CODE
    df = owid_energy.read(landed.path)
    print(f"[ingest] read {len(df):,} rows, {len(df.columns)} columns")
    table = candidate_table(owid_energy.RAW_TABLE) if args.candidate else owid_energy.RAW_TABLE
    load_table(df, table, engine, landed)
    print("[ingest] done.")
    return 0


if __name__ == "__main__":
    sys.exit(main())

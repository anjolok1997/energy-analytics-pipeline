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

With --skip-if-unchanged, the script exits with code 99 and loads nothing when the
landed file is byte-identical (same sha256) to the one already in the warehouse.
Airflow treats exit code 99 as "skipped", so nothing downstream runs.
"""
from __future__ import annotations

import argparse
import os
import sys

import owid_energy
from common import fetch, get_engine, load_table, loaded_source_sha256

UNCHANGED_EXIT_CODE = 99


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[1])
    parser.add_argument(
        "--source-file",
        default=os.environ.get("OWID_ENERGY_FILE"),
        help="load this local CSV instead of downloading from OWID",
    )
    parser.add_argument(
        "--skip-if-unchanged",
        action="store_true",
        help=f"exit {UNCHANGED_EXIT_CODE} without loading if the warehouse already has this exact file",
    )
    args = parser.parse_args(argv)

    landed = fetch(owid_energy.SOURCE, args.source_file or owid_energy.URL, owid_energy.FILENAME)
    engine = get_engine()
    if args.skip_if_unchanged and loaded_source_sha256(engine, owid_energy.RAW_TABLE) == landed.sha256:
        print(f"[ingest] {owid_energy.SOURCE}: warehouse already has this file "
              f"(sha256 {landed.sha256[:12]}); nothing to load.")
        return UNCHANGED_EXIT_CODE
    df = owid_energy.read(landed.path)
    print(f"[ingest] read {len(df):,} rows, {len(df.columns)} columns")
    load_table(df, owid_energy.RAW_TABLE, engine, landed)
    print("[ingest] done.")
    return 0


if __name__ == "__main__":
    sys.exit(main())

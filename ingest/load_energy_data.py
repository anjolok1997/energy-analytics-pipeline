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
"""
from __future__ import annotations

import argparse
import os
import sys

import owid_energy
from common import fetch, get_engine, load_table


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[1])
    parser.add_argument(
        "--source-file",
        default=os.environ.get("OWID_ENERGY_FILE"),
        help="load this local CSV instead of downloading from OWID",
    )
    args = parser.parse_args(argv)

    landed = fetch(owid_energy.SOURCE, args.source_file or owid_energy.URL, owid_energy.FILENAME)
    df = owid_energy.read(landed.path)
    print(f"[ingest] read {len(df):,} rows, {len(df.columns)} columns")
    load_table(df, owid_energy.RAW_TABLE, get_engine(), landed)
    print("[ingest] done.")
    return 0


if __name__ == "__main__":
    sys.exit(main())

"""
Backward-compatible entry point (the Makefile and the dbt-docs / refresh workflows
call it).

    python ingest/load_energy_data.py            # loads ALL sources (energy, CO₂, World Bank)
    python ingest/load_energy_data.py --source-file F [--candidate ...]
                                                 # any arguments: OWID energy only

New code should call ingest/load_sources.py directly.
"""
from __future__ import annotations

import sys

import load_sources

UNCHANGED_EXIT_CODE = load_sources.UNCHANGED_EXIT_CODE


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if not argv:
        return load_sources.main([])
    return load_sources.main(["--source", "owid_energy", *argv])


if __name__ == "__main__":
    sys.exit(main())

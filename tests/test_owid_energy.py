"""Tests for the OWID energy source module and the end-to-end ingest on the sample file."""
from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest
from sqlalchemy import create_engine, text

import common
import load_energy_data
import owid_energy

SAMPLE = Path(__file__).parent / "fixtures" / "owid_energy_sample.csv"


def test_read_keeps_only_curated_columns():
    df = owid_energy.read(str(SAMPLE))
    assert list(df.columns) == list(owid_energy.COLUMNS)
    assert "coal_energy_share_pct" not in df.columns


def test_sample_has_countries_and_aggregates():
    df = owid_energy.read(str(SAMPLE))
    assert df["iso_code"].nunique() == 10
    assert {"World", "Europe (Ember)"} <= set(df.loc[df["iso_code"].isna(), "country"])


def test_read_detects_renamed_column(tmp_path):
    df = pd.read_csv(SAMPLE).rename(columns={"renewables_energy_share_pct": "renewables_share_energy"})
    drifted = tmp_path / "drifted.csv"
    df.to_csv(drifted, index=False)
    with pytest.raises(common.SchemaDriftError, match="renewables_energy_share_pct"):
        owid_energy.read(str(drifted))


def test_mapping_targets_are_unique():
    assert len(set(owid_energy.COLUMNS.values())) == len(owid_energy.COLUMNS)


def test_end_to_end_ingest_on_sample(tmp_path, monkeypatch):
    monkeypatch.setenv("WAREHOUSE_URL", f"duckdb:///{tmp_path / 'w.duckdb'}")
    monkeypatch.setattr(common, "DEFAULT_RAW_DIR", tmp_path / "raw")
    assert load_energy_data.main(["--source-file", str(SAMPLE)]) == 0

    engine = create_engine(f"duckdb:///{tmp_path / 'w.duckdb'}")
    with engine.connect() as conn:
        n, shas = conn.execute(
            text("select count(*), count(distinct _source_sha256) from raw_energy")
        ).one()
    assert n == len(pd.read_csv(SAMPLE))
    assert shas == 1


def test_skip_if_unchanged(tmp_path, monkeypatch):
    monkeypatch.setenv("WAREHOUSE_URL", f"duckdb:///{tmp_path / 'w.duckdb'}")
    monkeypatch.setattr(common, "DEFAULT_RAW_DIR", tmp_path / "raw")
    args = ["--source-file", str(SAMPLE), "--skip-if-unchanged"]

    assert load_energy_data.main(args) == 0  # first load
    assert load_energy_data.main(args) == load_energy_data.UNCHANGED_EXIT_CODE  # same file

    changed = tmp_path / "changed.csv"
    pd.read_csv(SAMPLE).head(50).to_csv(changed, index=False)
    assert load_energy_data.main(["--source-file", str(changed), "--skip-if-unchanged"]) == 0


def test_reload_is_idempotent(tmp_path, monkeypatch):
    monkeypatch.setenv("WAREHOUSE_URL", f"duckdb:///{tmp_path / 'w.duckdb'}")
    monkeypatch.setattr(common, "DEFAULT_RAW_DIR", tmp_path / "raw")
    engine = create_engine(f"duckdb:///{tmp_path / 'w.duckdb'}")
    counts = []
    for _ in range(2):
        load_energy_data.main(["--source-file", str(SAMPLE)])
        with engine.connect() as conn:
            counts.append(conn.execute(text("select count(*) from raw_energy")).scalar())
    assert counts[0] == counts[1] == len(pd.read_csv(SAMPLE))

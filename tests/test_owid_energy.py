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
    df = owid_energy.read_frame(str(SAMPLE))
    assert list(df.columns) == list(owid_energy.COLUMNS)
    assert "coal_energy_share_pct" not in df.columns


def test_sample_has_countries_and_aggregates():
    df = owid_energy.read_frame(str(SAMPLE))
    assert df["iso_code"].nunique() == 10
    assert {"World", "Europe (Ember)"} <= set(df.loc[df["iso_code"].isna(), "country"])


def test_read_detects_renamed_column(tmp_path):
    df = pd.read_csv(SAMPLE).rename(columns={"renewables_energy_share_pct": "renewables_share_energy"})
    drifted = tmp_path / "drifted.csv"
    df.to_csv(drifted, index=False)
    with pytest.raises(common.SchemaDriftError, match="renewables_energy_share_pct"):
        owid_energy.read_frame(str(drifted))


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



def _bad_copy(tmp_path):
    bad = tmp_path / "bad.csv"
    d = pd.read_csv(SAMPLE)
    d.loc[(d.iso_code == "DEU") & (d.year == 2020), "renewables_energy_share_pct"] = 140
    d.to_csv(bad, index=False)
    return bad


def _gated_env(tmp_path, monkeypatch):
    monkeypatch.setenv("WAREHOUSE_URL", f"duckdb:///{tmp_path / 'w.duckdb'}")
    monkeypatch.setattr(common, "DEFAULT_RAW_DIR", tmp_path / "raw")
    return create_engine(f"duckdb:///{tmp_path / 'w.duckdb'}")


def test_skip_only_after_the_file_passed(tmp_path, monkeypatch):
    _gated_env(tmp_path, monkeypatch)
    args = ["--source-file", str(SAMPLE), "--candidate", "--skip-if-unchanged"]

    assert load_energy_data.main(args) == 0  # never passed yet: load the candidate
    assert load_energy_data.main(args) == 0  # still not passed (no promote): load again, don't skip
    assert load_energy_data.main(["--promote"]) == 0  # gate passed
    assert load_energy_data.main(args) == load_energy_data.UNCHANGED_EXIT_CODE  # now skip


def test_fail_then_rerun_is_not_skipped(tmp_path, monkeypatch):
    """Regression: a file that failed the gate must be re-checked on the next run,
    not skipped as 'unchanged', and must never reach raw_energy."""
    engine = _gated_env(tmp_path, monkeypatch)
    good = ["--source-file", str(SAMPLE), "--candidate", "--skip-if-unchanged"]
    assert load_energy_data.main(good) == 0
    load_energy_data.main(["--promote"])

    bad = ["--source-file", str(_bad_copy(tmp_path)), "--candidate", "--skip-if-unchanged"]
    assert load_energy_data.main(bad) == 0  # loaded into the candidate; the gate would fail
    # ...gate fails, so no --promote. Next week, same bad file:
    assert load_energy_data.main(bad) == 0  # re-checked, not skipped

    with engine.connect() as conn:
        assert conn.execute(text("select max(renewables_energy_share_pct) from raw_energy")).scalar() <= 100
        assert conn.execute(
            text("select max(renewables_energy_share_pct) from raw_energy__candidate")).scalar() == 140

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

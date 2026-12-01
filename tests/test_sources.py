"""OWID CO₂ and World Bank source modules, on the real-data samples."""
from __future__ import annotations

from pathlib import Path

import ember
import gistemp
import load_sources
import noaa_roni
import owid_co2
import pandas as pd
import pytest
import worldbank
from sqlalchemy import create_engine, text

import common

FIX = Path(__file__).parent / "fixtures"


def test_owid_co2_read_keeps_curated_columns():
    df = owid_co2.read(str(FIX / "owid_co2_sample.csv"))[owid_co2.RAW_TABLE]
    assert list(df.columns) == owid_co2.COLUMNS
    assert "Kosovo" in set(df.country)  # no ISO code in OWID; dbt maps it to XKX


def test_worldbank_read_and_aggregate_flag():
    df = worldbank.read(str(FIX / "worldbank_sample.csv"))[worldbank.RAW_TABLE]
    assert list(df.columns) == worldbank.COLUMNS
    assert set(df.loc[df.is_aggregate, "iso3"]) == {"WLD", "EUU"}
    assert "XKX" in set(df.iso3)


def test_ember_read_keeps_countries_world_and_totals():
    df = ember.read(str(FIX / "ember_sample.csv"))[ember.RAW_TABLE]
    assert set(df.electricity_source) == set(ember.KEEP_SOURCES)  # "Solar" rows dropped
    assert "World" in set(df.area)
    assert {"XKX", "TWN"} <= set(df.iso3.dropna())


def test_gistemp_read_parses_title_line_and_missing_values():
    df = gistemp.read(str(FIX / "gistemp_glb.csv"))[gistemp.RAW_TABLE]
    jd = df[df.period == "J-D"].set_index("year").anomaly_c
    assert jd.index.min() == 1880
    assert 2026 not in jd.index  # incomplete year ("***") is dropped, not zero
    assert set(df.base_period) == {"1951-1980"}


def test_noaa_roni_read():
    df = noaa_roni.read(str(FIX / "noaa_roni.txt"))[noaa_roni.RAW_TABLE]
    assert df.season_index.between(1, 12).all()
    assert df.year.min() == 1950


def test_owid_co2_schema_drift(tmp_path):
    bad = tmp_path / "co2.csv"
    pd.read_csv(FIX / "owid_co2_sample.csv").rename(columns={"consumption_co2": "cons"}).to_csv(bad, index=False)
    with pytest.raises(common.SchemaDriftError, match="consumption_co2"):
        owid_co2.read(str(bad))


class _Resp:
    def __init__(self, payload):
        self.payload = payload

    def raise_for_status(self):
        pass

    def json(self):
        return self.payload


class _Session:
    def get(self, url, timeout=None):
        if "/country?" in url:
            return _Resp([{"pages": 1}, [
                {"id": "FRA", "name": "France", "region": {"value": "Europe & Central Asia"},
                 "incomeLevel": {"value": "High income"}},
                {"id": "WLD", "name": "World", "region": {"value": "Aggregates"},
                 "incomeLevel": {"value": "Aggregates"}},
            ]])
        value = 68e6 if "SP.POP.TOTL" in url else 3.5e12
        return _Resp([{"pages": 1, "lastupdated": "2026-11-11"}, [
            {"countryiso3code": "FRA", "date": "2024", "value": value},
            {"countryiso3code": "WLD", "date": "2024", "value": value * 100},
        ]])


def test_worldbank_build_csv_is_tidy_and_sorted(tmp_path):
    out = tmp_path / "wb.csv"
    worldbank.build_csv(str(out), session=_Session())
    df = pd.read_csv(out)
    assert list(df.columns) == worldbank.COLUMNS
    assert df.loc[df.iso3 == "FRA", "gdp_ppp_const2021"].item() == 3.5e12
    assert bool(df.loc[df.iso3 == "WLD", "is_aggregate"].item()) is True


def test_load_all_sources_from_samples(tmp_path, monkeypatch):
    monkeypatch.setenv("WAREHOUSE_URL", f"duckdb:///{tmp_path / 'w.duckdb'}")
    monkeypatch.setattr(common, "DEFAULT_RAW_DIR", tmp_path / "raw")
    monkeypatch.setenv("OWID_ENERGY_FILE", str(FIX / "owid_energy_sample.csv"))
    monkeypatch.setenv("OWID_CO2_FILE", str(FIX / "owid_co2_sample.csv"))
    monkeypatch.setenv("WORLDBANK_FILE", str(FIX / "worldbank_sample.csv"))
    monkeypatch.setenv("EMBER_FILE", str(FIX / "ember_sample.csv"))
    monkeypatch.setenv("GISTEMP_FILE", str(FIX / "gistemp_glb.csv"))
    monkeypatch.setenv("NOAA_RONI_FILE", str(FIX / "noaa_roni.txt"))
    assert load_sources.main([]) == 0
    engine = create_engine(f"duckdb:///{tmp_path / 'w.duckdb'}")
    with engine.connect() as conn:
        for table in ("raw_energy", "raw_owid_co2", "raw_worldbank", "raw_ember", "raw_gistemp", "raw_noaa_roni", "ops_run_steps", "ops_dbt_results"):
            conn.execute(text(f"select count(*) from {table}")).scalar()

"""
Ember yearly electricity data (bulk CSV, no API key; decision D-O3).

Ember moved its bulk files in 2026; the old Google Cloud Storage URL now returns a
one-line notice pointing to this one. Long format: one row per area, year and
electricity source. We keep countries plus the World row, and only the totals the
marts need (total generation, demand, clean and fossil), to keep the raw table small.

Emissions and intensity are Ember's lifecycle figures (gCO₂e/kWh, MtCO₂e).
Licence: CC BY 4.0 (https://ember-energy.org, site footer). Credit "Ember".
"""
from __future__ import annotations

import pandas as pd

SOURCE = "ember"
URL = "https://files.ember-energy.org/public-downloads/generation/outputs/release_generation_yearly_global.csv"
FILENAME = "ember_yearly.csv"
RAW_TABLE = "raw_ember"
ENV_FILE = "EMBER_FILE"

KEEP_SOURCES = ["Total generation", "Demand", "Clean", "Fossil", "Wind and solar"]
COLUMNS = {
    "Area": "area",
    "ISO 3 code": "iso3",
    "Year": "year",
    "Area type": "area_type",
    "Electricity source": "electricity_source",
    "Generation (TWh)": "generation_twh",
    "Share of generation (%)": "share_of_generation_pct",
    "Emissions (MtCO2e)": "emissions_mtco2e",
    "Emissions intensity (gCO2e/kWh)": "intensity_gco2e_per_kwh",
}


def read(path: str) -> dict[str, pd.DataFrame]:
    from common import require_columns

    header = pd.read_csv(path, nrows=0).columns
    require_columns(header, COLUMNS.keys(), SOURCE)
    df = pd.read_csv(path, usecols=list(COLUMNS), low_memory=False).rename(columns=COLUMNS)
    keep = df.electricity_source.isin(KEEP_SOURCES) & (
        (df.area_type == "Country or economy") | (df.area == "World")
    )
    df = df[keep].sort_values(["area", "year", "electricity_source"]).reset_index(drop=True)
    return {RAW_TABLE: df[list(COLUMNS.values())]}

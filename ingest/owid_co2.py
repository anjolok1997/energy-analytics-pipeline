"""
OWID CO₂ and greenhouse-gas dataset (catalog file, Global Carbon Budget release).

OWID froze its GitHub co2-data CSV in 2026; the maintained file is the catalog one.
Licence: CC BY 4.0 for OWID's own work; underlying series keep their licences
(Global Carbon Project and others; https://github.com/owid/co2-data#license).
"""
from __future__ import annotations

import pandas as pd

SOURCE = "owid_co2"
URL = "https://catalog.ourworldindata.org/emissions/owid_co2/owid_co2.csv"
FILENAME = "owid_co2.csv"
RAW_TABLE = "raw_owid_co2"
ENV_FILE = "OWID_CO2_FILE"

COLUMNS = [
    "country",
    "iso_code",
    "year",
    "population",
    "co2",                         # Mt, fossil fuels + cement, territorial, excl. land use
    "co2_per_capita",              # t per person
    "consumption_co2",             # Mt, trade-adjusted (consumption-based)
    "consumption_co2_per_capita",  # t per person
    "cumulative_co2",              # Mt, since each country's first year of data
]


def read(path: str) -> dict[str, pd.DataFrame]:
    from common import require_columns

    header = pd.read_csv(path, nrows=0).columns
    require_columns(header, COLUMNS, SOURCE)
    return {RAW_TABLE: pd.read_csv(path, usecols=COLUMNS, low_memory=False)[COLUMNS]}

"""
NOAA Climate Prediction Center Relative Oceanic Niño Index (RONI), 3-month seasons.
RONI is NOAA's official ENSO index (NWS Public Information Statement 26-05). CPC says
values may change up to two months after first posting, so staging flags the latest
2 seasons as provisional.

Terms: NWS pages are "in the public domain, unless specifically noted otherwise"
(https://www.weather.gov/disclaimer). Credit: "ENSO index: NOAA Climate Prediction
Center, Relative Oceanic Niño Index (RONI)." No NWS name or logo as branding.
"""
from __future__ import annotations

import pandas as pd

SOURCE = "noaa_roni"
URL = "https://www.cpc.ncep.noaa.gov/data/indices/RONI.ascii.txt"
FILENAME = "roni.txt"
RAW_TABLE = "raw_noaa_roni"
ENV_FILE = "NOAA_RONI_FILE"
SEASONS = ["DJF", "JFM", "FMA", "MAM", "AMJ", "MJJ", "JJA", "JAS", "ASO", "SON", "OND", "NDJ"]


def read(path: str) -> dict[str, pd.DataFrame]:
    from common import require_columns

    df = pd.read_csv(path, sep=r"\s+")
    require_columns(df.columns, ["SEAS", "YR", "ANOM"], SOURCE)
    df = df.rename(columns={"SEAS": "season", "YR": "year", "ANOM": "roni_c"})
    df["season_index"] = df.season.map({s: i + 1 for i, s in enumerate(SEASONS)})
    if df.season_index.isna().any():
        from common import SchemaDriftError
        unknown = sorted(set(df.season[df.season_index.isna()]))
        raise SchemaDriftError(f"{SOURCE}: unknown season labels {unknown}")
    return {RAW_TABLE: df[["year", "season", "season_index", "roni_c"]]}

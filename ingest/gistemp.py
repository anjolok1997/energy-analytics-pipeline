"""
NASA GISS Surface Temperature Analysis (GISTEMP v4), global land-ocean monthly and
annual mean anomalies, °C relative to 1951-1980 (NASA's base period).

Credit, as NASA GISS requests: "NASA's Goddard Institute for Space Studies" (charts:
"NASA GISS/GISTEMP"); cite "GISTEMP Team, <year>: GISS Surface Temperature Analysis
(GISTEMP), version 4. NASA Goddard Institute for Space Studies. Dataset accessed
<date> at https://data.giss.nasa.gov/gistemp/" and Lenssen et al. 2024,
doi:10.1029/2023JD040179. No formal data licence was found, so the repo does not call
it "public domain". No NASA logo, no implied endorsement. Rebasing to 1880-1900 is ours.
"""
from __future__ import annotations

import pandas as pd

SOURCE = "gistemp"
URL = "https://data.giss.nasa.gov/gistemp/tabledata_v4/GLB.Ts+dSST.csv"
FILENAME = "gistemp_glb.csv"
RAW_TABLE = "raw_gistemp"
ENV_FILE = "GISTEMP_FILE"
PERIODS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec", "J-D"]


def read(path: str) -> dict[str, pd.DataFrame]:
    from common import require_columns

    # Line 1 is a title ("Land-Ocean: Global Means"); missing values are "***".
    header = pd.read_csv(path, skiprows=1, nrows=0).columns
    require_columns(header, ["Year", *PERIODS], SOURCE)
    df = pd.read_csv(path, skiprows=1, na_values=["***", "****"])
    long = df.melt(id_vars="Year", value_vars=PERIODS, var_name="period", value_name="anomaly_c")
    long = long.rename(columns={"Year": "year"}).dropna(subset=["anomaly_c"])
    long["base_period"] = "1951-1980"
    return {RAW_TABLE: long.sort_values(["year", "period"]).reset_index(drop=True)}

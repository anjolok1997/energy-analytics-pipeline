"""
World Bank World Development Indicators: population and GDP (PPP, constant 2021
international $), plus the country list (region, income group, aggregate flag).

GDP comes from the World Bank only, so there is one GDP series. The API returns JSON; this
module downloads the three payloads with retries and writes one tidy,
deterministically sorted CSV, which is then landed like any other source file
(sha256, manifest), so "unchanged" detection works the same way.

Licence: CC BY 4.0 with the World Bank's dataset terms
(https://www.worldbank.org/en/about/legal/terms-of-use-for-datasets).
"""
from __future__ import annotations

import pandas as pd

SOURCE = "worldbank"
FILENAME = "worldbank_wdi.csv"
RAW_TABLE = "raw_worldbank"
ENV_FILE = "WORLDBANK_FILE"

API = "https://api.worldbank.org/v2"
INDICATORS = {
    "SP.POP.TOTL": "population",
    "NY.GDP.MKTP.PP.KD": "gdp_ppp_const2021",
}
YEARS = "1990:2025"
COLUMNS = [
    "iso3", "country_name", "region", "income_group", "is_aggregate",
    "year", "population", "gdp_ppp_const2021",
]


def _get_all(session, url: str) -> tuple[dict, list]:
    resp = session.get(url, timeout=120)
    resp.raise_for_status()
    meta, rows = resp.json()
    if int(meta.get("pages", 1)) > 1:
        raise RuntimeError(f"World Bank API returned {meta['pages']} pages for {url}; raise per_page")
    return meta, rows or []


def build_csv(path: str, session=None) -> dict:
    """Download the indicators + country list and write the tidy CSV to `path`."""
    from common import make_session

    session = session or make_session()
    _, countries = _get_all(session, f"{API}/country?format=json&per_page=1000")
    meta = pd.DataFrame(
        {
            "iso3": c["id"],
            "country_name": c["name"],
            "region": c["region"]["value"].strip(),
            "income_group": c["incomeLevel"]["value"].strip(),
            "is_aggregate": c["region"]["value"].strip() == "Aggregates",
        }
        for c in countries
    )
    frames, info = [], {}
    for code, name in INDICATORS.items():
        m, rows = _get_all(
            session, f"{API}/country/all/indicator/{code}?format=json&per_page=20000&date={YEARS}"
        )
        info[code] = m.get("lastupdated")
        frames.append(pd.DataFrame(
            {"iso3": r["countryiso3code"], "year": int(r["date"]), name: r["value"]}
            for r in rows if r["countryiso3code"]
        ).set_index(["iso3", "year"]))
    values = pd.concat(frames, axis=1).reset_index()
    df = meta.merge(values, on="iso3", how="inner")
    df = df[COLUMNS].sort_values(["iso3", "year"]).reset_index(drop=True)
    df.to_csv(path, index=False)
    print(f"[ingest] worldbank: {df.iso3.nunique()} entities, {len(df):,} rows, lastupdated {info}")
    return info


def read(path: str) -> dict[str, pd.DataFrame]:
    from common import require_columns

    header = pd.read_csv(path, nrows=0).columns
    require_columns(header, COLUMNS, SOURCE)
    return {RAW_TABLE: pd.read_csv(path)[COLUMNS]}

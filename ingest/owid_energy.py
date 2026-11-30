"""
OWID energy dataset: where it lives and which columns we keep.

OWID moved this dataset to its data catalog in 2026 and froze the old GitHub CSV.
The new file measures primary energy as "total energy supply" instead of the old
substitution method, and renames most columns (OWID publishes the mapping at
COLUMN_MAPPING_URL). See docs/changes/owid-catalog-migration.md.

Licence: CC BY 4.0 for OWID's own work; third-party series keep their original
licences (https://github.com/owid/energy-data#license).
"""
from __future__ import annotations

import pandas as pd

SOURCE = "owid_energy"
URL = "https://catalog.ourworldindata.org/energy/owid_energy/owid_energy.csv"
COLUMN_MAPPING_URL = "https://catalog.ourworldindata.org/energy/owid_energy/column_mapping.csv"
LEGACY_URL = "https://raw.githubusercontent.com/owid/energy-data/master/owid-energy-data.csv"
FILENAME = "owid_energy.csv"
RAW_TABLE = "raw_energy"

# New catalog column name -> legacy name, for reference (from COLUMN_MAPPING_URL).
COLUMNS = {
    "country": "country",
    "iso_code": "iso_code",
    "year": "year",
    "population": "population",
    "gdp": "gdp",
    "electricity_generation_twh": "electricity_generation",
    "electricity_demand_twh": "electricity_demand",
    "electricity_demand_per_capita_kwh": "electricity_demand_per_capita",
    "total_energy_per_capita_kwh": "energy_per_capita",
    "total_energy_per_gdp_kwh_per_dollar": "energy_per_gdp",
    "electricity_emissions_mtco2eq": "greenhouse_gas_emissions",
    "electricity_carbon_intensity_gco2eq_per_kwh": "carbon_intensity_elec",
    # shares of primary energy (total energy supply in the new method)
    "renewables_energy_share_pct": "renewables_share_energy",
    "low_carbon_energy_share_pct": "low_carbon_share_energy",
    "fossil_fuels_energy_share_pct": "fossil_share_energy",
    "solar_energy_share_pct": "solar_share_energy",
    "wind_energy_share_pct": "wind_share_energy",
    # shares of electricity generation
    "renewables_electricity_share_pct": "renewables_share_elec",
    "low_carbon_electricity_share_pct": "low_carbon_share_elec",
    "fossil_fuels_electricity_share_pct": "fossil_share_elec",
}


ENV_FILE = "OWID_ENERGY_FILE"


def read_frame(path: str) -> pd.DataFrame:
    """Read the landed CSV, keeping only the curated columns (fails on schema drift)."""
    from common import require_columns

    header = pd.read_csv(path, nrows=0).columns
    require_columns(header, COLUMNS.keys(), SOURCE)
    df = pd.read_csv(path, usecols=list(COLUMNS), low_memory=False)
    return df[list(COLUMNS)]


def read(path: str) -> dict[str, pd.DataFrame]:
    return {RAW_TABLE: read_frame(path)}

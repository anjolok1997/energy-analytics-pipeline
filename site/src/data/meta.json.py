"""Data years per source and the build date, shown in footers and on every page."""
import datetime as dt

from _lib import emit, one

emit({
    "built": dt.date.today().isoformat(),
    "co2_year": one("select max(year) from stg_owid_co2 where co2_mt is not null"),
    "consumption_year": one("select max(year) from stg_owid_co2 where consumption_co2_mt is not null"),
    "gdp_year": one("select max(year) from stg_worldbank where gdp_ppp_const2021 is not null"),
    "power_year": one("select max(window_end) from mart_power_carbon_intensity"),
    "energy_year": one("select max(year) from stg_energy where renewables_share_pct is not null"),
    "temperature_year": one("select max(year) from mart_warming_context"),
    "ember_release": one("select max(_source_last_modified) from raw_ember"),
    "universe": one("select count(*) from int_country_conformed where in_universe"),
    "window_start": 2010,
    "sensitivity_start": 2015,
})

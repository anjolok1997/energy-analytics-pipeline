# Data sources, credits and licences

All data in this project is real and public. The Apache-2.0 licence in [LICENSE](LICENSE)
covers this repository's **code only**; each data source keeps its own terms, listed
below. Licences were checked against each source's own pages by the project's Climate
Researcher on 30 Nov and 1 Dec 2026.

Changes made by this project apply to every source: rows filtered to real countries,
columns renamed and typed, values aggregated, trend-fitted and ranked. No source endorses
this project.

| Source | Used for | Licence / terms | Credit |
|---|---|---|---|
| **Our World in Data, Energy** (catalog file `owid_energy.csv`) | energy mix, renewables' share of total energy supply | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/); third-party series keep their original licences ([terms](https://github.com/owid/energy-data#license)) | "Our World in Data" |
| **Our World in Data, CO₂ and Greenhouse Gas Emissions** (catalog file `owid_co2.csv`; Global Carbon Budget 2026 release) | fossil CO₂, territorial and consumption-based; cumulative CO₂; population | CC BY 4.0; third-party series keep their licences ([terms](https://github.com/owid/co2-data#license)) | "Global Carbon Project via Our World in Data" |
| **World Bank, World Development Indicators** (API: `SP.POP.TOTL`, `NY.GDP.MKTP.PP.KD`; country list) | population; GDP, PPP, constant 2021 international $; region and income group | CC BY 4.0 with the [World Bank's dataset terms](https://www.worldbank.org/en/about/legal/terms-of-use-for-datasets) | "World Bank, World Development Indicators" |
| **Ember – Yearly Electricity Data** (the release current at build time; its file date is on the Data health page; https://ember-energy.org/data/) | electricity generation; lifecycle power-sector emissions and carbon intensity (gCO₂e/kWh) | [CC BY 4.0](https://ember-energy.org/creative-commons/). Ember's logo isn't used (it needs permission) | "Source: Ember, Yearly Electricity Data (CC BY 4.0)". Filtered, aggregated and trend-fitted by this project; values are lifecycle gCO₂e/kWh |
| **NASA GISS Surface Temperature Analysis (GISTEMP v4)** (`GLB.Ts+dSST.csv`) | global mean surface temperature anomaly | No formal data licence was found, so it isn't called "public domain" here. NASA asks to be acknowledged as the source ([guidelines](https://www.nasa.gov/nasa-brand-center/images-and-media/)). No NASA logo; no implied endorsement | Charts: "NASA's Goddard Institute for Space Studies" / "NASA GISS/GISTEMP". Citation: GISTEMP Team, 2026: GISS Surface Temperature Analysis (GISTEMP), version 4. NASA Goddard Institute for Space Studies. Dataset accessed on the build date shown on the Data health page, at https://data.giss.nasa.gov/gistemp/. And: Lenssen, N., et al., 2024: A NASA GISTEMPv4 Observational Uncertainty Ensemble. *J. Geophys. Res. Atmos.*, 129(17), e2023JD040179, doi:10.1029/2023JD040179. **Shifted by this project** from NASA's 1951–1980 base to the 1880–1900 average |
| **NOAA Climate Prediction Center, Relative Oceanic Niño Index (RONI)** (`RONI.ascii.txt`) | El Niño / La Niña phase | Public domain per the [NWS disclaimer](https://www.weather.gov/disclaimer); no NWS name or logo used as branding; no implied endorsement | "ENSO index: NOAA Climate Prediction Center, Relative Oceanic Niño Index (RONI)." The latest 2 seasons are provisional |

## Hand-checked facts on the Climate context page

The Climate context page quotes figures (numbers only, no charts or images) from IPCC
reports, Copernicus C3S, Copernicus Marine, the Global Carbon Budget, UNEP's Emissions Gap
Report, World Weather Attribution, Ember's Global Electricity Review, NOAA's ENSO
discussion and peer-reviewed papers. Each figure carries its source, its "as of" date and
a link on the page, and is re-checked by hand. Reuse rights for these organisations'
charts and images were not checked, so none are reproduced.

## Earlier data

Until November 2026 the pipeline used OWID's legacy energy CSV, which OWID no longer
updates. See [docs/changes/owid-catalog-migration.md](docs/changes/owid-catalog-migration.md).

# Test fixtures

`owid_energy_sample.csv` holds the rows of OWID's catalog energy file
(https://catalog.ourworldindata.org/energy/owid_energy/owid_energy.csv, last
modified 2026-09-30) for 10 countries (DEU, CHN, IND, GBR, BRA, USA, CAN, NOR, DNK,
FRA) plus two aggregates (World, Europe (Ember)) that staging must filter out,
for the years 1995–2025. It keeps the 20 columns the pipeline uses plus two it
ignores, with values unchanged.

CI runs the whole pipeline on this file so builds don't depend on the network.

Data: Our World in Data, licensed CC BY 4.0. Third-party series keep their
original licences; see https://github.com/owid/energy-data#license.

`owid_co2_sample.csv` holds rows of OWID's catalog CO₂ file
(https://catalog.ourworldindata.org/emissions/owid_co2/owid_co2.csv, last modified
2026-11-10; Global Carbon Budget 2026 release) for the same 10 countries, plus Taiwan,
Venezuela and Kosovo (the known edge cases: no World Bank data, no World Bank GDP, no
ISO code in OWID) and two aggregates (World, Europe), for 2005–2025. It keeps the
columns the pipeline uses plus one it ignores, with values unchanged. Data: Our World
in Data / Global Carbon Project, CC BY 4.0.

`worldbank_sample.csv` is the tidy file `ingest/worldbank.py` builds from the World
Bank API (`lastupdated` 2026-11-11), for the same countries plus Kosovo (XKX),
Venezuela and two aggregates (World, European Union), 2005–2025. Data: World Bank
World Development Indicators, CC BY 4.0 with the World Bank's dataset terms.

`ember_sample.csv` holds rows of Ember's yearly electricity file
(https://files.ember-energy.org/public-downloads/generation/outputs/release_generation_yearly_global.csv,
last modified 2026-11-17) for the same countries plus Kosovo, Taiwan, Venezuela and
the World row, 2005–2025, for the electricity sources the pipeline keeps plus one it
ignores (Solar), all columns and values unchanged. Data: Ember, CC BY 4.0.

`gistemp_glb.csv` is NASA GISS GISTEMP v4 `GLB.Ts+dSST.csv`
(https://data.giss.nasa.gov/gistemp/tabledata_v4/GLB.Ts+dSST.csv, last modified
2026-11-10), complete and unchanged (it's small). Credit: NASA's Goddard Institute for
Space Studies; GISTEMP Team, 2026, accessed 2026-12-01; Lenssen et al. 2024.

`noaa_roni.txt` is NOAA CPC's RONI file
(https://www.cpc.ncep.noaa.gov/data/indices/RONI.ascii.txt, read 2026-12-01),
complete and unchanged. NOAA Climate Prediction Center; public domain per weather.gov.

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

# Switch to OWID's catalog energy file (Nov 2026)

## What changed upstream
In 2026, OWID froze its GitHub energy CSV (`owid/energy-data/.../owid-energy-data.csv`) and
labelled it "Legacy dataset — no longer updated". The maintained file is now
`https://catalog.ourworldindata.org/energy/owid_energy/owid_energy.csv`
(this run used the file last modified 2026-09-30).

The new file differs in two ways:

1. **Column names.** Most columns are renamed, for example `renewables_share_energy` →
   `renewables_energy_share_pct` and `greenhouse_gas_emissions` → `electricity_emissions_mtco2eq`.
   OWID publishes the mapping in
   [`column_mapping.csv`](https://catalog.ourworldindata.org/energy/owid_energy/column_mapping.csv);
   `ingest/owid_energy.py` keeps the columns this pipeline uses, with their legacy names alongside.
2. **How primary energy is measured.** The Energy Institute, OWID's main source, dropped the
   "substitution method", which counted renewable and nuclear electricity as the fossil fuel it
   replaces. The new data uses the physical energy content method ("total energy supply").
   Solar, wind and hydro are now counted at their actual output: OWID's example is that
   100 TWh of solar counts as 100 TWh of primary energy, not 250 TWh. Nuclear is still converted
   at about 33% efficiency (100 TWh ≈ 300 TWh of primary energy), and geothermal, concentrating
   solar and biomass keep a heat-input conversion. OWID notes that in most cases the fossil share
   rises as a result. Low-carbon shares therefore fall much less than renewables shares, and
   nuclear shares rise: France's nuclear share of primary energy is 37.4% (2024, legacy file)
   vs 46.1% (2024) and 47.1% (2025) in the catalog file.
   Source: [How primary energy is measured has changed across our charts](https://ourworldindata.org/primary-energy-measurement-change).

The figures are **not comparable** with the old file. Nothing here is a pipeline error.

## Effect on the leaderboard
The leaderboard's method is unchanged: it ranks the change in renewables' share of primary energy from
2000 to each country's latest year. Comparison of the same models run on both files on 2026-11-30:

| | Legacy file | Catalog file |
|---|---|---|
| Countries ranked | 79 | 79 |
| Latest year | 2024 | 2025 |
| Average latest renewables share, ranked countries | 17.4% | 11.8% |
| Median rank change | — | 5 places: about 4 from the method change, 2 from the extra data year (see below) |
| Top 15 overlap | — | 12 of 15 |

Left the top 15: Chile, Greece, Netherlands. Entered: New Zealand, Brazil, Latvia.

Spot-check countries (renewables' share of primary energy, %):

| Country | Rank old → new | 2000 old → new | Latest old → new | Change (pts) old → new |
|---|---|---|---|---|
| Denmark | 1 → 1 | 6.8 → 3.6 | 41.7 → 33.9 | +35.0 → +30.4 |
| United Kingdom | 6 → 6 | 1.1 → 0.7 | 21.3 → 14.9 | +20.2 → +14.2 |
| Germany | 4 → 7 | 2.7 → 1.2 | 24.0 → 15.2 | +21.2 → +14.0 |
| Brazil | 33 → 9 | 40.9 → 22.8 | 49.6 → 36.1 | +8.7 → +13.3 |
| China | 20 → 27 | 5.3 → 2.0 | 17.5 → 9.2 | +12.1 → +7.2 |
| United States | 35 → 44 | 3.9 → 2.4 | 12.1 → 7.2 | +8.2 → +4.9 |
| India | 51 → 52 | 6.0 → 2.4 | 9.1 → 5.5 | +3.1 → +3.1 |
| Canada | 75 → 59 | 28.5 → 13.0 | 27.2 → 14.3 | −1.4 → +1.3 |

"Latest" is 2024 in the old file and 2025 in the new one, so part of each difference is one extra
year of data.

### Method change vs extra year
Holding the end year at 2024 on the catalog file separates the two effects:

- **Median rank change:** about 4 places from the method change alone (legacy → catalog, both
  ending 2024), and about 2 places from adding 2025 (catalog 2024 → catalog 2025).
- **Colombia**, the largest mover: 76 (legacy, 2024) → **56** (catalog, 2024) → **36** (catalog,
  2025). The method moves it 20 places and one extra year another 20.

A ranking that compares two single years is sensitive to one more year of data. That is why the
planned marts (PR 3) use a 2010 window with trend fits instead.

### Why ranks moved
Almost every latest share is lower (72 of 79 countries). Seven are higher: Iceland (80.5 → 84.7),
New Zealand (42.6 → 50.5), the Philippines (12.8 → 19.1), Indonesia (11.0 → 11.7), Thailand,
Hong Kong, and Trinidad and Tobago. Most of these have large geothermal output.

There are three effects:

- **Wind and solar count about 2.5× less**, so countries that grew through them gain fewer points
  and drop. Germany goes from +21.2 to +14.0 points (rank 4 → 7). Greece, the Netherlands and
  Chile leave the top 15. China goes 20 → 27, the United States 35 → 44.
- **Hydro also counts less, so a falling hydro share costs fewer points.** These countries rise
  because they lose less, not because hydro counts more.
- **Geothermal, biomass and nuclear keep a heat-input conversion**, so countries growing those gain
  relatively. New Zealand's other renewables, mostly geothermal (the per-source split isn't
  checked), rank 38 → 2. Brazil's biofuels rank 33 → 9.

Per-fuel change in share of primary energy, 2000 → latest year, percentage points (legacy →
catalog). Computed from both OWID files on 2026-11-30; the figures match the Climate Researcher's
independent check:

| Country | Rank | Hydro | Wind | Solar | Other renewables¹ | Biofuels |
|---|---|---|---|---|---|---|
| Colombia | 76 → 36 | −5.8 → +1.6 | +0.1 → 0.0 | +1.3 → +0.9 | +0.5 → +0.7 | +1.8 → +2.6 |
| Norway | 61 → 30 | −6.7 → +0.3 | +6.6 → +4.6 | +0.3 → +0.2 | −0.1 → 0.0 | +0.9 → +1.7 |
| Canada | 75 → 59 | −5.8 → −1.6 | +3.0 → +1.6 | +0.6 → +0.3 | 0.0 → 0.0 | +0.8 → +1.1 |
| New Zealand | 38 → 2 | −5.3 → −2.8 | +4.0 → +1.4 | +0.6 → +0.4 | +7.9 → +23.7 | 0.0 → 0.0 |
| Brazil | 33 → 9 | −10.3 → −4.4 | +6.9 → +3.7 | +4.5 → +2.8 | +3.7 → +4.7 | +3.8 → +6.5 |
| Germany | 4 → 7 | 0.0 → 0.0 | +10.1 → +4.6 | +5.7 → +3.3 | +4.6 → +5.0 | +0.9 → +1.2 |

¹ OWID's "other renewables including bioenergy" (geothermal, biomass and others; the
per-source split isn't checked). Biofuels (liquid transport fuels) are a separate OWID column.
The five columns add up to OWID's renewables total, so each row sums to that country's change in
the leaderboard, up to rounding (Brazil, catalog: −4.4 + 3.7 + 2.8 + 4.7 + 6.5 = +13.3).

## What else this PR adds
- Electricity-generation shares (`renewables_electricity_share_pct`, low-carbon, fossil) and
  electricity carbon intensity are now in `stg_energy` and `fct_country_energy`. The dashboard can
  then say "electricity" only when it means electricity.
- The legacy URL stays in `ingest/owid_energy.py` (`LEGACY_URL`) for reference only.

## Still to update
- The Metabase screenshots from the legacy file were removed in December 2026 (they showed
  retired figures); the README now shows screenshots of the Decoupling Watch site.
- The hero chart (`dashboard/decarbonization_leaderboard.png`) and
  `briefings_output/sample_briefings.md` **were** regenerated from the new file. The chart is
  labelled "share of total energy supply (OWID's 2026 method)". The briefings quote the fossil
  share of *electricity* next to electricity TWh, and no longer use "rapid / steady / slow
  shift" labels, whose thresholds were set for the old method.
- The Metabase overview title changes from "Global electricity & the shift to renewables" to
  "Renewables' share of total energy" in `build_dashboard.py`.
- `energy_intensity_kwh_per_dollar` and `gdp` come from OWID's Maddison GDP series (2011
  international-$, ends 2022). They're labelled as such in the dbt docs and won't be used on the
  planned site, which uses World Bank GDP.

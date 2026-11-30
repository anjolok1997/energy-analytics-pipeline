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
   100 TWh of solar counts as 100 TWh of primary energy, not 250 TWh. OWID notes that in most
   cases the fossil share rises as a result.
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
| Median rank change | — | 5 places (largest: Colombia, 76 → 36) |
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

Reading it: every share is lower, so the "points gained" are smaller too. Countries with a lot of
hydro (New Zealand, Brazil, Norway, Colombia) move up the ranking. This note doesn't attempt a full
explanation of why each country moved; that needs a per-fuel breakdown, which is planned for the
methods notes.

## What else this PR adds
- Electricity-generation shares (`renewables_electricity_share_pct`, low-carbon, fossil) and
  electricity carbon intensity are now in `stg_energy` and `fct_country_energy`. The dashboard can
  then say "electricity" only when it means electricity.
- The legacy URL stays in `ingest/owid_energy.py` (`LEGACY_URL`) for reference only.

## Still to update
- `dashboard/screenshots/*.png` are from a local Metabase run on the **legacy** file. They aren't
  regenerated here (that needs a local Docker run); the README says so.
- The hero chart (`dashboard/decarbonization_leaderboard.png`) and
  `briefings_output/sample_briefings.md` **were** regenerated from the new file.

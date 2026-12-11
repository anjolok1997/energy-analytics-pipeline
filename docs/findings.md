# Findings

[← Back to README](../README.md)

Eight findings, computed from the full real data (the Findings page on the site shows the build date). Fossil CO₂ (fossil
fuels + cement), excluding land use; the latest year (2025) is preliminary. GDP is World Bank
PPP, constant 2021 $. A trend is the average yearly change, fitted through every year in the
window (a log-linear fit), with a ±0.5 %/yr "flat" band. The 95% range is a statistical
range for the underlying yearly change: it reflects year-to-year noise, not errors in the source data. Robust means the same result with a second
fitting method and a 2015 start, and no trend within 0.1 %/yr of a group line.

The build compares every number below with the values last reviewed
(`dbt/seeds/reviewed_findings.csv`) and fails if any has moved.

| # | Finding | Value |
|---|---|---|
| F1 | **Counting trade shrinks decoupling, but it depends on the United States.** Among the 115 countries with both production- and consumption-based CO₂ data, those that decoupled absolutely over 2010–2024 emitted 23.6% of the group's production-based CO₂; on a consumption basis, 15.7%. Not robust: US consumption-based CO₂ fell 0.48% a year, within 0.1 of the 0.5% cut-off; if it counted as absolute decoupling, the figures would be 23.6% vs 30.9% and the result would reverse | 23.6% → 15.7% |
| F2 | **Trade may change who counts as decoupled.** 11 of the 32 countries that decoupled absolutely on a production basis didn't on a consumption basis (6 moved to *flat emissions*, 2 to *relative*, 3 to *coupled*); 6 went the other way. None of the 11 is robust Of those 6, two (Cyprus and Uruguay) have a 95% range for their CO₂-including-imports trend that crosses zero, so we can't be sure their CO₂ fell. | 11 of 32 |
| F3 | **% leaders aren't tonnage leaders.** The 10 fastest CO₂ cutters in %/yr and the 10 biggest cutters in tonnes (2010–2025) share only 4 countries | 4 of 10 |
| F4 | **Hardly anyone cuts at the 1.5 °C pace.** Only 1 of 159 countries (Estonia, −6.4 %/yr) cut CO₂ as fast as the global average 1.5 °C pathway (about −5.8 %/yr; our arithmetic from the IPCC's 48% cut). A global average, not a national fair share | 1 of 159 |
| F5 | **The world's power got cleaner, but emitted more.** Power-sector carbon intensity barely changed in 2010–2015 (−0.4 %/yr), then fell 1.4 %/yr in 2015–2025, while power-sector emissions still rose 1.4 %/yr | −1.4 %/yr |
| F6 | **Cleaner electricity, yet power emissions rising** (the Overview's lead). In 21 of 126 countries generating ≥ 5 TWh (17 statistically clear), electricity got cleaner per kWh from 2010 to the latest year (2024 or 2025) while power-sector emissions rose. Grids at least 95% clean (Ethiopia, DR Congo) are left out: their lifecycle-emissions rise comes from generating more clean power, not fossil power. Named (robust in both windows, not near the cut-off): China, Mexico, Turkey, Malaysia, Mongolia, Senegal. Not ranked: 32 under 5 TWh plus 1 with no Ember data | 21 of 126 |
| F7 | **Countries whose share of CO₂ is larger than their share of people.** Countries whose share of world CO₂ exceeds their share of people hold 36% of people and emit 75% of fossil CO₂ (production, 2025, preliminary) | 36% of people, 75% of CO₂ |
| F8 | **The warmest years are all recent.** In NASA GISTEMP, the 11 warmest years since 1880 are all 2015 or later; 2025 was 1.41 °C above the 1880–1900 average (our rebasing) and the 2nd warmest year. Copernicus (ERA5) ranks 2025 3rd; the datasets differ slightly. Context, not cause | 11 warmest years: all since 2015 |

Methods, definitions and caveats are on the site's Methods page and in
[docs/changes/](changes/).

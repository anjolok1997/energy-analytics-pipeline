---
title: Methods & caveats
---

```js
import {plainWords} from "./components/common.js";
const meta = FileAttachment("data/meta.json").json();
```

# Methods & caveats

<p class="q">How each number is made, what it covers, and what it doesn't.</p>

${plainWords()}

<details class="more"><summary>Shared rules</summary>

| Item | Rule |
|---|---|
| Countries | Real countries only (3-letter ISO code), matched to the World Bank list; Kosovo via XKX |
| Ranking universe | ≥ 1M people in 2010 and data for ≥ 80% of the window's years; every ranking shows "N ranked / M excluded (why)" |
| Window | 2010 → latest year all metrics on the page share; 2015 → latest as the second view |
| Trend | Log-linear slope over all years, %/yr, with a 95% interval; checked with Theil–Sen (a second way of fitting the trend, less swayed by unusual years) and 3-year end averages |
| Flat band | ±0.5 %/yr counts as "flat" (a judgement call; the Tapio elasticity is shown so you can set your own) |
| Power rankings | Only countries generating ≥ 5 TWh in their latest year with data; smaller ones are listed but not ranked |
| No GDP | Taiwan and Venezuela: "n/a: no World Bank GDP"; their CO₂ is still ranked |
| World total | Sum of countries, so it excludes international aviation and shipping |
| Data year | Every number shows the data year of its own source |
| Latest CO₂ year | Preliminary: the Global Carbon Project usually revises the latest year in its next release |
| Electricity shares | Capped at 100%: Ember rounds each source's share, so a fully clean grid can add up to slightly over 100% |
| Cleaner grids, rising emissions (F6) | Grids at least 95% clean in their latest year are left out: Ember's lifecycle emissions include building and running hydro and nuclear plants, so their small rise isn't fossil power |
| Borderline countries (F1) | If moving one borderline country to the other group would reverse this finding, we say so next to the number. Borderline means within 0.1 %/yr of a group line |

</details>

<details class="more"><summary>Decoupling groups (Q2)</summary>

GDP trend *g* and CO₂ trend *c* over the same window, each a log-linear trend in %/yr; flat band *b* = 0.5 %/yr. Every country falls in exactly one group, separately for each of the two counts of CO₂.

| # | Class | Rule |
|---|---|---|
| 1 | **Absolute decoupling** | g > b and c < −b |
| 2 | **Flat emissions** | g > b and \|c\| ≤ b |
| 3 | **Relative decoupling** | g > b and b < c < g |
| 4 | **Coupled** | g > b and c ≥ g |
| 5 | **Emissions falling, economy flat or shrinking** | g ≤ b (GDP flat or falling) and c < −b |
| 6 | **Emissions flat or rising, economy flat or shrinking** | g ≤ b and c ≥ −b |
| 7 | **n/a** | GDP or CO₂ missing for > 20% of the window's years |

Groups 5 and 6 cover a flat *or* shrinking economy, so they are broader than Tapio's "recessive decoupling", which requires GDP to fall (Tapio 2005, doi:10.1016/j.tranpol.2005.01.001). A country is marked **not robust** if the Theil–Sen trend (a second way of fitting it, less swayed by unusual years) or the 2015 window puts it in a different group, or if a trend lies within 0.1 %/yr of a group boundary. When the period starts in 2015, the 2015 check compares the result with itself, so only the second calculation method and closeness to a group boundary are checked.

</details>

<details class="more"><summary>Glossary (same wording as the chart footers)</summary>

| Term | Definition |
|---|---|
| CO₂ released here (formal name: production basis) | Fossil CO₂ (fossil fuels + cement), territorial, excluding land use. CO₂ only, not all greenhouse gases. Global Carbon Project via OWID |
| CO₂ from what this country uses, including imports (formal name: consumption basis) | Adds the CO₂ released abroad to make what this country imports, and takes off the CO₂ released here to make what it exports. Fossil CO₂, excluding land use. Covers 115–117 of 159 countries and ends a year earlier |
| GDP | GDP, PPP, constant 2021 international $ (World Bank `NY.GDP.MKTP.PP.KD`). The only GDP series used |
| Trend, %/yr | (e^b − 1) × 100, where b is the slope of ln(value) on year over all years in the window, with a 95% interval |
| Carbon intensity of power | Lifecycle gCO₂e per kWh generated (Ember). Includes upstream emissions, so it is not a Scope 2 emission factor |
| Low-carbon share | Renewables + nuclear, % of electricity generation (Ember) |
| Cumulative CO₂ per person | CO₂ since each country's first year of data (1750 at the earliest) ÷ today's population, today's borders. One contested framing among several |
| Renewables' share of total energy | % of primary energy (total energy supply, OWID's 2026 method), not of electricity |
| Temperature anomaly | °C above the 1880–1900 average, NASA GISTEMP v4 shifted by us from its 1951–1980 base |
| Ranking universe | Countries with ≥ 1M people in 2010 and data for ≥ 80% of the window's years |

</details>

<details class="more"><summary>Caveats</summary>

- **CO₂ only, not all greenhouse gases.** Methane and nitrous oxide matter a lot for some countries and are not included.
- **Land use is excluded.** Deforestation and land-use change are left out; this matters for countries such as Brazil and Indonesia.
- **The OWID energy method changed in 2026.** OWID now measures primary energy as total energy supply (physical energy content) instead of the substitution method, so renewables shares look lower than in older OWID charts. Before/after numbers: `docs/changes/owid-catalog-migration.md` in the repository.
- **CO₂ from what a country uses, including imports, covers fewer countries** (115–117 of 159) and ends a year earlier than CO₂ released here. Countries without it are "n/a", never "decoupled".
- **Past years get revised.** The Global Carbon Budget, OWID and Ember revise earlier years with each release, so numbers can change between builds. The date of each source file is on the Data health page.
- **Current borders.** Historical figures are assigned to today's countries.
- **Temperature is context only.** The site does no attribution: nothing links warming or an extreme event to one country's emissions.
- **Fast % falls can come from crisis.** A country can cut CO₂ quickly while its economy shrinks; check the decoupling group next to every rank.
- **The 1.5 °C pace line (≈ −5.8 %/yr) is our arithmetic** from the IPCC's 48% median CO₂ cut, 2019–2030. It is a global average pathway, not a national fair share.
- **Two end years are fragile;** that is why every "how fast" number is a trend over all years in the window.

</details>

<details class="more"><summary>Findings and their guards</summary>

Every finding sentence is a fixed template with each number filled in from the data. A test checks each claim on every build; if the data stops supporting it, the build fails, nothing is published, and a person rewrites or retires the finding.

</details>

<details class="more"><summary>References</summary>

- Haberl H. et al. (2020), *ERL* 15, 065003, doi:10.1088/1748-9326/ab842a
- Lamb W.F. et al. (2022), *Climate Policy* 22(1), doi:10.1080/14693062.2021.1990831
- Le Quéré C. et al. (2019), *Nature Climate Change* 9, doi:10.1038/s41558-019-0419-7
- Le Quéré C. et al. (2020), *Nature Climate Change*, doi:10.1038/s41558-020-0797-x
- Peters G.P. et al. (2011), *PNAS* 108(21), doi:10.1073/pnas.1006388108
- Sen P.K. (1968), *JASA* 63, doi:10.1080/01621459.1968.10480934
- Tapio P. (2005), *Transport Policy* 12(2), doi:10.1016/j.tranpol.2005.01.001
- IPCC AR6 Synthesis Report (2023), SPM, Table SPM.1, doi:10.59327/IPCC/AR6-9789291691647.001
- GISTEMP Team, 2026: GISS Surface Temperature Analysis (GISTEMP), version 4. NASA Goddard Institute for Space Studies. Dataset accessed ${meta.built} (this build) at https://data.giss.nasa.gov/gistemp/
- Lenssen N. et al. (2024), A NASA GISTEMPv4 Observational Uncertainty Ensemble, *J. Geophys. Res. Atmos.* 129(17), e2023JD040179, doi:10.1029/2023JD040179
- Ember, Yearly Electricity Data (file dated ${meta.ember_release}, read on ${meta.built}), https://ember-energy.org/data/, CC BY 4.0
- Friedlingstein P. et al. (2026), Global Carbon Budget 2025, *ESSD* 18, doi:10.5194/essd-18-3211-2026 (The data is the Global Carbon Budget 2026 release; its paper isn't published yet.)

</details>

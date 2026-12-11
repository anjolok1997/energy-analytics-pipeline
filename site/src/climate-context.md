---
title: Climate context
---

```js
import {note, COLORS} from "./components/common.js";
const meta = FileAttachment("data/meta.json").json();
const warming = FileAttachment("data/warming.json").json();
const findings = FileAttachment("data/findings.json").json();
```

# Climate context

<p class="q">What warming are we already in, and what is at stake? Context for the emissions pages, not cause: nothing here links an event to one country's emissions.</p>

## From the pipeline

<div class="pipeline">

```js
const temp = warming.temperature;
const last = temp.at(-1);
const F8 = findings.rows.find((d) => d.finding_id === "F8");
```

<div class="answer">${last.year} was <b>${last.anomaly_vs_1880_1900_c.toFixed(2)} °C</b> above the 1880–1900 average in NASA's record, and the ${F8.n_countries} warmest years since 1880 are all 2015 or later. In NASA's record ${last.year} is the ${["", "", "2nd", "3rd"][F8.value_3] ?? `${F8.value_3}th`}${F8.value_3 === 1 ? "" : " "}warmest year${last.year === 2025 ? "; Copernicus (ERA5, below) ranks it 3rd. The datasets differ slightly, and each ranking is right for its own data" : ""}.</div>

```js
Plot.plot({title: "Global mean surface temperature, 1880 to " + last.year, height: 300, x: {tickFormat: "d", label: null},
  y: {label: "°C above the 1880–1900 average", grid: true},
  marks: [Plot.ruleY([0]), Plot.dot(temp, {x: "year", y: "anomaly_vs_1880_1900_c", r: 2, fill: COLORS.temperature, fillOpacity: 0.5, channels: {Year: (d) => String(d.year)}, tip: {format: {x: false}}}),
          Plot.lineY(temp, {x: "year", y: "anomaly_10yr_mean_vs_1880_1900_c", stroke: COLORS.temperature, strokeWidth: 2})]})
```

${note({unit: "°C, annual mean (dots) and 10-year mean (line)", source: "NASA's Goddard Institute for Space Studies (GISTEMP v4)", year: last.year,
  basis: `Shifted by us to an 1880–1900 baseline: NASA publishes anomalies against 1951–1980; we add ${last.rebase_shift_c.toFixed(2)} °C, recomputed on every build. The IPCC uses 1850–1900, which GISTEMP doesn't reach; datasets differ by about 0.1 °C.`})}
</div>

<div class="handchecked">

**Checked by hand on 30 Nov 2026; many figures re-checked on 8 Dec. IPCC and Vogel & Hickel figures were not re-opened.** Every number shows its source and "as of" date; these are not refreshed automatically.

**Temperature baseline:** unless stated otherwise, every warming figure in this box is **above 1850–1900**, the IPCC's "pre-industrial" reference. The NASA chart above uses 1880–1900.

<details class="more"><summary>1. How warm is it now?</summary>

This section gives three different kinds of number:
- a long-term estimate of **human-caused** warming, with natural year-to-year swings removed;
- two **single observed years**;
- a **forecast** for this year.

They answer different questions, so they differ.

| Number | What kind | Source, as of |
|---|---|---|
| **1.37 °C** in 2025, rising 0.27 °C per decade (range 0.2–0.4) | human-caused warming, long-term estimate | Forster et al. 2026, published Jun 2026 [1] |
| **1.60 °C** in 2024, the warmest year on record | one observed year (ERA5 dataset) | Copernicus, Jan 2026 [2] |
| **1.47 °C** in 2025, the third warmest | one observed year (ERA5) | Copernicus, Jan 2026 [2] |
| **1.56–1.61 °C** for 2026, "virtually certain" (more than 99%) above 1.5 °C. About 80% chance of being the second warmest, about 20% of tying or beating 2024 | forecast, using data to October | Copernicus, Nov 2026 [3] |

- 2023–2025 was the first three-year period above 1.5 °C. [2]
- October 2026 was the warmest October on record, at 1.75 °C. [3]
- **Note:** a single year above 1.5 °C is not the same as crossing the Paris 1.5 °C limit, which refers to a 20-year average.
- Temperature datasets differ slightly. NASA GISTEMP, shifted by us to its 1880–1900 average (the chart above), gives 2024 at 1.50 °C; Copernicus, against 1850–1900, gives 1.60 °C. About 0.1 °C apart.

</details>

<details class="more"><summary>2. El Niño right now</summary>

- NOAA has an **El Niño Advisory** in place. The Niño-3.4 index was **+2.3 °C** above average in November (the recent average, not pre-industrial), slightly lower than the month before. A strong to very strong El Niño is likely through January–March 2027 (more than 81% chance), before weakening in the Northern Hemisphere spring. As of NOAA's update of 10 Dec 2026; next update 14 Jan 2027. [4]
- El Niño adds short-term heat on top of the long-term trend; it doesn't cause the trend.

</details>

<details class="more"><summary>3. Where emissions are heading</summary>

- **Projected fossil CO₂ in 2026 (excluding land use): 38.2 Gt CO₂, down 0.4% on 2025.** Global Carbon Budget 2026, Nov 2026. [5]
  - This is a projection for a year that hasn't finished yet.
  - The country charts on the other pages use OWID's data, which ends at 2025, so totals can differ slightly.
- **Remaining carbon budget for keeping warming to 1.5 °C: 150 Gt CO₂**, less than four years at the current rate. GCB 2026, Nov 2026. [5]
  - Budget estimates change between editions and between research groups.
- **Warming by 2100**, according to the UN Environment Programme's Emissions Gap Report 2026 (21 Oct 2026) [6]:

| If… | Warming this century |
|---|---|
| current policies continue | could reach **2.8 °C**, and keep rising after that |
| all national pledges (NDCs) are met | **2.6 °C** |
| pledges and the additional net-zero targets are all met | **2.1 °C** ("the most optimistic scenario") |

- The "lowest possible" path from here would still overshoot: warming peaks at **1.7–1.8 °C** around mid-century and returns to or below 1.5 °C by 2100 (about a 50% chance).
  - It needs greenhouse gas emissions **18% lower by 2030, 45% by 2035 and 69% by 2040**, compared with 2025. [6]
  - It also needs about **320 billion tonnes of CO₂** taken out of the air and stored permanently over this century, around eight years of 2024's global CO₂ emissions. UNEP says the chances of achieving this are uncertain. [6]
  - Full delivery of the national pledges would cut only 5–8% by 2030. [6]
- **What 1.5 °C would have needed (IPCC, 2023):** 1.5 °C pathways with no or limited overshoot cut CO₂ by **48%** (range 36–69%) and all greenhouse gases by **43%** by 2030, compared with 2019. [7]
  - This uses a different base year from UNEP (2019, not 2025), so the two aren't directly comparable.

</details>

<details class="more"><summary>4. What more warming means</summary>

Ranges below are the IPCC's "likely" or "very likely" ranges, not hard limits.

- **Where 2.8 °C fits in:** current policies (about 2.8 °C) sit close to the IPCC's **intermediate scenario (SSP2-4.5)**. That scenario warms the world **2.1–3.5 °C** by 2081–2100 (very likely range). [8] The scenarios aren't an exact match for UNEP's estimate; this only places it.
- **Extreme heat** (IPCC AR6, 2021) [8]. How often does a heat extreme that happened once in 50 years before industrialisation happen now, and how much hotter is it than that same event was?

| Global warming level | How often | How much hotter |
|---|---|---|
| **1 °C**: the IPCC's reference for the present, roughly the 2010s (2011–2020 was 1.09 °C) | about 4.8 times as often | +1.2 °C |
| 1.5 °C | 8.6 times | +2.0 °C |
| 2 °C | 13.9 times | +2.7 °C |
| 4 °C | 39.2 times | +5.3 °C |

  - Human-caused warming is already **about 1.37 °C** (section 1), so the frequency today lies between the 1 °C and 1.5 °C rows, above 4.8 times.
- **Sea level by 2100**, compared with 1995–2014 (IPCC AR6, 2021) [9]:
  - 0.28–0.55 m in the very low scenario (SSP1-1.9)
  - 0.44–0.76 m in the intermediate scenario (SSP2-4.5), roughly the current-policies path
  - 0.63–1.01 m in the very high scenario (SSP5-8.5)
  - The rise continues after 2100.
- **Coral reefs** decline by a further 70–90% at 1.5 °C, and by more than 99% at 2 °C (IPCC SR1.5, 2018). "Further" means beyond the losses already seen when the report came out. [10]
- **People:** about 3.3–3.6 billion people live in places highly vulnerable to climate change (IPCC, 2023). [11]

</details>

<details class="more"><summary>5. Regional example: Europe, summer 2026</summary>

- **Records** (Copernicus, 2 Oct 2026) [12]:
  - Western Europe had its warmest summer on record, averaging 21.7 °C (an average temperature, not warming); Europe as a whole had its third warmest.
  - 52% of the continent had at least "very strong" heat stress by the end of the season.
  - "Strong" heat stress hit western Europe on a record 41 days.
- **The sea:** sea temperatures were at or near record along much of the Atlantic coast and the western and central Mediterranean, with strong to exceptional marine heatwaves. [12]
  - From January to June 2026, around 80% of the Mediterranean had strong, severe or extreme marine heatwave conditions (Copernicus Marine, 1 Jul 2026). [13]
- **The June heatwave, 18–29 June.** This is a **rapid attribution study** by World Weather Attribution (26 Jun 2026): not peer-reviewed when published, and partly based on forecasts. [14] It found:
  - in 1976, temperatures like these would have been "virtually impossible" in June;
  - days would have been about 3.5 °C cooler then, and about 2 °C cooler in 2003;
  - the hottest days in the region are warming at about three times the global rate.
- **Caveat:** this section covers Europe only. Other regions had their own extremes, which aren't covered here.

</details>

<details class="more"><summary>6. Why this isn't hopeless</summary>

- **Countries cutting emissions:** at least 18 countries have cut emissions for more than 10 years, both what they produce at home and what they consume (IPCC, 2022, data to about 2018). [15]
  - The dashboard's own count, on the Decoupling page, uses a different period and method, so it may differ.
- **Cheaper clean energy:** solar costs fell **85%**, wind **55%** and lithium-ion batteries **85%** from 2010 to 2019 (IPCC, 2022). [16]
- **Renewables passed coal:** in 2025 renewables (including hydro and bioenergy) produced **33.8%** of the world's electricity and coal **33.0%**. Wind and solar met **99%** of the growth in electricity demand (Ember, Apr 2026). [17]
  - Ember's "renewables" include hydro and bioenergy; the Power page's low-carbon share adds nuclear.
- **But not fast enough:** one study found that 11 high-income countries cut emissions while growing in 2013–2019. At those rates, a 95% cut would take **more than 220 years**. [18]
  - The study measures progress against a "fair share" of the remaining carbon budget, which is one framing among several.
- **Bottom line:** the danger is real, and part of it is already here. How bad it gets depends on how fast emissions fall. Every tenth of a degree avoided matters.

</details>

<details class="more"><summary>Caveats (hand-checked facts)</summary>

- These are hand-checked facts, not pipeline data. They go out of date within months and are re-checked by hand. Each carries its "as of" date.
- All temperatures are above 1850–1900 unless stated otherwise. Datasets differ by about 0.1 °C.
- IPCC ranges are "likely" or "very likely" ranges, not hard limits.
- Projections (2026 CO₂, warming by 2100) are model estimates, not observations.
- Carbon-budget figures change between editions and between research groups.
- Rapid attribution studies are preliminary.
- Section 5 covers Europe only.
- Older IPCC figures (2018–2023) predate the latest data.

</details>

<details class="more"><summary>Sources</summary>

1. Forster P.M. et al. (2026), Indicators of Global Climate Change 2025, *ESSD* 18, 3889–3933. doi:10.5194/essd-18-3889-2026
2. Copernicus C3S, "2025 was the third hottest year on record". https://climate.copernicus.eu/copernicus-2025-was-third-hottest-year-record
3. Copernicus C3S, October 2026 bulletin. https://climate.copernicus.eu/copernicus-warmest-october-record-2026-virtually-certain-exceed-15degc
4. NOAA CPC, ENSO Diagnostic Discussion, 10 Dec 2026. https://www.cpc.ncep.noaa.gov/products/analysis_monitoring/enso_advisory/ensodisc.shtml
5. Global Carbon Budget 2026 press release, 10 Nov 2026. https://globalcarbonbudget.org/fossil-co2-emissions-decrease-in-2026/
6. UNEP, Emissions Gap Report 2026: *The Point of Return*, press release and report page, 21 Oct 2026. https://www.unep.org/en/news-and-stories/press-release/new-unep-report-lays-out-emission-cuts-needed-return-15degc · https://unep.org/en/publications/report/emissions-gap-report-2026
7. IPCC AR6 Synthesis Report (2023), SPM, Table SPM.1. doi:10.59327/IPCC/AR6-9789291691647.001
8. IPCC AR6 WGI (2021), SPM, B.1.1, Table SPM.1 and Figure SPM.6; A.1.2 for 2011–2020
9. IPCC AR6 WGI (2021), SPM, B.5.3
10. IPCC SR1.5 (2018), SPM, B.4.2
11. IPCC AR6 SYR (2023), SPM, A.2.2
12. Copernicus C3S, summer 2026 release, 2 Oct 2026. https://climate.copernicus.eu/copernicus-record-heat-stress-and-low-river-flows-marked-europes-2026-summer
13. Copernicus Marine, first-half 2026 release, 1 Jul 2026. https://marine.copernicus.eu/press/press-releases/persistent-ocean-warmth-and-expanding-marine-heatwaves-mark-first-half-2026
14. World Weather Attribution, 26 Jun 2026. https://worldweatherattribution.org/fossil-fuel-emissions-have-rapidly-worsened-european-heatwaves-in-just-a-few-decades · Full study (use of forecast data): https://hdl.handle.net/10044/1/130926 · Rapid studies are published before peer review: https://www.worldweatherattribution.org/faqs/
15. IPCC AR6 WGIII (2022), SPM, B.3.5
16. IPCC AR6 WGIII (2022), SPM, B.4.1
17. Ember, Global Electricity Review 2026, 21 Apr 2026. https://ember-energy.org/latest-insights/global-electricity-review-2026/
18. Vogel & Hickel (2023), *Lancet Planet. Health* 7(9). doi:10.1016/S2542-5196(23)00174-2

</details>

</div>

## El Niño / La Niña index (from the pipeline)

<div class="pipeline">

```js
const roni = warming.roni.filter((d) => d.year >= 2000).map((d) => ({...d, t: d.year + (d.season_index - 0.5) / 12}));
const lastR = roni.at(-1);
```

```js
resize((width) => Plot.plot({width, title: "Relative Oceanic Niño Index (RONI), 3-month seasons", height: 220, x: {label: null, tickFormat: "d"}, y: {label: "°C", grid: true},
  color: {domain: ["El Niño", "Neutral", "La Niña"], range: ["#d95f02", "#bdbdbd", "#1f77b4"], legend: true},
  marks: [Plot.ruleY([0]), Plot.ruleY([0.5, -0.5], {strokeDasharray: "3,3", stroke: "#999"}),
          Plot.rectY(roni, {x1: (d) => d.t - 1 / 24, x2: (d) => d.t + 1 / 24, y: "roni_c", fill: "enso_phase", channels: {Season: (d) => `${d.season} ${d.year}`, Phase: "enso_phase"}, fillOpacity: (d) => (d.provisional ? 0.4 : 1), tip: {format: {x: false, fill: false}}})]}))
```

${note({unit: "°C (relative index)", source: "NOAA Climate Prediction Center, Relative Oceanic Niño Index (RONI), public domain", year: `${lastR.season} ${lastR.year} (latest 2 seasons provisional, shown paler)`,
  basis: "RONI is NOAA's official ENSO index. It is a different measure from the weekly Niño-3.4 value in the hand-checked box, so the two numbers are not comparable."})}
</div>

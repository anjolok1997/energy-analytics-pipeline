---
title: Fairness
---

```js
import {note, COLORS, CO2_PROD, CO2_CONS} from "./components/common.js";
const meta = FileAttachment("data/meta.json").json();
const all = FileAttachment("data/fairness.json").json();
```

# Fairness

<p class="q">Who emits more than their share of the world's population?</p>

```js
const basis = view(Inputs.radio(["production", "consumption"], {label: "Emissions basis", value: "production",
  format: (d) => (d === "production" ? "Production (territorial)" : "Consumption (trade-adjusted)")}));
```

```js
const rows = all.filter((d) => d.basis === basis);
const above = rows.filter((d) => d.above_population_share);
const year = rows[0]?.year;
const yearLabel = year === meta.co2_year && basis === "production" ? `${year} (preliminary)` : `${year}`;
const pPeople = d3.sum(above, (d) => d.population_share_pct), pCO2 = d3.sum(above, (d) => d.co2_share_pct);
const top = rows.slice(0, 25);
```

<div class="answer">${above.length} of ${rows.length} countries emit more than their share of people. Together they hold <b>${Math.round(pPeople)}%</b> of the people and emit <b>${Math.round(pCO2)}%</b> of the CO₂ (${basis} basis, ${yearLabel}).</div>

```js
display(Plot.plot({
  title: `Share of CO₂ vs share of population, 25 largest emitters (${yearLabel})`, height: 30 + top.length * 22, marginLeft: 140,
  x: {label: "% of the total of countries with data →", grid: true}, y: {domain: top.map((d) => d.country), label: null}, color: {domain: ["CO₂", "Population"], range: [COLORS.emissions, COLORS.neutral], legend: true},
  marks: [
    Plot.barX(top, {y: "country", x: "co2_share_pct", fill: () => "CO₂", insetBottom: 11, tip: true}),
    Plot.barX(top, {y: "country", x: "population_share_pct", fill: () => "Population", insetTop: 11}),
    Plot.ruleX([0])
  ]
}));
display(note({unit: "% of the summed CO₂ / population of the countries with data", source: "Global Carbon Project and population via Our World in Data", year: yearLabel,
  basis: basis === "production" ? CO2_PROD : CO2_CONS, extra: `Countries with ≥ 1M people in 2010 and data: ${rows.length}.`}));
```

## Per person and cumulative

```js
Inputs.table(rows, {select: false, columns: ["country", "co2_per_capita_t", "co2_share_pct", "population_share_pct", "cumulative_co2_share_pct", "above_population_share"],
  header: {country: "Country", co2_per_capita_t: "t CO₂ per person", co2_share_pct: "% of CO₂", population_share_pct: "% of people", cumulative_co2_share_pct: "% of cumulative CO₂", above_population_share: "Above its share"},
  format: {co2_per_capita_t: (x) => x.toFixed(1), co2_share_pct: (x) => x.toFixed(1), population_share_pct: (x) => x.toFixed(1), cumulative_co2_share_pct: (x) => (x == null ? "n/a" : x.toFixed(1)),
    above_population_share: (x) => (x ? "yes" : "no")}, rows: 25})
```

<p class="foot">This is one view of fairness among several. Emitting more than one's population share is partly true by definition for rich countries; what matters is the size of the gap. Cumulative CO₂ counts since each country's first year of data (1750 at the earliest), divided among today's countries with today's borders; it is shown for the production basis only. Comparing cumulative emissions with current population is a contested choice.</p>

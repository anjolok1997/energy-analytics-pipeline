---
title: Fairness
---

```js
import {HERE, USES, USES_HOW, note, COLORS, CO2_PROD, CO2_CONS} from "./components/common.js";
const meta = FileAttachment("data/meta.json").json();
const all = FileAttachment("data/fairness.json").json();
import {chips} from "./components/ui.js";
import {growBars} from "./components/motion.js";
```

# Who emits more than their share?

<p class="q">Say a country has 4% of the people but 13% of the CO₂. It is emitting more than its share. That is only one way of judging fairness.</p>

```js
const basis = view(Inputs.radio(["production", "consumption"], {label: "Count", value: "production",
  format: (d) => (d === "production" ? HERE : USES)}));
```

<p class="foot">“${USES}”: ${USES_HOW}</p>

```js
const rows = all.filter((d) => d.basis === basis);
const above = rows.filter((d) => d.above_population_share);
const year = rows[0]?.year;
const yearLabel = year === meta.co2_year && basis === "production" ? `${year} (preliminary)` : `${year}`;
const pPeople = d3.sum(above, (d) => d.population_share_pct), pCO2 = d3.sum(above, (d) => d.co2_share_pct);
// Average CO₂ per person of all countries with data: above it means a bigger share of CO₂ than of people.
const average = d3.sum(rows, (d) => d.co2_per_capita_t * d.population) / d3.sum(rows, (d) => d.population);
```

<div class="answer">${above.length} of ${rows.length} countries have a bigger share of CO₂ than of people. Together they have <b>${Math.round(pPeople)}%</b> of the people and account for <b>${Math.round(pCO2)}%</b> of the CO₂ (shares of the ${rows.length} countries studied; counting ${basis === "production" ? "CO₂ released in each country" : "CO₂ from what each country uses, including imports"}; data for ${year}${yearLabel === String(year) ? "" : ", which is preliminary"}).</div>

```js
const measure = view(chips(["share", "person"], {label: "Measure", format: (d) => (d === "share" ? "Share of CO₂ vs share of people" : "CO₂ per person")}));
```

```js
const perPerson = d3.sort(rows, (d) => -d.co2_per_capita_t).slice(0, 25);
const link = (d) => `./country?c=${encodeURIComponent(d.country)}`;
// On a phone the share chart shows 10 countries, so the bars stay big enough to compare.
display(html`<div class="card">${resize((width) => {
  const narrow = measure === "share" && width < 500;
  const data = measure === "share" ? rows.slice(0, narrow ? 10 : 25) : perPerson;
  const chart = growBars(Plot.plot({
  width, title: measure === "share" ? `The ${data.length} largest emitters, ${yearLabel}` : `The 25 countries with the most CO₂ per person, ${yearLabel}`,
  subtitle: measure === "share" ? "A CO₂ bar longer than the population bar means more than its share." : `Dashed line: average of the countries with data, ${average.toFixed(1)} tonnes. A country past the line has more than its share.`,
  height: 40 + data.length * 24, marginLeft: Math.min(140, width * 0.35),
  x: {label: measure === "share" ? "% of the total of countries with data →" : "Tonnes of CO₂ per person →", grid: true}, y: {domain: data.map((d) => d.country), label: null},
  color: measure === "share" ? {domain: ["CO₂", "Population"], range: [COLORS.emissions, COLORS.neutral], legend: true} : undefined,
  marks: measure === "share" ? [
    Plot.barX(data, {y: "country", x: "co2_share_pct", fill: () => "CO₂", insetBottom: 11, channels: {Country: "country", "Share of": () => "CO₂"}, tip: {format: {y: false, fill: false}}, href: link}),
    Plot.barX(data, {y: "country", x: "population_share_pct", fill: () => "Population", insetTop: 11, channels: {Country: "country", "Share of": () => "Population"}, tip: {format: {y: false, fill: false}}, href: link}),
    Plot.ruleX([0])
  ] : [Plot.barX(data, {y: "country", x: "co2_per_capita_t", fill: COLORS.emissions, channels: {Country: "country"}, tip: {format: {y: false}}, href: link}), Plot.ruleX([average], {strokeDasharray: "4,3", strokeWidth: 2}), Plot.ruleX([0])]
}), "fairness", `${measure} ${basis}`);
  return narrow ? html`<div>${chart}<p class="foot">Small screen: only the 10 largest emitters are drawn. All ${rows.length} countries are in the table below (“All countries”).</p></div>` : chart;
})}
${note({unit: measure === "share" ? "% of the summed CO₂ / population of the countries with data" : "tonnes of CO₂ per person", source: "Global Carbon Project and population via Our World in Data", year: yearLabel,
  basis: basis === "production" ? CO2_PROD : CO2_CONS, extra: `Countries with ≥ 1M people in 2010 and data: ${rows.length}. Click a bar to open the country.`})}</div>`);
```

<details class="more"><summary>All countries, per person and since records began (table)</summary>


```js
Inputs.table(rows, {select: false, columns: ["country", "co2_per_capita_t", "co2_share_pct", "population_share_pct", "cumulative_co2_share_pct", "above_population_share"],
  header: {country: "Country", co2_per_capita_t: "t CO₂ per person", co2_share_pct: "% of CO₂", population_share_pct: "% of people", cumulative_co2_share_pct: "% of cumulative CO₂", above_population_share: "Above its share"},
  format: {co2_per_capita_t: (x) => x.toFixed(1), co2_share_pct: (x) => x.toFixed(1), population_share_pct: (x) => x.toFixed(1), cumulative_co2_share_pct: (x) => (x == null ? "n/a" : x.toFixed(1)),
    above_population_share: (x) => (x ? "yes" : "no")}, rows: 25})
```

<p class="foot">This is one view of fairness among several. Countries with a bigger share of the CO₂ of the countries studied than of their people are, by definition, above their share; what matters is how big the gap is. Cumulative CO₂ counts since each country's first year of data (1750 at the earliest), divided among today's countries with today's borders; it is shown for CO₂ released here only. Comparing cumulative emissions with current population is a contested choice.</p>

</details>

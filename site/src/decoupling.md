---
title: Decoupling
---

```js
import {note, classColor, CLASS_NAMES, CLASS_COLORS, CO2_PROD, CO2_CONS, GDP, dot, plainWords} from "./components/common.js";
const meta = FileAttachment("data/meta.json").json();
const all = FileAttachment("data/decoupling.json").json();
```

# Decoupling

<p class="q">Is the economy growing while CO₂ falls, on a production and a consumption basis?</p>

${plainWords()}

```js
const basis = view(Inputs.radio(["production", "consumption"], {label: "Emissions basis", value: "production",
  format: (d) => (d === "production" ? "Production (territorial)" : "Consumption (trade-adjusted)")}));
const start = view(Inputs.radio([2010, 2015], {label: "Window starts", value: 2010, format: (d) => String(d)}));
```

```js
const end = Math.max(...all.filter((d) => d.basis === basis).map((d) => d.window_end));
const endLabel = end === meta.co2_year && basis === "production" ? `${end} (preliminary)` : `${end}`;
const rows = all.filter((d) => d.basis === basis && d.window_start === start && d.window_end === end);
const classified = rows.filter((d) => d.class_id !== 7);
const total = d3.sum(classified, (d) => d.co2_end_year_mt);
const summary = CLASS_NAMES.map((name, i) => {
  const g = rows.filter((d) => d.class_name === name);
  return {group: name, countries: g.length, share: name === "n/a" ? null : (100 * d3.sum(g, (d) => d.co2_end_year_mt)) / total};
});
const abs = summary[0];
```

<div class="answer">${basis === "production" ? "Production" : "Consumption"} basis, ${start}–${endLabel}: <b>${abs.countries}</b> of ${rows.length} countries decoupled absolutely (GDP up, CO₂ down), covering <b>${abs.share.toFixed(0)}%</b> of the CO₂ of the ${classified.length} countries with a group.</div>

```js
const clipped = classified.filter((d) => d.gdp_trend_pct_yr < -6 || d.gdp_trend_pct_yr > 9 || d.co2_trend_pct_yr < -9 || d.co2_trend_pct_yr > 11);
display(resize((width) => Plot.plot({
  width, style: {fontSize: "12px"},
  title: `GDP trend vs CO₂ trend, ${start}–${end} (${basis} basis)`, height: 560, grid: true,
  x: {label: "GDP trend, %/yr →", domain: [-6, 9]}, y: {label: "↑ CO₂ trend, %/yr", domain: [-9, 11]},
  r: {range: [2, 22]}, color: classColor, clip: true,
  marks: [
    Plot.rect([{x1: -6, x2: 9, y1: -0.5, y2: 0.5}], {x1: "x1", x2: "x2", y1: "y1", y2: "y2", fill: "#000", fillOpacity: 0.05}),
    Plot.ruleX([0.5], {stroke: "#999"}), Plot.line([[0.5, 0.5], [9, 9]], {stroke: "#999", strokeDasharray: "4,3"}),
    Plot.dot(classified, {x: "gdp_trend_pct_yr", y: "co2_trend_pct_yr", r: "co2_end_year_mt", fill: "class_name", fillOpacity: 0.75, stroke: "white",
      tip: true, channels: {Country: "country", Group: "class_name", "CO₂, Mt": "co2_end_year_mt", Robust: (d) => (d.robust ? "yes" : "no")}}),
    Plot.text(classified.filter((d) => d.co2_end_year_mt > 900), {x: "gdp_trend_pct_yr", y: "co2_trend_pct_yr", text: "country", dy: -12, fontSize: 11})
  ]
})));
display(note({unit: "%/yr (average yearly change, fitted through all years in the window); dot size = CO₂ in the end year", source: "Global Carbon Project via Our World in Data; World Bank WDI",
  year: `CO₂ ${endLabel} · GDP ${meta.gdp_year}`, basis: `${basis === "production" ? CO2_PROD : CO2_CONS}. ${GDP}.`,
  extra: html`Grey band = "flat" (within ±0.5 %/yr). Above the dashed line, emissions grow faster than GDP (coupled).${clipped.length ? ` Outside the chart area but counted in the table: ${clipped.map((d) => d.country).join(", ")}.` : ""}`}));
```

## Every country in exactly one group

```js
Inputs.table(summary, {select: false, columns: ["group", "countries", "share"], header: {group: "Group", countries: "Countries", share: "% of CO₂ of countries with a group"},
  format: {group: (d) => dot(d), share: (x) => (x == null ? "—" : `${x.toFixed(0)}%`)}, sort: null, rows: 12})
```

${note({unit: "countries; % of end-year CO₂", source: "as above", year: `CO₂ ${endLabel}`, basis: basis === "production" ? CO2_PROD : CO2_CONS,
  extra: `Countries with ≥ 1M people in 2010: ${rows.length}. "n/a" = data missing for more than 20% of the years, or no World Bank GDP; the reason is in the table below. ${basis === "consumption" ? "Consumption-based CO₂ covers fewer countries and ends a year earlier." : ""}`})}

## All countries

```js
Inputs.table(rows, {select: false, columns: ["country", "class_name", "gdp_trend_pct_yr", "co2_trend_pct_yr", "co2_trend_ci_low", "co2_trend_ci_high", "robust", "na_reason", "region"],
  header: {country: "Country", class_name: "Group", gdp_trend_pct_yr: "GDP %/yr", co2_trend_pct_yr: "CO₂ %/yr", co2_trend_ci_low: "CO₂ 95% range, low", co2_trend_ci_high: "CO₂ 95% range, high", robust: "Robust", na_reason: "Why n/a", region: "Region"},
  format: {class_name: (d) => dot(d), gdp_trend_pct_yr: (x) => x?.toFixed(1) ?? "", co2_trend_pct_yr: (x) => x?.toFixed(1) ?? "", co2_trend_ci_low: (x) => x?.toFixed(1) ?? "", co2_trend_ci_high: (x) => x?.toFixed(1) ?? "",
    robust: (x) => (x == null ? "" : x ? "yes" : "no"), na_reason: (x) => x ?? ""}, rows: 15, layout: "auto"})
```

<p class="foot">Groups 5 and 6 cover a flat <i>or</i> shrinking economy (GDP trend ≤ 0.5 %/yr), so every country fits exactly one group. Not robust = a different group under a second way of fitting the trend that is less swayed by unusual years (Theil–Sen), or in the 2015 window, or a trend within 0.1 %/yr of a group boundary. Methods on the <a href="./methods">Methods</a> page.</p>

---
title: Overview
---

```js
import {findingCards} from "./components/findings.js";
import {note, CO2_PROD, COLORS} from "./components/common.js";
const meta = FileAttachment("data/meta.json").json();
const findings = FileAttachment("data/findings.json").json();
const warming = FileAttachment("data/warming.json").json();
const decoupling = FileAttachment("data/decoupling.json").json();
```

```js
const cards = findingCards(findings, meta);
const byId = Object.fromEntries(cards.map((c) => [c.id, c]));
```

# Decoupling Watch

<p class="q">Are countries growing their economies while cutting CO₂? Who is cutting fastest, how clean is their power, and who emits more than their share?</p>

<div class="answer">${byId.F1.sentence}</div>

<div class="grid grid-cols-3">
${["F1", "F2", "F6"].map((id) => html`<a class="card" href=${byId[id].page} style="text-decoration:none;color:inherit">
  <div class="kpi">${byId[id].headline}</div><h3>${byId[id].id} · ${byId[id].title}</h3><p class="foot">${byId[id].sentence}</p></a>`)}
</div>
<div class="grid grid-cols-3">
${["F4", "F7", "F8"].map((id) => html`<a class="card" href=${byId[id].page} style="text-decoration:none;color:inherit">
  <div class="kpi">${byId[id].headline}</div><h3>${byId[id].id} · ${byId[id].title}</h3><p class="foot">${byId[id].sentence}</p></a>`)}
</div>

<p class="foot">Each finding is guarded by a test that fails the build if the data stops supporting it. All eight are on the <a href="./findings">Findings</a> page.</p>

## Look up a country

<p class="q">E.g. "Is India decoupling on a consumption basis?"</p>

```js
const latestEnd = Math.max(...decoupling.filter((d) => d.basis === "consumption").map((d) => d.window_end));
const prodEnd = Math.max(...decoupling.filter((d) => d.basis === "production").map((d) => d.window_end));
const names = [...new Set(decoupling.map((d) => d.country))].sort();
const pick = view(Inputs.text({placeholder: "Type a country, e.g. India", datalist: names, autocomplete: "off"}));
```

```js
const chosen = names.find((n) => n.toLowerCase() === (pick ?? "").trim().toLowerCase()) ?? null;
const rowsFor = chosen ? decoupling.filter((d) => d.country === chosen && d.window_start === 2010
  && ((d.basis === "production" && d.window_end === prodEnd) || (d.basis === "consumption" && d.window_end === latestEnd))) : [];
display(chosen ? html`<div class="card"><h3>${chosen}</h3>${rowsFor.map((d) => html`<div><b>${d.basis === "production" ? "Production basis" : "Consumption basis"}, 2010–${d.window_end}:</b> ${d.class_name}${d.na_reason ? ` (${d.na_reason})` : ` · GDP ${d.gdp_trend_pct_yr.toFixed(1)} %/yr, CO₂ ${d.co2_trend_pct_yr.toFixed(1)} %/yr`}${d.robust === false ? " · not robust" : ""}</div>`)}
  <p><a href=${`./country?c=${encodeURIComponent(chosen)}`}>Full facts card →</a></p></div>` : html`<p class="foot">Start typing to see a country's decoupling group on both bases.</p>`);
```

## Emissions and warming, side by side

<p class="q">Two separate panels with a shared time axis. No dual axis: this is context, not attribution.</p>

```js
const co2 = warming.co2_world.filter((d) => d.year >= 1950);
const temp = warming.temperature.filter((d) => d.year >= 1950);
```

<div class="grid grid-cols-2">
<div class="card">

```js
Plot.plot({title: "World fossil CO₂ emissions", height: 260, x: {label: null, tickFormat: "d"}, y: {label: "Gt CO₂ per year", grid: true},
  marks: [Plot.areaY(co2, {x: "year", y: "co2_gt", fill: COLORS.emissions, fillOpacity: 0.25}), Plot.lineY(co2, {x: "year", y: "co2_gt", stroke: COLORS.emissions}), Plot.ruleY([0])]})
```
${note({unit: "Gt CO₂ per year (sum of countries)", source: "Global Carbon Project via Our World in Data", year: meta.co2_year, basis: CO2_PROD})}
</div>
<div class="card">

```js
Plot.plot({title: "Global mean surface temperature", height: 260, x: {label: null, tickFormat: "d"}, y: {label: "°C above the 1880–1900 average", grid: true},
  marks: [Plot.ruleY([0]), Plot.dot(temp, {x: "year", y: "anomaly_vs_1880_1900_c", r: 2, fill: COLORS.temperature, fillOpacity: 0.5}),
          Plot.lineY(temp, {x: "year", y: "anomaly_10yr_mean_vs_1880_1900_c", stroke: COLORS.temperature, strokeWidth: 2})]})
```
${note({unit: "°C, annual mean (dots) and 10-year mean (line)", source: "NASA GISS/GISTEMP v4", year: meta.temperature_year, basis: "Shifted by us from NASA's 1951–1980 base to the 1880–1900 average (the IPCC uses 1850–1900)"})}
</div>
</div>

<p class="foot">Data years: CO₂ ${meta.co2_year} · consumption CO₂ ${meta.consumption_year} · GDP ${meta.gdp_year} · power ${meta.power_year} · temperature ${meta.temperature_year}. Built ${meta.built} from the tested tables; rebuilt when sources update, not live.</p>

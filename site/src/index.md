---
title: Overview
---

```js
import {findingCards} from "./components/findings.js";
import {note, CO2_PROD, CO2_WORLD_SUM, PRELIM, COLORS, plainWords, staleBanner} from "./components/common.js";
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

${staleBanner(meta)}

```js
// Lead: F6 (cleaner electricity, yet power emissions rising), with the world picture
// from F5 as a pair of bars that start at zero and run left (falling) or right (rising).
const F5 = findings.rows.find((x) => x.finding_id === "F5");
const lim = Math.max(1, Math.ceil(Math.max(Math.abs(F5.value_2), Math.abs(F5.value_3))));
const bar = (label, value, alt) => html`<div>
  <div class="pair-label"><span>${label}</span><strong>${value > 0 ? "+" : value < 0 ? "−" : ""}${Math.abs(value).toFixed(1)} %/yr</strong></div>
  <div class="track diverging"><div class=${alt ? "fill alt" : "fill"} style=${`position:absolute;top:0;bottom:0;${value < 0 ? `right:50%` : `left:50%`};width:${(50 * Math.abs(value)) / lim}%`}></div></div></div>`;
const card = (id, scope) => { const c = byId[id]; return html`<div class="card finding">
  <div class="eyebrow">${c.question}</div><div class="kpi">${c.headline}</div><h3>${c.title}</h3>
  ${c.robust === false ? html`<div class="not-robust">${c.caveat ?? "Not robust: a small change in method or data could change it."}</div>` : ""}
  <div class="foot">${scope}</div>
  <details><summary>Full definition</summary>${c.definition ?? c.sentence}</details>
  <a class="go" href=${c.page}>${c.question} →</a></div>`; };
```

<div class="card hero">
<div>
<div class="eyebrow">${byId.F6.question}</div>
<h2>${byId.F6.title}</h2>
<div class="kpi">${byId.F6.headline} countries</div>
<p class="lead">${byId.F6.short}</p>
<details><summary>Full definition</summary>${byId.F6.sentence} ${byId.F6.footer}</details>
</div>
<div class="pair">
<div class="pair-title">World electricity, ${F5.window_start}–${F5.window_end}</div>
${bar("Carbon per kWh", F5.value_2, false)}
${bar("Total power-sector emissions", F5.value_3, true)}
<div class="scale"><span>−${lim} %/yr</span><span>0</span><span>+${lim} %/yr</span></div>
<div class="foot"><b>Unit:</b> average yearly change, %/yr · <b>Source:</b> Ember, Yearly Electricity Data (CC BY 4.0) · <b>Data year:</b> ${F5.window_end} · <b>Basis:</b> lifecycle gCO₂e/kWh and MtCO₂e, Ember's world total</div>
</div>
</div>

<div class="findings">
${card("F4", `Fossil CO₂, production basis · 2010–${meta.co2_year} (${meta.co2_year} preliminary) · Global Carbon Project via OWID`)}
${card("F7", `Fossil CO₂, production and consumption · ${meta.co2_year} (preliminary) / ${meta.consumption_year} · Global Carbon Project via OWID`)}
${card("F8", `Global mean surface temperature · to ${meta.temperature_year} · NASA GISS/GISTEMP`)}
${card("F1", `Fossil CO₂, production vs consumption basis · 2010–${meta.consumption_year} · Global Carbon Project via OWID, World Bank`)}
${card("F2", `Fossil CO₂ · 2010–${meta.consumption_year} · Global Carbon Project via OWID, World Bank`)}
</div>

${plainWords()}

<p class="foot">Each finding is guarded by a test that fails the build if the data stops supporting it. All eight are on the <a href="./findings">Findings</a> page.</p>

## Look up a country

<p class="q">E.g. "Is India decoupling on a consumption basis?"</p>

```js
const latestEnd = Math.max(...decoupling.filter((d) => d.basis === "consumption").map((d) => d.window_end));
const prodEnd = Math.max(...decoupling.filter((d) => d.basis === "production").map((d) => d.window_end));
const names = [...new Set(decoupling.map((d) => d.country))].sort();
const pick = view(Inputs.text({label: "Country", placeholder: "Type a country, e.g. India", datalist: names, autocomplete: "off"}));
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
resize((width) => Plot.plot({width, title: "World fossil CO₂ emissions, excl. international aviation and shipping", height: 260, x: {label: null, tickFormat: "d"}, y: {label: "Gt CO₂ per year", grid: true},
  marks: [Plot.areaY(co2, {x: "year", y: "co2_gt", fill: COLORS.emissions, fillOpacity: 0.25}), Plot.lineY(co2, {x: "year", y: "co2_gt", stroke: COLORS.emissions}), Plot.ruleY([0])]}))
```
${note({unit: `Gt CO₂ per year (${CO2_WORLD_SUM.toLowerCase()})`, source: "Global Carbon Project via Our World in Data", year: `${meta.co2_year} (preliminary)`, basis: CO2_PROD, extra: `${PRELIM} Our World in Data's "World" total is higher because it also includes international aviation and shipping, which no country is assigned.`})}
</div>
<div class="card">

```js
resize((width) => Plot.plot({width, title: "Global mean surface temperature", height: 260, x: {label: null, tickFormat: "d"}, y: {label: "°C above the 1880–1900 average", grid: true},
  marks: [Plot.ruleY([0]), Plot.dot(temp, {x: "year", y: "anomaly_vs_1880_1900_c", r: 2, fill: COLORS.temperature, fillOpacity: 0.5}),
          Plot.lineY(temp, {x: "year", y: "anomaly_10yr_mean_vs_1880_1900_c", stroke: COLORS.temperature, strokeWidth: 2})]}))
```
${note({unit: "°C, annual mean (dots) and 10-year mean (line)", source: "NASA GISS/GISTEMP v4", year: meta.temperature_year, basis: "Shifted by us from NASA's 1951–1980 base to the 1880–1900 average (the IPCC uses 1850–1900)"})}
</div>
</div>

<p class="foot">Data years: CO₂ ${meta.co2_year} (preliminary) · consumption CO₂ ${meta.consumption_year} · GDP ${meta.gdp_year} · power ${meta.power_year} · temperature ${meta.temperature_year}. Built ${meta.built} from the tested tables; rebuilt when sources update, not live.</p>

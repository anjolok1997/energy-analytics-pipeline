---
title: Findings
---

```js
import {findingCards} from "./components/findings.js";
import {dot} from "./components/common.js";
const meta = FileAttachment("data/meta.json").json();
const findings = FileAttachment("data/findings.json").json();
```

# Findings

<p class="q">Eight claims the data supports today. Each is a sentence from a fixed template with every number filled in from the tested tables, and each has a test that fails the build if the claim stops being true.</p>

```js
for (const c of findingCards(findings, meta)) display(html`<div class="card pipeline"><h2 style="margin-top:0">${c.id} · ${c.title}</h2>
  <div class="kpi">${c.headline}</div><p>${c.sentence}</p><p class="foot">${c.footer}</p>
  <p class="foot">More on the <a href=${c.page}>${c.question}</a> page.</p></div>`);
```

## F2: who moves, and how robust it is

<p class="q">Countries whose absolute-decoupling status differs between the production and consumption basis, 2010–${findings.rows.find((r) => r.finding_id === "F2").window_end}. "Robust" means the same group under a second trend method and in the 2015 window, and no trend within 0.1 %/yr of a group boundary.</p>

```js
Inputs.table(findings.f2_moves, {select: false, 
  columns: ["direction", "country", "production_class_name", "consumption_class_name", "consumption_co2_trend_pct_yr", "gdp_trend_pct_yr", "robust_both"],
  header: {direction: "Direction", country: "Country", production_class_name: "Production basis", consumption_class_name: "Consumption basis",
    consumption_co2_trend_pct_yr: "Consumption CO₂ trend, %/yr", gdp_trend_pct_yr: "GDP trend, %/yr", robust_both: "Robust on both bases"},
  format: {production_class_name: (d) => dot(d), consumption_class_name: (d) => dot(d), consumption_co2_trend_pct_yr: (x) => x.toFixed(2), gdp_trend_pct_yr: (x) => x.toFixed(1), robust_both: (x) => (x ? "yes" : "no")},
  rows: 20
})
```

## F3: the two top-10 lists

<div class="grid grid-cols-2">
<div class="card">

### Fastest in % per year

```js
Inputs.table(findings.f3_pct, {select: false, columns: ["country", "trend_pct_yr", "decoupling_class_name"], header: {country: "Country", trend_pct_yr: "Trend, %/yr", decoupling_class_name: "Decoupling group"},
  format: {trend_pct_yr: (x) => x.toFixed(1), decoupling_class_name: (d) => dot(d)}, sort: "trend_pct_yr"})
```
</div>
<div class="card">

### Biggest cuts in tonnes

```js
Inputs.table(findings.f3_mt, {select: false, columns: ["country", "co2_change_mt", "decoupling_class_name"], header: {country: "Country", co2_change_mt: "Change, Mt CO₂", decoupling_class_name: "Decoupling group"},
  format: {co2_change_mt: (x) => Math.round(x).toLocaleString("en-GB"), decoupling_class_name: (d) => dot(d)}, sort: "co2_change_mt"})
```
</div>
</div>

<p class="foot">Fast % falls can come from economic crisis, not policy; check the decoupling group. Change in Mt = 3-year average at the end minus 3-year average at the start.</p>

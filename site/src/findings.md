---
title: Findings
---

```js
import {findingCards} from "./components/findings.js";
import {dot} from "./components/common.js";
const meta = FileAttachment("data/meta.json").json();
const findings = FileAttachment("data/findings.json").json();
const decoupling = FileAttachment("data/decoupling.json").json();
```

# Findings

<p class="q">There are eight findings. Each is tested automatically, and if the data stops supporting one, the site does not update.</p>

```js
display(html`<div class="findings">${findingCards(findings, meta, decoupling).map((c) => html`<div class="card finding">
  <div class="eyebrow">${c.id} · ${c.question}</div><div class="kpi">${c.headline}</div><h3>${c.title}</h3>
  ${c.unsure ? html`<p>${c.unsure}</p>` : ""}
  ${c.robust === false ? html`<div class="not-robust">${c.caveat}</div>` : ""}
  <details><summary>Full definition</summary><p>${c.sentence}</p><p>${c.footer}</p></details>
  <a class="go" href=${c.page}>${c.question} →</a></div>`)}</div>`);
```

<details class="more"><summary>F2: which countries move when imports are counted (table)</summary>

<p class="q">Countries whose absolute-decoupling status differs between CO₂ released in each country and CO₂ from what each country uses, including imports, 2010–${findings.rows.find((r) => r.finding_id === "F2").window_end}. "Robust" means the same group under a second trend method and in the 2015 window, and no trend within 0.1 %/yr of a group boundary.</p>

```js
Inputs.table(findings.f2_moves, {select: false, 
  columns: ["direction", "country", "production_class_name", "consumption_class_name", "consumption_co2_trend_pct_yr", "gdp_trend_pct_yr", "robust_both"],
  header: {direction: "Direction", country: "Country", production_class_name: "CO₂ released here", consumption_class_name: "CO₂ from what this country uses, including imports",
    consumption_co2_trend_pct_yr: "Trend including imports, %/yr", gdp_trend_pct_yr: "GDP trend, %/yr", robust_both: "Robust on both counts"},
  format: {direction: (d) => (d === "absolute on production only" ? "On the list only for CO₂ released here" : "On the list only when imports are included"), production_class_name: (d) => dot(d), consumption_class_name: (d) => dot(d), consumption_co2_trend_pct_yr: (x) => x.toFixed(2), gdp_trend_pct_yr: (x) => x.toFixed(1), robust_both: (x) => (x ? "yes" : "no")},
  rows: 20
})
```

</details>

<details class="more"><summary>F3: the two top-10 lists (tables)</summary>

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

</details>

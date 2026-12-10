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

<p class="q">The question on the Overview is: <b>can countries get richer and still cut CO₂?</b> We chose eight statements to test. The first group below is that question and whether the answer survives counting imports. The other groups cover related questions. They are not all needed for the headline answer, and they do not cover everything about climate change. Each statement is tested automatically, and if the data stops supporting one, the site does not update.</p>

```js
const cards = findingCards(findings, meta, decoupling);
const groups = [
  {ids: ["F1", "F2"], name: "The main question: richer and cutting CO₂, and does counting imports change it?"},
  {ids: ["F3", "F4"], name: "Who is cutting CO₂, and is it fast enough for the 1.5 °C goal?"},
  {ids: ["F5", "F6"], name: "Is cleaner electricity enough to lower emissions from power?"},
  {ids: ["F7"], name: "Who emits more than their share?"},
  {ids: ["F8"], name: "Background: the world is warming (not tied to any one country)"}];
const card = (c) => html`<div class="card finding">
  <div class="eyebrow">${c.id} · ${c.question}</div><div class="kpi">${c.headline}</div><h3>${c.title}</h3>
  ${c.unsure ? html`<p>${c.unsure}</p>` : ""}
  ${c.robust === false ? html`<div class="not-robust">${c.caveat}</div>` : ""}
  <details><summary>Full definition</summary><p>${c.sentence}</p><p>${c.footer}</p></details>
  <a class="go" href=${c.page}>${c.question} →</a></div>`;
display(html`${groups.map((g) => html`<h2 class="finding-group">${g.name}</h2><div class="findings">${g.ids.map((id) => card(cards.find((c) => c.id === id)))}</div>`)}`);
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

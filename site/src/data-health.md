---
title: Data health
---

```js
const health = FileAttachment("data/health.json").json();
const meta = FileAttachment("data/meta.json").json();
import {staleBanner} from "./components/common.js";
```

# How up to date is this?

<p class="q">Most figures here are one number a year, so they don't change often. The site is set to check its sources once a week, but a check doesn't mean there is new data.</p>

${staleBanner(meta)}

```js
const used = {"OWID energy": "Energy", "OWID CO₂ (Global Carbon Budget)": "CO₂ emissions", "World Bank WDI": "Economy (GDP) and population",
  "Ember yearly electricity": "Electricity", "NASA GISS GISTEMP v4": "World temperature", "NOAA CPC RONI": "El Niño index (changes monthly)"};
const day = (x) => (x ? new Date(x).toLocaleDateString("en-GB", {day: "numeric", month: "short", year: "numeric", timeZone: "UTC"}) : "not given");
display(Inputs.table(health.sources.map((d) => ({...d, used: used[d.source], source_updated: day(d.source_updated)})), {select: false, columns: ["used", "source", "latest_data_year", "source_updated"],
  header: {used: "What", source: "Source", latest_data_year: "Latest year", source_updated: "Source file dated"},
  format: {latest_data_year: (x) => String(x)}, sort: null, rows: 10, layout: "auto"}));
```

<p class="foot">This page was built on ${meta.built}. It is not a live feed. The latest year's CO₂ figures are preliminary and may be revised. Some facts on the <a href="./climate-context">Climate context</a> page are checked by hand and don't update automatically.</p>

${health.checks_passed ? html`<p><span class="ok">This version passed its data checks.</span></p>` : ""}

---
title: Fastest cutters
---

```js
import {note, classColor, CO2_PROD, dot, COLORS, plainWords} from "./components/common.js";
const meta = FileAttachment("data/meta.json").json();
const all = FileAttachment("data/cutters.json").json();
```

# Fastest CO₂ cutters

<p class="q">Who is cutting production-based CO₂ fastest, in total and per person?</p>

${plainWords()}

```js
const start = view(Inputs.radio([2010, 2015], {label: "Window starts", value: 2010, format: (d) => String(d)}));
const peer = view(Inputs.select(["All countries", ...new Set(all.map((d) => d.income_group).filter(Boolean))].sort(), {label: "Compare within", value: "All countries"}));
```

```js
const rows = all.filter((d) => d.window_start === start && (peer === "All countries" || d.income_group === peer));
const ranked = rows.filter((d) => d.ranked);
const excluded = rows.filter((d) => !d.ranked);
const end = rows[0]?.window_end;
const top = ranked.filter((d) => d.clear_fall).sort((a, b) => a.trend_pct_yr - b.trend_pct_yr).slice(0, 15);
const pace = -5.8;
```

<div class="answer">${top[0]?.country ?? "—"} cut fastest, ${top[0]?.trend_pct_yr.toFixed(1)} %/yr over ${start}–${end}. ${ranked.length} countries ranked, ${excluded.length} not ranked.</div>

```js
const shown = classColor.domain.filter((n) => top.some((d) => d.decoupling_class_name === n));
const bars = (key, lo, hi, title) => resize((width) => Plot.plot({
  width, title, height: 30 + top.length * 24, marginLeft: 150, x: {label: "%/yr →", grid: true, domain: [Math.min(-10, d3.min(top, (d) => d[lo] ?? d[key]) - 0.5), 0]},
  y: {domain: top.map((d) => d.country), label: null}, color: {domain: shown, range: shown.map((n) => classColor.range[classColor.domain.indexOf(n)]), legend: true},
  marks: [
    Plot.barX(top, {y: "country", x: key, fill: "decoupling_class_name", tip: true}),
    Plot.ruleY(top, {y: "country", x1: lo, x2: hi, stroke: "#333"}),
    Plot.ruleX([pace], {stroke: COLORS.emissions, strokeDasharray: "3,3"}),
    Plot.text([{x: pace}], {x: "x", y: top[0]?.country, text: () => "1.5 °C average path ≈ −5.8 %/yr", dy: -10, dx: 4, textAnchor: "start", fill: COLORS.emissions, fontSize: 10}),
    Plot.ruleX([0])
  ]
}));
```

<div class="grid grid-cols-2">
<div class="card">${bars("trend_pct_yr", "trend_ci_low", "trend_ci_high", "Total CO₂")}</div>
<div class="card">${bars("pc_trend_pct_yr", "pc_trend_ci_low", "pc_trend_ci_high", "CO₂ per person")}</div>
</div>

${note({unit: "%/yr, average yearly change fitted through all years; line = 95% range", source: "Global Carbon Project via Our World in Data", year: `${end} (preliminary)`, basis: CO2_PROD,
  extra: "Top 15 by total, among countries whose fall is statistically clear; the same countries per person on the right. Colour = decoupling group. Fast % falls can come from economic crisis, not policy; check the decoupling group. The −5.8 %/yr line is a global average 1.5 °C pathway (our arithmetic from the IPCC's 48% cut 2019–2030), not a national fair share."})}

## Biggest cuts in tonnes

```js
Inputs.table(ranked.filter((d) => d.clear_fall).sort((a, b) => a.co2_change_mt - b.co2_change_mt).slice(0, 15), {select: false, 
  columns: ["country", "co2_change_mt", "trend_pct_yr", "pc_trend_pct_yr", "decoupling_class_name"],
  header: {country: "Country", co2_change_mt: "Change, Mt CO₂", trend_pct_yr: "Total, %/yr", pc_trend_pct_yr: "Per person, %/yr", decoupling_class_name: "Decoupling group"},
  format: {co2_change_mt: (x) => Math.round(x).toLocaleString("en-GB"), trend_pct_yr: (x) => x.toFixed(1), pc_trend_pct_yr: (x) => x?.toFixed(1) ?? "n/a", decoupling_class_name: (d) => dot(d)}, sort: null, rows: 18, layout: "auto"})
```

${note({unit: "Mt CO₂: 3-year average at the end minus 3-year average at the start", source: "as above", year: `${end} (preliminary)`, basis: CO2_PROD})}

## All countries

```js
Inputs.table(rows, {select: false, columns: ["country", "rank_total_pct", "trend_pct_yr", "trend_ci_low", "trend_ci_high", "rank_per_capita_pct", "pc_trend_pct_yr", "co2_change_mt", "decoupling_class_name", "excluded_reason", "income_group"],
  header: {country: "Country", rank_total_pct: "Rank (total)", trend_pct_yr: "Total %/yr", trend_ci_low: "95% range, low", trend_ci_high: "95% range, high", rank_per_capita_pct: "Rank (per person)", pc_trend_pct_yr: "Per person %/yr",
    co2_change_mt: "Mt change", decoupling_class_name: "Decoupling group", excluded_reason: "Not ranked because", income_group: "Income group"},
  format: {trend_pct_yr: (x) => x?.toFixed(1) ?? "", trend_ci_low: (x) => x?.toFixed(1) ?? "", trend_ci_high: (x) => x?.toFixed(1) ?? "", pc_trend_pct_yr: (x) => x?.toFixed(1) ?? "",
    co2_change_mt: (x) => (x == null ? "" : Math.round(x).toLocaleString("en-GB")), decoupling_class_name: (d) => dot(d), excluded_reason: (x) => x ?? ""}, rows: 15, layout: "auto"})
```

<p class="foot">${ranked.length} ranked / ${excluded.length} not ranked${excluded.length ? ` (${excluded.map((d) => `${d.country}: ${d.excluded_reason}`).join("; ")})` : ""}. Universe: countries with ≥ 1M people in 2010. Ranks are within the selected peer group.</p>

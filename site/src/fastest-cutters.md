---
title: Fastest cutters
---

```js
import {note, classColor, CO2_PROD, dot, COLORS, plainWords, plainGroup} from "./components/common.js";
const meta = FileAttachment("data/meta.json").json();
const all = FileAttachment("data/cutters.json").json();
import {chips} from "./components/ui.js";
import {growBars} from "./components/motion.js";
```

# Who is cutting CO₂ fastest?

<p class="q">There are three ways to measure this. Click a bar to see that country.</p>

```js
const start = view(Inputs.radio([2010, 2015], {label: "Since", value: 2010, format: (d) => String(d)}));
const peer = view(Inputs.select(["All countries", ...new Set(all.map((d) => d.income_group).filter(Boolean))].sort(), {label: "Compare within", value: "All countries"}));
```

```js
const measure = view(chips(["total", "person", "tonnes"], {label: "Measure", format: (d) => ({total: "% a year", person: "% a year, per person", tonnes: "Tonnes cut"}[d])}));
```

```js
const rows = all.filter((d) => d.window_start === start && (peer === "All countries" || d.income_group === peer));
const ranked = rows.filter((d) => d.ranked);
const excluded = rows.filter((d) => !d.ranked);
const end = rows[0]?.window_end;
const key = {total: "trend_pct_yr", person: "pc_trend_pct_yr", tonnes: "co2_change_mt"}[measure];
const clear = measure === "person" ? "clear_fall_per_capita" : "clear_fall";
// Each view is ranked by the measure it shows.
const data = ranked.filter((d) => d[clear] && d[key] < 0).sort((a, b) => a[key] - b[key]).slice(0, 15);
const best = data[0];
const within = peer === "All countries" ? "On central estimates" : `Among ${peer.toLowerCase()} countries, on central estimates`;
const pace = -5.8;
```

<div class="answer">${!best ? "No country here has a statistically clear fall on this measure." : measure === "tonnes"
  ? html`${peer === "All countries" ? "" : `Among ${peer.toLowerCase()} countries, `}<b>${best.country}</b> cut the most: its yearly CO₂ was ${Math.round(-best.co2_change_mt).toLocaleString("en-GB")} million tonnes lower at the end than at the start (3-year averages, ${start}–${end}).`
  : html`${within}, <b>${best.country}</b> has cut CO₂${measure === "person" ? " per person" : ""} fastest: down ${Math.abs(best[key]).toFixed(1)}% a year, ${start}–${end}.`}${best ? " A sharp fall can be caused by war or an economic crisis rather than government policy. These figures do not show the cause." : ""}</div>

```js
const ci = {total: ["trend_ci_low", "trend_ci_high"], person: ["pc_trend_ci_low", "pc_trend_ci_high"]}[measure];
const shown = classColor.domain.filter((n) => data.some((d) => d.decoupling_class_name === n));
// Falls are drawn as positive "size of the cut", so each bar starts at 0 beside its country name.
const cuts = data.map((d) => ({...d, cut: -d[key], low: ci ? -d[ci[1]] : null, high: ci ? -d[ci[0]] : null}));
const noGdp = (n) => (n === "n/a" ? "Not enough GDP data" : plainGroup(n));
if (cuts.length) display(html`<div class="card">${resize((width) => growBars(Plot.plot({
  width, height: 60 + cuts.length * 26, marginLeft: Math.min(150, width * 0.4), marginTop: 30,
  x: {label: measure === "tonnes" ? "Cut, million tonnes CO₂ →" : "Average fall, % a year →", grid: true, ticks: width < 500 ? 4 : 8},
  y: {domain: cuts.map((d) => d.country), label: null}, color: {domain: shown, range: shown.map((n) => classColor.range[classColor.domain.indexOf(n)]), legend: true, tickFormat: noGdp},
  marks: [
    Plot.barX(cuts, {y: "country", x: "cut", fill: "decoupling_class_name", channels: {Country: "country", Group: (d) => noGdp(d.decoupling_class_name)}, tip: {format: {y: false, fill: false}}, href: (d) => `./country?c=${encodeURIComponent(d.country)}`}),
    ci ? Plot.ruleY(cuts, {y: "country", x1: "low", x2: "high", stroke: "#333"}) : null,
    measure === "total" ? Plot.ruleX([-pace], {stroke: COLORS.emissions, strokeDasharray: "4,3", strokeWidth: 2}) : null,
    measure === "total" ? Plot.text([-pace], {x: (d) => d, frameAnchor: "top", dy: -16, textAnchor: width < 500 ? "end" : "middle", text: () => "1.5 °C pace, world average", fontWeight: 700, fill: "currentColor"}) : null,
    Plot.ruleX([0])
  ]
}), "cutters", `${measure} ${start} ${peer}`))}
${note(measure === "tonnes"
  ? {unit: "Mt CO₂: 3-year average at the end minus 3-year average at the start", source: "Global Carbon Project via Our World in Data", year: `${end} (preliminary)`, basis: CO2_PROD, extra: "Top 15 by tonnes, among countries whose fall in total CO₂ is statistically clear. Colour = group."}
  : {unit: `%/yr, average yearly fall; thin line = 95% range${measure === "total" ? "; dashed line = 5.8 %/yr fall" : ""}`, source: "Global Carbon Project via Our World in Data", year: `${end} (preliminary)`, basis: CO2_PROD,
     extra: `Top 15 on this measure, among countries whose fall is statistically clear. Colour = group.${measure === "total" ? " The 5.8 %/yr line is a global average 1.5 °C pathway (our arithmetic from the IPCC's 48% cut 2019–2030), not a national fair share." : " The 1.5 °C pace is for total CO₂, so it is not drawn here."}`})}</div>`);
```

<details class="more"><summary>All countries (table)</summary>



```js
Inputs.table(rows, {select: false, columns: ["country", "rank_total_pct", "trend_pct_yr", "trend_ci_low", "trend_ci_high", "rank_per_capita_pct", "pc_trend_pct_yr", "co2_change_mt", "decoupling_class_name", "excluded_reason", "income_group"],
  header: {country: "Country", rank_total_pct: "Rank (total)", trend_pct_yr: "Total %/yr", trend_ci_low: "95% range, low", trend_ci_high: "95% range, high", rank_per_capita_pct: "Rank (per person)", pc_trend_pct_yr: "Per person %/yr",
    co2_change_mt: "Mt change", decoupling_class_name: "Decoupling group", excluded_reason: "Not ranked because", income_group: "Income group"},
  format: {trend_pct_yr: (x) => x?.toFixed(1) ?? "", trend_ci_low: (x) => x?.toFixed(1) ?? "", trend_ci_high: (x) => x?.toFixed(1) ?? "", pc_trend_pct_yr: (x) => x?.toFixed(1) ?? "",
    co2_change_mt: (x) => (x == null ? "" : Math.round(x).toLocaleString("en-GB")), decoupling_class_name: (d) => dot(d), excluded_reason: (x) => x ?? ""}, rows: 15, layout: "auto"})
```

<p class="foot">${ranked.length} ranked / ${excluded.length} not ranked${excluded.length ? ` (${excluded.map((d) => `${d.country}: ${d.excluded_reason}`).join("; ")})` : ""}. Universe: countries with ≥ 1M people in 2010. Ranks are within the selected peer group.</p>

</details>

${plainWords()}

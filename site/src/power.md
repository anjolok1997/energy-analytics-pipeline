---
title: Power
---

```js
import {note, COLORS, plainWords} from "./components/common.js";
const meta = FileAttachment("data/meta.json").json();
const power = FileAttachment("data/power.json").json();
const findings = FileAttachment("data/findings.json").json();
```

# Power

<p class="q">How carbon-intensive is each country's electricity, and how fast is it getting cleaner?</p>

${plainWords()}

```js
const start = view(Inputs.radio([2010, 2015], {label: "Window starts", value: 2010, format: (d) => String(d)}));
```

```js
const rows = power.countries.filter((d) => d.window_start === start);
const ranked = rows.filter((d) => d.ranked);
const notRanked = rows.filter((d) => !d.ranked);
const end = rows[0]?.window_end;
const lt = power.world_trends.find((d) => d.period === "late" && d.metric === "power_intensity");
const le = power.world_trends.find((d) => d.period === "late" && d.metric === "power_emissions");
const lastWorld = power.world.at(-1);
```

<div class="answer">The world's electricity averaged <b>${Math.round(lastWorld.intensity_gco2e_per_kwh)} gCO₂e/kWh</b> in ${lastWorld.year}. Since 2015 it has got cleaner by ${Math.abs(lt.trend_pct_yr).toFixed(1)} %/yr, but power-sector emissions still rose ${le.trend_pct_yr.toFixed(1)} %/yr.</div>

<div class="grid grid-cols-2">
<div class="card">

```js
Plot.plot({title: "World: carbon intensity of electricity", height: 240, x: {tickFormat: "d", label: null}, y: {label: "gCO₂e/kWh", grid: true, zero: true},
  marks: [Plot.lineY(power.world, {x: "year", y: "intensity_gco2e_per_kwh", stroke: COLORS.clean, strokeWidth: 2}), Plot.ruleY([0])]})
```
${note({unit: "gCO₂e per kWh generated", source: "Ember, Yearly Electricity Data (CC BY 4.0)", year: lastWorld.year, basis: "Lifecycle emissions per unit of generation (not a Scope 2 factor)"})}
</div>
<div class="card">

```js
Plot.plot({title: "World: power-sector emissions", height: 240, x: {tickFormat: "d", label: null}, y: {label: "Mt CO₂e per year", grid: true, zero: true},
  marks: [Plot.lineY(power.world, {x: "year", y: "emissions_mtco2e", stroke: COLORS.emissions, strokeWidth: 2}), Plot.ruleY([0])]})
```
${note({unit: "Mt CO₂e per year", source: "Ember, Yearly Electricity Data (CC BY 4.0)", year: lastWorld.year, basis: "Lifecycle emissions from electricity generation"})}
</div>
</div>

## Cleaner per kWh vs total emissions

```js
// Name the biggest grids, but skip a name that would overlap one already placed, so labels
// stay readable at phone width. Every dot still shows its name on hover or tap.
const placeLabels = (data, width, height) => {
  const innerW = width - 60, innerH = height - 50, placed = [];
  return [...data].sort((a, b) => b.latest_generation_twh - a.latest_generation_twh).filter((d) => {
    const cx = ((d.intensity_trend_pct_yr + 10) / 16) * innerW, cy = ((14 - d.emissions_trend_pct_yr) / 26) * innerH - 12;
    const box = {x1: cx - d.country.length * 3.2 - 3, x2: cx + d.country.length * 3.2 + 3, y1: cy - 7, y2: cy + 7};
    if (placed.some((b) => box.x1 < b.x2 && box.x2 > b.x1 && box.y1 < b.y2 && box.y2 > b.y1)) return false;
    placed.push(box); return true;
  });
};
display(resize((width) => Plot.plot({
  width, style: {fontSize: "12px"},
  title: `Intensity trend vs emissions trend, ${start}–${end} (grids ≥ 5 TWh)`, height: 500, grid: true,
  x: {label: "Carbon-intensity trend, %/yr →", domain: [-10, 6]}, y: {label: "↑ Power-sector emissions trend, %/yr", domain: [-12, 14]}, r: {range: [2, 22]}, clip: true,
  marks: [
    Plot.rect([{}], {x1: -10, x2: -0.5, y1: 0.5, y2: 14, fill: COLORS.emissions, fillOpacity: 0.06}),
    Plot.ruleX([0]), Plot.ruleY([0]),
    Plot.dot(ranked, {x: "intensity_trend_pct_yr", y: "emissions_trend_pct_yr", r: "latest_generation_twh",
      fill: (d) => (d.cleaner_but_rising ? COLORS.emissions : COLORS.neutral), fillOpacity: 0.7, stroke: "white", tip: true,
      channels: {Country: "country", "TWh (latest year)": "latest_generation_twh", "Both trends clear": (d) => (d.both_trends_clear ? "yes" : "no")}}),
    Plot.text(placeLabels(ranked.filter((d) => d.latest_generation_twh > 300), width, 500), {x: "intensity_trend_pct_yr", y: "emissions_trend_pct_yr", text: "country", dy: -12, fontSize: 10, stroke: "white", strokeWidth: 3, paintOrder: "stroke"})
  ]
})));
display(note({unit: "%/yr, average yearly change fitted through all years; dot size = generation (TWh, latest year)", source: "Ember, Yearly Electricity Data (CC BY 4.0)", year: `${end}, or each country's latest year`, basis: "Lifecycle gCO₂e/kWh and MtCO₂e",
  extra: "Shaded corner (orange dots) = cleaner per kWh but more total emissions: generation grew faster than the grid got cleaner (finding F6). Grids at least 95% clean are not marked: their small rise in lifecycle emissions comes from generating more clean power, which Ember counts at a small rate per kWh for building and running the plants, not from fossil power."}));
```

## Countries, ranked by carbon intensity

```js
Inputs.table(rows, {select: false, columns: ["country", "rank_lowest_intensity", "latest_intensity", "latest_clean_share_pct", "intensity_trend_pct_yr", "emissions_trend_pct_yr", "latest_generation_twh", "latest_generation_year", "not_ranked_reason"],
  header: {country: "Country", rank_lowest_intensity: "Rank (cleanest)", latest_intensity: "gCO₂e/kWh", latest_clean_share_pct: "Low-carbon share", intensity_trend_pct_yr: "Intensity %/yr", emissions_trend_pct_yr: "Emissions %/yr",
    latest_generation_twh: "TWh", latest_generation_year: "Year", not_ranked_reason: "Not ranked because"},
  format: {latest_intensity: (x) => (x == null ? "" : Math.round(x)), latest_clean_share_pct: (x) => (x == null ? "" : `${Math.round(x)}%`), intensity_trend_pct_yr: (x) => x?.toFixed(1) ?? "",
    emissions_trend_pct_yr: (x) => x?.toFixed(1) ?? "", latest_generation_twh: (x) => (x == null ? "" : x.toFixed(1)), latest_generation_year: (x) => (x == null ? "" : String(x)), not_ranked_reason: (x) => x ?? ""}, rows: 25, layout: "auto"})
```

<p class="foot">${ranked.length} ranked / ${notRanked.length} not ranked. Countries generating less than 5 TWh in their latest available year stay in the table, greyed out of the ranking. Low-carbon share = renewables + nuclear, % of generation. This page uses Ember's own latest release (file dated ${meta.ember_release}), so figures can differ slightly from OWID's charts, which use an earlier Ember release. These lifecycle figures include upstream emissions and are not comparable with direct (operational) grid factors such as the UK's half-hourly carbon intensity.</p>

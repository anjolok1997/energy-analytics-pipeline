---
title: Country
---

```js
import {dot, fmt, note, CO2_PROD, CO2_CONS, COLORS} from "./components/common.js";
const meta = FileAttachment("data/meta.json").json();
const countries = FileAttachment("data/countries.json").json();
```

# Country facts

<p class="q">One card per country: its group and rank on each question, and the data year of each source.</p>

```js
const names = countries.map((d) => d.country);
const fromUrl = new URLSearchParams(location.search).get("c");
const pick = view(Inputs.select(names, {label: "Country", value: names.includes(fromUrl) ? fromUrl : "India"}));
```

```js
const c = countries.find((d) => d.country === pick);
const dec = (basis, start = 2010) => c.decoupling.filter((d) => d.basis === basis && d.window_start === start).sort((a, b) => b.window_end - a.window_end)[0];
const cut = c.cutters.find((d) => d.window_start === 2010);
const pw = c.power.find((d) => d.window_start === 2010);
const fp = c.fairness.find((d) => d.basis === "production"), fc = c.fairness.find((d) => d.basis === "consumption");
const row = (label, value) => html`<tr><th scope="row">${label}</th><td>${value}</td></tr>`;
const decCell = (d) => (d ? html`${dot(d.class_name)}${d.na_reason ? ` (${d.na_reason})` : ` · GDP ${fmt.trend(d.gdp_trend_pct_yr)}, CO₂ ${fmt.trend(d.co2_trend_pct_yr)}`}${d.robust === false ? " · not robust" : ""} <span class="foot">(2010–${d.window_end})</span>` : "n/a");
```

<div class="card pipeline">
<h2 style="margin-top:0">${c.country}</h2>
<p class="foot">${c.region ?? "Not in the World Bank country list"} · ${c.income_group ?? ""}</p>
<table class="facts">
${row("Decoupling, production basis", decCell(dec("production")))}
${row("Decoupling, consumption basis", decCell(dec("consumption")))}
${row("CO₂ trend, total", cut ? html`${fmt.trend(cut.trend_pct_yr)} ${fmt.ci(cut.trend_ci_low, cut.trend_ci_high)}${cut.rank_total_pct ? ` · rank ${cut.rank_total_pct} of ${meta.universe}` : ` · not ranked (${cut.excluded_reason})`} <span class="foot">(2010–${cut.window_end})</span>` : "n/a")}
${row("CO₂ trend, per person", cut ? html`${fmt.trend(cut.pc_trend_pct_yr)}${cut.rank_per_capita_pct ? ` · rank ${cut.rank_per_capita_pct}` : ""}` : "n/a")}
${row("CO₂ change, 3-year averages", cut ? fmt.mt(cut.co2_change_mt) : "n/a")}
${row("Power: carbon intensity", pw?.latest_intensity != null ? html`${fmt.g(pw.latest_intensity)} CO₂e/kWh in ${pw.latest_generation_year} · low-carbon share ${fmt.pct(pw.latest_clean_share_pct)} · ${pw.ranked ? `rank ${pw.rank_lowest_intensity} cleanest` : `not ranked (${pw.not_ranked_reason})`}` : "no Ember data")}
${row("Power: trends", pw?.intensity_trend_pct_yr != null ? html`intensity ${fmt.trend(pw.intensity_trend_pct_yr)}, emissions ${fmt.trend(pw.emissions_trend_pct_yr)} <span class="foot">(2010–${Math.min(pw.window_end, pw.latest_generation_year ?? pw.window_end)})</span>` : "n/a")}
${row("Share of CO₂ vs people", fp ? html`${fmt.pct(fp.co2_share_pct, 1)} of CO₂, ${fmt.pct(fp.population_share_pct, 1)} of people (production, ${fp.year})${fc ? html`<br>${fmt.pct(fc.co2_share_pct, 1)} of CO₂ (consumption, ${fc.year})` : ""}` : "n/a")}
${row("CO₂ per person", fp ? `${fp.co2_per_capita_t.toFixed(1)} t (${fp.year})` : "n/a")}
</table>
</div>

```js
const s = c.series.filter((d) => d.co2_mt != null);
display(Plot.plot({title: `${c.country}: CO₂ emissions since 2000`, height: 260, x: {tickFormat: "d", label: null}, y: {label: "Mt CO₂ per year", grid: true, zero: true},
  color: {domain: ["Production", "Consumption"], range: [COLORS.emissions, COLORS.neutral], legend: true},
  marks: [Plot.lineY(s, {x: "year", y: "co2_mt", stroke: () => "Production", strokeWidth: 2}),
          Plot.lineY(s.filter((d) => d.consumption_co2_mt != null), {x: "year", y: "consumption_co2_mt", stroke: () => "Consumption", strokeWidth: 2, strokeDasharray: "4,3"}),
          Plot.ruleY([0])]}));
display(note({unit: "Mt CO₂ per year", source: "Global Carbon Project via Our World in Data", year: `production ${meta.co2_year} (preliminary), consumption ${meta.consumption_year}`, basis: `${CO2_PROD}. Dashed: ${CO2_CONS}`}));
```

<p class="foot">Data years: CO₂ ${meta.co2_year} (preliminary) · consumption CO₂ ${meta.consumption_year} · GDP ${meta.gdp_year} (World Bank) · power ${meta.power_year} (Ember). Country groups use current borders.</p>

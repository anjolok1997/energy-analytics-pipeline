---
title: Country
---

```js
import {HERE, USES, naText, fallUnsure, dot, fmt, note, CO2_PROD, CO2_CONS, COLORS} from "./components/common.js";
const meta = FileAttachment("data/meta.json").json();
const countries = FileAttachment("data/countries.json").json();
import {countryView} from "./components/ui.js";
const decoupling = FileAttachment("data/decoupling.json").json();
```

# How is a country doing?

<p class="q">Choose a country to see its record.</p>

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
const decCell = (d) => (d ? html`${dot(d.class_name)}${d.na_reason ? ` (${naText(d.na_reason)})` : ` · GDP ${fmt.trend(d.gdp_trend_pct_yr)}, CO₂ ${fmt.trend(d.co2_trend_pct_yr)}`}${fallUnsure(decoupling.find((x) => x.iso_code === c.iso_code && x.basis === d.basis && x.window_start === d.window_start && x.window_end === d.window_end)) ? " · fall not certain" : ""}${d.robust === false ? " · not robust" : ""} <span class="foot">(2010–${d.window_end})</span>` : "n/a");
```

${resize((width) => countryView(c, meta, width, decoupling))}

<details class="more"><summary>All the numbers, with ranks and ranges</summary>

<p class="foot">${c.region ?? "Not in the World Bank country list"} · ${c.income_group ?? ""}</p>
<table class="facts">
${row(`Decoupling: ${HERE}`, decCell(dec("production")))}
${row(`Decoupling: ${USES}`, decCell(dec("consumption")))}
${row("CO₂ trend, total", cut ? html`${fmt.trend(cut.trend_pct_yr)} ${fmt.ci(cut.trend_ci_low, cut.trend_ci_high)}${cut.rank_total_pct ? ` · rank ${cut.rank_total_pct} of ${meta.universe}` : ` · not ranked (${cut.excluded_reason})`} <span class="foot">(2010–${cut.window_end})</span>` : "n/a")}
${row("CO₂ trend, per person", cut ? html`${fmt.trend(cut.pc_trend_pct_yr)}${cut.rank_per_capita_pct ? ` · rank ${cut.rank_per_capita_pct}` : ""}` : "n/a")}
${row("CO₂ change, 3-year averages", cut ? fmt.mt(cut.co2_change_mt) : "n/a")}
${row("Power: carbon intensity", pw?.latest_intensity != null ? html`${fmt.g(pw.latest_intensity)} CO₂e/kWh in ${pw.latest_generation_year} · low-carbon share ${fmt.pct(pw.latest_clean_share_pct)} · ${pw.ranked ? `rank ${pw.rank_lowest_intensity} cleanest` : `not ranked (${pw.not_ranked_reason})`}` : "no Ember data")}
${row("Power: trends", pw?.intensity_trend_pct_yr != null ? html`intensity ${fmt.trend(pw.intensity_trend_pct_yr)}, emissions ${fmt.trend(pw.emissions_trend_pct_yr)} <span class="foot">(2010–${Math.min(pw.window_end, pw.latest_generation_year ?? pw.window_end)})</span>` : "n/a")}
${row("Share of CO₂ vs people", fp ? html`${fmt.pct(fp.co2_share_pct, 1)} of CO₂, ${fmt.pct(fp.population_share_pct, 1)} of people, among the countries studied (${HERE}, ${fp.year})${fc ? html`<br>${fmt.pct(fc.co2_share_pct, 1)} of CO₂ (${USES}, ${fc.year})` : ""}` : "n/a")}
${row("CO₂ per person", fp ? `${fp.co2_per_capita_t.toFixed(1)} t (${fp.year})` : "n/a")}
</table>

</details>

<p class="foot">Data years: ${HERE}: ${meta.co2_year} (preliminary) · ${USES}: ${meta.consumption_year} · GDP ${meta.gdp_year} (World Bank) · power ${meta.power_year} (Ember). Country groups use current borders.</p>

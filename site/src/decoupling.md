---
title: Decoupling
---

```js
import {HERE, USES, USES_HOW, naText, fallUnsure, unsureFall, note, classColor, CLASS_NAMES, CLASS_COLORS, CO2_PROD, CO2_CONS, GDP, dot, plainWords, plainGroup} from "./components/common.js";
const meta = FileAttachment("data/meta.json").json();
const all = FileAttachment("data/decoupling.json").json();
const findings = FileAttachment("data/findings.json").json();
import {chips, onPick} from "./components/ui.js";
import {glide} from "./components/motion.js";
import {labelDots} from "./components/labels.js";
```

# Which countries grow their economy while cutting CO₂?

<p class="q">Each dot is a country. The further right it is, the faster its economy has grown. Below 0 on the upright scale, CO₂ fell: the lower the dot, the faster the fall. Above 0, CO₂ rose. Click a group or a dot to look closer.</p>

```js
const basis = view(Inputs.radio(["production", "consumption"], {label: "Count", value: "production",
  format: (d) => (d === "production" ? HERE : USES)}));
```

<p class="foot">“${USES}”: ${USES_HOW} Why this matters: <a href="./">Overview, “What about imported goods?”</a></p>

```js
const start = view(Inputs.radio([2010, 2015], {label: "Since", value: 2010, format: (d) => String(d)}));
const countryInput = Inputs.select(["None", ...[...new Set(all.map((d) => d.country))].sort()], {label: "Highlight a country", value: "None"});
const highlight = view(countryInput);
const group = view(chips(["All", ...CLASS_NAMES.slice(0, 6)], {label: "Show a group", format: (d) => (d === "All" ? "All countries" : dot(d))}));
const showRange = view(Inputs.toggle({label: "Show each country’s 95% range", value: true}));
```

```js
const end = Math.max(...all.filter((d) => d.basis === basis).map((d) => d.window_end));
const endLabel = end === meta.co2_year && basis === "production" ? `${end} (preliminary)` : `${end}`;
const prelim = end === meta.co2_year && basis === "production" ? `; ${end} is preliminary` : "";
const rows = all.filter((d) => d.basis === basis && d.window_start === start && d.window_end === end);
const classified = rows.filter((d) => d.class_id !== 7);
const total = d3.sum(classified, (d) => d.co2_end_year_mt);
const summary = CLASS_NAMES.map((name, i) => {
  const g = rows.filter((d) => d.class_name === name);
  return {group: name, countries: g.length, share: name === "n/a" ? null : (100 * d3.sum(g, (d) => d.co2_end_year_mt)) / total};
});
const abs = summary[0];
// Countries that move when imports are counted (same definition as finding F2: 2010 start,
// countries with both counts). Only shown on the imports view.
const moves = (() => {
  if (basis !== "consumption" || start !== 2010) return null;
  const prod = all.filter((d) => d.basis === "production" && d.window_start === 2010 && d.window_end === end);
  const here = new Map(rows.map((d) => [d.iso_code, d]));
  const downHere = prod.filter((d) => d.class_name === CLASS_NAMES[0] && here.get(d.iso_code)?.class_id !== 7 && here.has(d.iso_code));
  const downSet = new Set(downHere.map((d) => d.iso_code));
  const grouped = new Set(prod.filter((d) => d.class_id !== 7).map((d) => d.iso_code));
  const leave = downHere.map((d) => here.get(d.iso_code)).filter((d) => d.class_name !== CLASS_NAMES[0]);
  const join = classified.filter((d) => d.class_name === CLASS_NAMES[0] && grouped.has(d.iso_code) && !downSet.has(d.iso_code));
  const F2 = findings.rows.find((x) => x.finding_id === "F2" && x.window_start === 2010);
  if (downHere.length !== F2.n_countries || leave.length !== F2.k || join.length !== F2.k2) throw new Error("Decoupling: the countries that move do not match finding F2");
  return {leave, join, nDown: downHere.length, leaveSet: new Set(leave.map((d) => d.iso_code)), joinSet: new Set(join.map((d) => d.iso_code))};
})();
const unsure = unsureFall(rows.filter((d) => d.class_name === CLASS_NAMES[0]));
```

<div class="answer">${basis === "production"
  ? html`<b>${abs.countries}</b> of ${rows.length} countries grew their economy while cutting CO₂ (${start}–${end}, counting CO₂ released in each country${prelim}). They account for <b>${abs.share.toFixed(0)}%</b> of the CO₂ of the ${classified.length} countries we could put into a group. ${unsure}`
  : html`<b>${abs.countries}</b> of the ${classified.length} countries with data grew their economy while cutting CO₂ (${start}–${end}, counting CO₂ from what each country uses, including imports). They account for <b>${abs.share.toFixed(0)}%</b> of the CO₂ of these ${classified.length} countries. ${unsure}`}</div>

```js
const clipped = classified.filter((d) => d.gdp_trend_pct_yr < -6 || d.gdp_trend_pct_yr > 9 || d.co2_trend_pct_yr < -9 || d.co2_trend_pct_yr > 11);
const visible = classified.filter((d) => group === "All" || d.class_name === group);
const marked = classified.filter((d) => d.country === highlight);
const largest = visible.filter((d) => d.co2_end_year_mt > 900).sort((a, b) => b.co2_end_year_mt - a.co2_end_year_mt);
const namesNote = marked.length ? "Only the highlighted country is named, if its dot is shown"
  : !largest.length ? "No names are shown for this group"
  : group === "All" ? `Names shown: the ${largest.length} largest emitters`
  : "Names shown: countries in this group with more than 900 million tonnes of CO₂";
display(resize((width) => {
  const plot = Plot.plot({
    width, style: {fontSize: "12px"},
    title: `Economy vs CO₂, average change a year, ${start}–${end}`, height: width < 500 ? 420 : 560, grid: true,
    x: {label: "Economy (GDP), % a year →", domain: [-6, 9]}, y: {label: "↑ CO₂, % a year", domain: [-9, 11]},
    r: {range: [2, 22]}, color: {...classColor, legend: false}, clip: true,
    marks: [
      ...(showRange ? [Plot.ruleX(visible.filter((d) => d.co2_trend_ci_low != null && d.co2_trend_ci_high != null), {x: "gdp_trend_pct_yr", y1: "co2_trend_ci_low", y2: "co2_trend_ci_high",
        stroke: (d) => (d.co2_trend_ci_low <= 0 && d.co2_trend_ci_high >= 0 ? "#b42318" : "#6b7280"), strokeWidth: (d) => (d.co2_trend_ci_low <= 0 && d.co2_trend_ci_high >= 0 ? 1.6 : 1), strokeOpacity: marked.length ? 0.2 : 0.7})] : []),
      Plot.rect([{x1: -6, x2: 9, y1: -0.5, y2: 0.5}], {x1: "x1", x2: "x2", y1: "y1", y2: "y2", fill: "#000", fillOpacity: 0.05}),
      Plot.ruleX([0.5], {stroke: "#999"}), Plot.line([[0.5, 0.5], [9, 9]], {stroke: "#999", strokeDasharray: "4,3"}),
      Plot.dot(visible, {x: "gdp_trend_pct_yr", y: "co2_trend_pct_yr", r: "co2_end_year_mt", fill: "class_name", fillOpacity: marked.length ? 0.25 : 0.75, stroke: "white",
        tip: {format: {fill: false, r: false}}, channels: {Country: "country", Group: (d) => plainGroup(d.class_name), "CO₂, Mt": "co2_end_year_mt", Robust: (d) => (d.robust ? "yes" : "no"),
          ...(moves ? {"With imports counted": (d) => (moves.leaveSet.has(d.iso_code) ? "drops off the list" : moves.joinSet.has(d.iso_code) ? "joins the list" : "no change in list")} : {})}}),
      ...(moves ? [
        Plot.dot(visible.filter((d) => moves.leaveSet.has(d.iso_code)), {x: "gdp_trend_pct_yr", y: "co2_trend_pct_yr", symbol: "square", r: 9, fill: "none", stroke: "#b42318", strokeWidth: 2.5, pointerEvents: "none"}),
        Plot.dot(visible.filter((d) => moves.joinSet.has(d.iso_code)), {x: "gdp_trend_pct_yr", y: "co2_trend_pct_yr", r: 10, fill: "none", stroke: "#1d4ed8", strokeWidth: 2.5, pointerEvents: "none"})] : []),
      Plot.text(["Economy up, CO₂ down"], {frameAnchor: "bottom-right", dx: -6, dy: -6, fontSize: 13, fontWeight: 700, fill: "#00604f", stroke: "white", strokeWidth: 3, paintOrder: "stroke"}),
      Plot.text(["Dashed line: CO₂ rising as fast as the economy"], {frameAnchor: "top-right", dx: -6, dy: 6, lineWidth: width < 500 ? 10 : 30, fill: "currentColor", stroke: "white", strokeWidth: 3, paintOrder: "stroke"}),
      Plot.dot(marked, {x: "gdp_trend_pct_yr", y: "co2_trend_pct_yr", r: 8, fill: "class_name", stroke: "#000", strokeWidth: 2})
    ]
  });
  glide(plot, "decoupling", visible, width);
  labelDots(plot, visible, marked.length ? [highlight] : largest.map((d) => d.country));
  onPick(plot, visible, "gdp_trend_pct_yr", "co2_trend_pct_yr", (d) => { countryInput.value = d.country; countryInput.dispatchEvent(new Event("input", {bubbles: true})); });
  return plot;
}));
if (moves) {
  const names = (list, flag) => list.map((d) => `${d.country}${flag && fallUnsure(d) ? " (fall not certain)" : ""}`).join(", ");
  display(html`<div class="moves"><p><b>What changes when imports are counted.</b> ${moves.nDown} countries grew their economy while cutting CO₂ released here (${start}–${end}). <span class="key key-leave"></span><b>${moves.leave.length}</b> drop off that list (red squares). <span class="key key-join"></span><b>${moves.join.length}</b> other countries join it (blue rings). ${unsureFall(moves.join)}</p>
  <p class="foot"><b>Drop off:</b> ${names(moves.leave, false)}.<br><b>Join:</b> ${names(moves.join, true)}.</p></div>`);
}
if (showRange) display(html`<p class="foot"><b>Lines:</b> each is a country’s 95% range for its CO₂ trend. A <span class="range-red">red line crosses 0</span>: for that country we can’t be sure which way CO₂ moved. The range assumes each year is unrelated to the next, so it may look more certain than it is.</p>`);
display(html`<p class="foot">${namesNote}; tap any dot for its name.<br>Groups use central estimates. For some countries the rise or fall in CO₂ is within the margin of error: see the CO₂ 95% range in the “All countries” table below. “Robust” is a separate check and does not cover this.</p>`);
const chosen = rows.find((d) => d.country === highlight);
if (chosen) display(html`<div class="card"><h3>${chosen.country}</h3><div>${dot(chosen.class_name)}</div>
  <div>${chosen.class_id === 7 ? naText(chosen.na_reason) : `Economy ${chosen.gdp_trend_pct_yr.toFixed(1)}% a year, CO₂ ${chosen.co2_trend_pct_yr.toFixed(1)}% a year${fallUnsure(chosen) ? " · fall not certain" : ""}${chosen.robust ? "" : " · not robust: could move to another group"}`}</div>
  <a href=${`./country?c=${encodeURIComponent(chosen.country)}`}>All the facts →</a></div>`);
display(note({unit: "%/yr (average yearly change, fitted through all years in the window); dot size = CO₂ in the end year", source: "Global Carbon Project via Our World in Data; World Bank WDI",
  year: `CO₂ ${endLabel} · GDP ${meta.gdp_year}`, basis: `${basis === "production" ? CO2_PROD : CO2_CONS}. ${GDP}.`,
  extra: html`Grey band = "flat" (within ±0.5 %/yr). Above the dashed line, emissions grow faster than GDP (coupled).${clipped.length ? ` Outside the chart area but counted in the table: ${clipped.map((d) => d.country).join(", ")}.` : ""}`}));
```

<details class="more"><summary>Count of countries in each group (table)</summary>

```js
Inputs.table(summary, {select: false, columns: ["group", "countries", "share"], header: {group: "Group", countries: "Countries", share: "% of CO₂ of countries with a group"},
  format: {group: (d) => dot(d), share: (x) => (x == null ? "—" : `${x.toFixed(0)}%`)}, sort: null, rows: 12})
```

${note({unit: "countries; % of end-year CO₂", source: "as above", year: `CO₂ ${endLabel}`, basis: basis === "production" ? CO2_PROD : CO2_CONS,
  extra: `Countries with ≥ 1M people in 2010: ${rows.length}. "n/a" = data missing for more than 20% of the years, or no World Bank GDP; the reason is in the table below. ${basis === "consumption" ? "CO₂ from what each country uses, including imports, covers fewer countries and ends a year earlier." : ""}`})}

</details>

<details class="more"><summary>All countries (table)</summary>

```js
Inputs.table(rows, {select: false, columns: ["country", "class_name", "gdp_trend_pct_yr", "co2_trend_pct_yr", "co2_trend_ci_low", "co2_trend_ci_high", "robust", "na_reason", "region"],
  header: {country: "Country", class_name: "Group", gdp_trend_pct_yr: "GDP %/yr", co2_trend_pct_yr: "CO₂ %/yr", co2_trend_ci_low: "CO₂ 95% range, low", co2_trend_ci_high: "CO₂ 95% range, high", robust: "Robust", na_reason: "Why n/a", region: "Region"},
  format: {class_name: (d) => dot(d), gdp_trend_pct_yr: (x) => x?.toFixed(1) ?? "", co2_trend_pct_yr: (x) => x?.toFixed(1) ?? "", co2_trend_ci_low: (x) => x?.toFixed(1) ?? "", co2_trend_ci_high: (x) => x?.toFixed(1) ?? "",
    robust: (x) => (x == null ? "" : x ? "yes" : "no"), na_reason: (x) => naText(x) ?? ""}, rows: 15, layout: "auto"})
```

<p class="foot">Groups 5 and 6 cover a flat <i>or</i> shrinking economy (GDP trend ≤ 0.5 %/yr), so every country fits exactly one group. Not robust = a different group under a second way of fitting the trend that is less swayed by unusual years (Theil–Sen), or in the 2015 window, or a trend within 0.1 %/yr of a group boundary. When the period starts in 2015, only the second calculation method and closeness to a group boundary are checked. See the <a href="./methods">Methods</a> page for details.</p>

</details>

${plainWords()}

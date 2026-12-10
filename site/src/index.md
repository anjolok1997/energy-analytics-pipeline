---
title: Overview
---

```js
import {findingCards} from "./components/findings.js";
import {HERE, USES, USES_HOW, unsureFall, note, CO2_PROD, CO2_CONS, CO2_WORLD_SUM, PRELIM, COLORS, plainWords, staleBanner} from "./components/common.js";
import {chips, countryView} from "./components/ui.js";
const meta = FileAttachment("data/meta.json").json();
const findings = FileAttachment("data/findings.json").json();
const warming = FileAttachment("data/warming.json").json();
const countries = FileAttachment("data/countries.json").json();
const decoupling = FileAttachment("data/decoupling.json").json();
```

```js
const cards = findingCards(findings, meta, decoupling);
const byId = Object.fromEntries(cards.map((c) => [c.id, c]));
```

# Can countries get richer and still cut CO₂?

```js
const tally = (basis, start) => {
  const all = decoupling.filter((d) => d.basis === basis);
  const end = Math.max(...all.map((d) => d.window_end));
  const rows = all.filter((d) => d.window_start === start && d.window_end === end);
  const down = rows.filter((d) => d.class_name === "Absolute decoupling");
  return {start, end, unsure: unsureFall(down), n: rows.length, k: down.length, robust: down.filter((d) => d.robust).length, withData: rows.filter((d) => d.class_id !== 7).length};
};
const main = tally("production", 2010), later = tally("production", 2015), goods = tally("consumption", 2010);
```

<div class="answer front-answer">
<p><b>${main.k} of ${main.n}</b> countries grew their economy while cutting CO₂ (${main.start}–${main.end}, counting CO₂ released in each country; ${meta.co2_year} is preliminary). ${main.unsure}</p>
<p><b>The count depends on the method.</b> Starting from ${later.start} it is ${later.k}. ${later.unsure} Counting CO₂ from what each country uses, including imports, it is ${goods.k} of the ${goods.withData} countries with data (${goods.start}–${goods.end}). ${goods.unsure} ${main.k - main.robust} of the ${main.k} are not robust: they are close to a group line or change group under another check.</p>
<p class="foot">Growing and cutting mean an average change of more than 0.5% a year, up for GDP and down for CO₂. ${main.n - main.withData} of the ${main.n} countries lack the data to be grouped. These figures do not show why CO₂ fell. Source: Global Carbon Project via Our World in Data; World Bank (GDP). <a href="./decoupling">See which countries →</a></p>
</div>

<p class="q">Choose a question below. Each tab shows one or two of the eight tested findings on this site. The imports tab checks the headline count above; the others cover related questions. Or look up a country.</p>

${staleBanner(meta)}

```js
import {timeline} from "./components/animate.js";
display(timeline(warming, meta, invalidation));
```

```js
const row = (id, start) => findings.rows.find((x) => x.finding_id === id && (start == null || x.window_start === start));
const F1 = row("F1", 2010), F2 = row("F2", 2010), F4 = row("F4", 2010), F5 = row("F5"), F6 = row("F6", 2010), F7 = row("F7"), F7c = row("F7c"), F8 = row("F8");
const usFlip = findings.f1_pivots.find((d) => d.window_start === 2010);
const stories = {
  power: {tab: "Is cleaner power enough?", big: `${F6.k} of ${F6.n_countries}`, ids: ["F6", "F5"],
    text: `countries with larger power systems made their electricity cleaner after ${F6.window_start}, yet total climate pollution from their power still rose. Their electricity output grew faster than the power got cleaner. The trends are statistically clear for ${F6.k2} of the ${F6.k}.`},
  pace: {tab: "Is anyone cutting fast enough?", big: `${F4.k} of ${F4.n_countries}`, ids: ["F4"],
    text: `countries ${F4.k === 1 ? "has" : "have"} cut fossil CO₂ since 2010 as fast as the world as a whole needs to between 2019 and 2030 to meet the 1.5 °C goal, on ${F4.k === 1 ? "its central estimate" : "their central estimates"}. That rate is a global average. It is not a measure of each country's fair share.`},
  fair: {tab: "Who emits more than their share?", big: `${Math.round(F7.value_2)}%`, ids: ["F7"],
    text: `of the fossil CO₂ of the ${F7.n_countries} countries studied comes from countries with ${Math.round(F7.value_1)}% of their people. Each of them has a bigger share of that CO₂ than of that population.`},
  warm: {tab: "Is the world warming?", big: F8.k === F8.n_countries ? `${F8.k}` : `${F8.k} of ${F8.n_countries}`, ids: ["F8"],
    text: `${F8.k === F8.n_countries ? `The ${F8.k} warmest years since 1880 have all come` : "of the warmest years since 1880 have come"} since ${F8.window_start} (NASA data). This is background only and does not pin the blame on any one country or event.`},
  trade: {tab: "What about imported goods?", big: usFlip ? "Not certain" : `${F1.value_1.toFixed(0)}% → ${F1.value_2.toFixed(0)}%`, ids: ["F1", "F2"], uncertain: !!usFlip,
    text: `Counting CO₂ from what each country uses, including imports, appears to make the good news smaller.${usFlip ? ` But one country, the ${usFlip.country}, can reverse that result.` : ""}`}
};
```

```js
const topic = view(chips(Object.keys(stories), {label: "Choose a question", format: (k) => stories[k].tab}));
```

```js
const story = stories[topic];
const src = {gcp: "Global Carbon Project via Our World in Data", ember: "Ember, Yearly Electricity Data (CC BY 4.0)"};
const signed = (v) => `${v > 0 ? "+" : "−"}${Math.abs(v).toFixed(1)}%`;
const pairs = (width, rows, {title, domain, y = "label"}) => Plot.plot({width, title, height: 50 + rows.length * 44, marginLeft: 125, marginRight: 50,
  x: {domain, label: "% →", grid: true}, y: {label: null, domain: rows.map((d) => d[y])},
  marks: [Plot.barX(rows, {y, x: "value", fill: "color"}), Plot.ruleX([0]),
    Plot.text(rows.filter((d) => d.value >= 0), {y, x: "value", text: (d) => `${Math.round(d.value * 10) / 10}%`, textAnchor: "start", dx: 5}),
    Plot.text(rows.filter((d) => d.value < 0), {y, x: "value", text: (d) => `${Math.round(d.value * 10) / 10}%`, textAnchor: "end", dx: -5})]});
const whyImports = () => html`<div class="why-box">
  <h3>Why count imports?</h3>
  <div class="why-cols">
    <div><b>${HERE}</b><span>Smoke from factories, cars and power plants inside the country.</span></div>
    <div><b>${USES}</b><span>${USES_HOW}</span></div>
  </div>
  <p>A country can cut the CO₂ released inside its borders by buying goods made elsewhere instead of making them itself. The world’s CO₂ doesn’t fall when that happens; it just moves. Counting CO₂ from what each country uses, including imports, tests whether a country’s fall is real or partly moved abroad.</p>
  <p class="why-note">The imports count is estimated from trade tables, ends in ${meta.consumption_year} (the “released here” count ends in ${meta.co2_year}) and is less certain. A country that is growing while cutting CO₂ on both counts is stronger evidence than one that qualifies on only one. <a href="./methods">How we count</a></p>
</div>`;
const chart = (width) => {
  if (topic === "power") { const lim = Math.ceil(Math.max(Math.abs(F5.value_2), Math.abs(F5.value_3))); const narrow = width < 500;
    const bars = [{k: "Per unit", v: F5.value_2}, {k: "In total", v: F5.value_3}];
    return html`<div>
    <p>This chart is the world as a whole from ${F5.window_start}. The count above is country by country from ${F6.window_start}.</p>
    ${Plot.plot({width, title: `Greenhouse gases (CO₂e) from the world's electricity: average change a year, ${F5.window_start}–${F5.window_end}`, height: 150, style: {fontSize: "13px"}, marginLeft: 75, marginRight: 20,
      x: {domain: narrow ? [-2 * lim, 2 * lim] : [-lim, lim], label: "% a year →", grid: true, ticks: 5}, y: {label: null, domain: bars.map((d) => d.k), padding: 0.2},
      marks: [Plot.barX(bars, {y: "k", x: "v", fill: (d) => (d.v < 0 ? COLORS.clean : COLORS.emissions)}),
        Plot.text(bars.filter((d) => d.v < 0), {y: "k", x: "v", text: (d) => signed(d.v), textAnchor: "end", dx: -6, fontWeight: 700}),
        Plot.text(bars.filter((d) => d.v >= 0), {y: "k", x: "v", text: (d) => signed(d.v), textAnchor: "start", dx: 6, fontWeight: 700}), Plot.ruleX([0])]})}
    ${note({unit: "average yearly change, %/yr", source: src.ember, year: F5.window_end, basis: "lifecycle gCO₂e/kWh and MtCO₂e, Ember's world total"})}</div>`; }
  if (topic === "pace") { const top = findings.f3_pct.slice(0, 8); return html`<div>
    <p class="caution">A sharp fall can be caused by war or an economic crisis rather than government policy. This chart does not show the cause.</p>
    ${Plot.plot({width, title: "The fastest cutters, % a year since 2010", height: 40 + top.length * 28, marginLeft: 100,
      x: {domain: [Math.min(-8, d3.min(top, (d) => d.trend_pct_yr) - 0.5), 0], label: "% a year", grid: true}, y: {label: null, domain: top.map((d) => d.country)},
      marks: [Plot.barX(top, {y: "country", x: "trend_pct_yr", fill: (d) => (d.trend_pct_yr <= F4.value_2 ? COLORS.clean : COLORS.neutral), channels: {Country: "country"}, tip: {format: {y: false}}, href: (d) => `./country?c=${encodeURIComponent(d.country)}`}),
        Plot.ruleX([F4.value_2], {stroke: COLORS.emissions, strokeDasharray: "4,3", strokeWidth: 2}), Plot.ruleX([0])]})}
    ${note({unit: `average yearly change, %/yr; dashed line = ${F4.value_2.toFixed(1)} %/yr pace (our arithmetic from the IPCC's 48% median cut)`, source: src.gcp, year: `${F4.window_end} (preliminary)`, basis: CO2_PROD, extra: "Only countries with a statistically clear fall are shown. Click a bar to open the country."})}</div>`; }
  if (topic === "fair") { const rows = [
      {label: "Share of people", value: F7.value_1, color: COLORS.neutral}, {label: "Share of CO₂", value: F7.value_2, color: COLORS.emissions}];
    const rows2 = [{label: "Share of people", value: F7c.value_1, color: COLORS.neutral}, {label: "Share of CO₂", value: F7c.value_2, color: COLORS.emissions}];
    return html`<div>${pairs(width, rows, {title: `CO₂ released in each country, ${F7.window_end}`, domain: [0, 100]})}
    ${pairs(width, rows2, {title: `CO₂ from what each country uses, including imports, ${F7c.window_end}`, domain: [0, 100]})}
    ${note({unit: "% of the countries studied", source: src.gcp, year: `${F7.window_end} (preliminary) / ${F7c.window_end}`, basis: `${CO2_PROD}. ${CO2_CONS}`, extra: `${F7.n_countries} countries for CO₂ released in each country, ${F7c.n_countries} for CO₂ including imports, each with at least 1M people.`})}</div>`; }
  if (topic === "warm") { const temp = warming.temperature.filter((d) => d.year >= 1950);
    const hot = new Set(d3.sort(warming.temperature, (d) => -d.anomaly_vs_1880_1900_c).slice(0, F8.n_countries).map((d) => d.year));
    const co2 = warming.co2_world.filter((d) => d.year >= 1950);
    return html`<div>${Plot.plot({width, title: `Temperature: the ${F8.n_countries} warmest years are highlighted`, height: 260, x: {label: null, tickFormat: "d"}, y: {label: "°C above the 1880–1900 average", grid: true},
      marks: [Plot.ruleY([0]), Plot.rectY(temp, {x1: (d) => d.year - 0.45, x2: (d) => d.year + 0.45, y: "anomaly_vs_1880_1900_c", channels: {Year: (d) => String(d.year)}, fill: (d) => (hot.has(d.year) ? COLORS.emissions : COLORS.gap), tip: {format: {x: false, fill: false}}})]})}
    ${note({unit: "°C, annual mean", source: "NASA GISS/GISTEMP v4", year: meta.temperature_year, basis: "Shifted by us from NASA's 1951–1980 base to the 1880–1900 average (the IPCC uses 1850–1900)"})}
    ${Plot.plot({width, title: "World fossil CO₂, excl. international aviation and shipping", height: 220, x: {label: null, tickFormat: "d"}, y: {label: "Billion tonnes (Gt) a year", grid: true},
      marks: [Plot.areaY(co2, {x: "year", y: "co2_gt", fill: COLORS.emissions, fillOpacity: 0.25}), Plot.lineY(co2, {x: "year", y: "co2_gt", stroke: COLORS.emissions, channels: {Year: (d) => String(d.year)}, tip: {format: {x: false}}}), Plot.ruleY([0])]})}
    ${note({unit: `Gt CO₂ per year (${CO2_WORLD_SUM.toLowerCase()})`, source: src.gcp, year: `${meta.co2_year} (preliminary)`, basis: CO2_PROD, extra: `${PRELIM} Our World in Data's "World" total is higher because it also includes international aviation and shipping.`})}</div>`; }
  const rows = [
    {label: "CO₂ released\nhere", value: F1.value_1, color: COLORS.neutral},
    {label: "CO₂ from what\nthis country uses,\nincluding imports", value: F1.value_2, color: "#4b2e83"},
    {label: usFlip?.is_absolute ? "…if the US did not count" : "…if the US counted", value: usFlip?.consumption_pct_if_flipped, color: "#d6609d"}].filter((d) => d.value != null);
  return html`<div>${pairs(width, rows, {title: "Share of CO₂ from countries that grew while cutting CO₂", domain: [0, 40]})}
    ${note({unit: "% of the group's CO₂", source: `${src.gcp}; World Bank WDI`, year: F1.window_end, basis: `${CO2_PROD}. ${CO2_CONS}`,
      extra: usFlip ? `Third bar: if the United States ${usFlip.is_absolute ? "did not count" : "counted"}, the "released here" figure would be ${usFlip.production_pct_if_flipped.toFixed(1)}% and the "including imports" figure ${usFlip.consumption_pct_if_flipped.toFixed(1)}%.` : ""})}
    <p>Of the ${F1.n_countries} countries with data on both counts (2010–${F2.window_end}), ${F2.n_countries} grew their economies while cutting the CO₂ released in each country. ${byId.F2.story.left} Counting CO₂ from what each country uses, including imports, ${F2.k} of them drop off that list and ${F2.k2} others join it. ${byId.F2.story.joined}</p></div>`;
};
display(html`<div class="card story">
  <div class="story-head"><div class=${story.uncertain ? "big uncertain" : "big"}>${story.big}</div><p class="story-text">${story.text}</p></div>
  ${story.ids.map((id) => byId[id].robust === false ? html`<div class="not-robust">${byId[id].caveat}</div>` : "")}
  ${topic === "trade" ? whyImports() : ""}
  ${resize((width) => chart(width))}
  <details class="how"><summary>About these figures</summary>${story.ids.map((id) => html`<p>${byId[id].definition ?? byId[id].sentence} ${byId[id].footer}</p>`)}
  <p><a href=${byId[story.ids[0]].page}>See the data: ${byId[story.ids[0]].question} →</a></p></details>
</div>`);
```

## How is your country doing?

```js
const names = countries.map((d) => d.country).sort();
const countryInput = Inputs.select(names, {label: "Country", value: "India"});
const picked = view(countryInput);
```

```js
display(html`<div class="chips" role="group" aria-label="Quick picks">${["China", "United States", "India", "Germany", "United Kingdom", "Brazil"].map((n) => {
  const b = html`<button type="button" class="chip" aria-pressed=${String(n === picked)}>${n}</button>`;
  b.onclick = () => { countryInput.value = n; countryInput.dispatchEvent(new Event("input", {bubbles: true})); };
  return b; })}</div>`);
display(resize((width) => countryView(countries.find((d) => d.country === picked), meta, width, decoupling)));
```

${html`<p><a href=${`./country?c=${encodeURIComponent(picked)}`}>All the facts for ${picked} →</a></p>`}

${plainWords()}

<p class="foot">Each finding is tested automatically. If the data stops supporting one, the site does not update. <a href="./findings">All eight findings</a> · Data years: CO₂ released here ${meta.co2_year} (preliminary) · CO₂ including imports ${meta.consumption_year} · GDP ${meta.gdp_year} · power ${meta.power_year} · temperature ${meta.temperature_year}. Built ${meta.built}; not live.</p>

import * as Plot from "npm:@observablehq/plot";
import {html} from "npm:htl";
import {note, dot, CO2_PROD, CO2_CONS, HERE, USES, USES_HOW, naText, fallUnsure} from "./common.js";

// A row of real buttons that behaves like an input: use with view().
export function chips(options, {value = options[0], format = (d) => d, label} = {}) {
  const el = html`<div class="chips" role="group" aria-label=${label}></div>`;
  el.value = value;
  const buttons = options.map((o) => {
    const b = html`<button type="button" class="chip">${format(o)}</button>`;
    b.onclick = () => { el.value = o; paint(); el.dispatchEvent(new Event("input", {bubbles: true})); };
    el.append(b);
    return b;
  });
  const paint = () => buttons.forEach((b, i) => b.setAttribute("aria-pressed", String(options[i] === el.value)));
  paint();
  return el;
}

const signed = (x) => (x == null ? "n/a" : `${x > 0 ? "+" : x < 0 ? "−" : ""}${Math.abs(x).toFixed(1)}%`);

// One country at a glance: used on the Overview and the Country page.
export function countryView(c, meta, width, decoupling) {
  const pick = (rows, f) => rows.filter(f).sort((a, b) => (b.window_end ?? b.year) - (a.window_end ?? a.year))[0];
  const prod = pick(c.decoupling, (d) => d.basis === "production" && d.window_start === 2010);
  const cons = pick(c.decoupling, (d) => d.basis === "consumption" && d.window_start === 2010);
  const fair = pick(c.fairness, (d) => d.basis === "production");
  const power = pick(c.power, (d) => d.window_start === 2010);
  // The 95% range is only in the decoupling table.
  const full = (d) => d && decoupling.find((x) => x.iso_code === c.iso_code && x.basis === d.basis && x.window_start === d.window_start && x.window_end === d.window_end);
  const verdict = (label, d) => html`<div class="verdict"><div class="eyebrow">${label}</div>
    <div class="verdict-text">${dot(d?.class_name)}</div>
    <div class="foot">${d ? `2010–${d.window_end}${fallUnsure(full(d)) ? " · fall not certain" : ""}${d.robust === false ? " · group not certain: a slightly different method could give another answer" : ""}${d.na_reason ? ` · ${naText(d.na_reason)}` : ""}` : "No data"}</div></div>`;
  const stat = (value, label) => html`<div class="stat"><strong>${value}</strong><span>${label}</span></div>`;
  const lines = c.series.flatMap((d) => [
    {year: d.year, value: d.co2_mt, kind: HERE},
    {year: d.year, value: d.consumption_co2_mt, kind: USES}]).filter((d) => d.value != null);
  return html`<div class="card explorer">
    <h3 class="country-name">${c.country}</h3>
    <div class="verdicts">${verdict(HERE, prod)}${verdict(USES, cons)}</div>
    <p class="foot">“${USES}”: ${USES_HOW}</p>
    <div class="stats">
      ${stat(signed(prod?.gdp_trend_pct_yr), "economy, yearly average since 2010")}
      ${stat(signed(prod?.co2_trend_pct_yr), "CO₂, yearly average since 2010")}
      ${stat(fair?.co2_per_capita_t == null ? "n/a" : `${fair.co2_per_capita_t.toFixed(1)} t`, `CO₂ per person, ${fair?.year ?? ""}`)}
      ${stat(power?.latest_intensity == null ? "n/a" : `${Math.round(power.latest_intensity)} g`, `CO₂e per kWh of electricity, ${power?.latest_generation_year ?? ""}`)}
    </div>
    ${Plot.plot({width: Math.max(280, width - 40), height: 260, title: "CO₂ over time", x: {label: null, tickFormat: "d"},
      y: {label: "Million tonnes of CO₂ a year", grid: true},
      color: {domain: [HERE, USES], range: ["#a63a00", "#4b2e83"], legend: true},
      marks: [Plot.ruleY([0]), Plot.lineY(lines, {x: "year", y: "value", stroke: "kind", strokeWidth: 2, channels: {Year: (d) => String(d.year), Counted: "kind"}, tip: {format: {x: false, stroke: false, z: false}}})]})}
    ${note({unit: "Mt CO₂ per year; per person in tonnes; electricity in lifecycle gCO₂e/kWh", source: "Global Carbon Project via Our World in Data; World Bank (GDP); Ember (electricity)",
      year: `${HERE}: ${meta.co2_year} (preliminary) · ${USES}: ${meta.consumption_year}`, basis: `${CO2_PROD}. ${CO2_CONS}`})}
  </div>`;
}

// Click or tap a scatter plot: choose the nearest dot (works with mouse and touch).
export function onPick(plot, data, x, y, choose) {
  const svg = plot.tagName.toLowerCase() === "svg" ? plot : [...plot.querySelectorAll("svg")].at(-1);
  svg.addEventListener("click", (event) => {
    const box = svg.getBoundingClientRect(), k = box.width / svg.width.baseVal.value;
    const px = (event.clientX - box.left) / k, py = (event.clientY - box.top) / k;
    const xs = plot.scale("x"), ys = plot.scale("y");
    let best, dist = 24;
    for (const d of data) {
      const h = Math.hypot(xs.apply(d[x]) - px, ys.apply(d[y]) - py);
      if (h < dist) { best = d; dist = h; }
    }
    if (best) choose(best);
  });
}

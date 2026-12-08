import * as Plot from "npm:@observablehq/plot";
import {html} from "npm:htl";
import {note, COLORS} from "./common.js";

// Movement is only used to show change: over time, or between two choices.
// Nothing moves if the reader's device asks for less motion.
const still = () => matchMedia("(prefers-reduced-motion: reduce)").matches;
const barKeys = new Map(), dotPositions = new Map();

// Bars grow from zero when the reader first sees them or changes a choice.
export function growBars(plot, id, key) {
  const same = barKeys.get(id) === key;
  barKeys.set(id, key);
  if (same || still()) return plot;
  plot.querySelectorAll("g[aria-label=bar] rect").forEach((r) => {
    r.style.transformBox = "fill-box"; r.style.transformOrigin = "left";
    r.animate([{transform: "scaleX(0)"}, {transform: "scaleX(1)"}], {duration: 1200, easing: "ease-out"});
  });
  return plot;
}

// Country dots glide from where they were to where the new choice puts them.
export function glide(plot, id, data, width) {
  const before = dotPositions.get(id), now = new Map();
  plot.querySelector("g[aria-label=dot]")?.querySelectorAll("circle").forEach((c) => {
    const name = data[c.__data__]?.country, x = +c.getAttribute("cx"), y = +c.getAttribute("cy");
    now.set(name, [x, y]);
    if (!before || before.width !== width || still()) return;
    const from = before.now.get(name);
    if (!from) c.animate([{opacity: 0}, {opacity: 1}], {duration: 1600});
    else if (from[0] !== x || from[1] !== y) c.animate([{transform: `translate(${from[0] - x}px, ${from[1] - y}px)`}, {transform: "translate(0, 0)"}], {duration: 1600, easing: "ease-in-out"});
  });
  dotPositions.set(id, {width, now});
  return plot;
}

// The world's electricity, year by year: two charts, one shared year.
export function worldPower(rows, invalidation) {
  const first = rows[0].year, last = rows.at(-1).year;
  const panels = [
    {title: "Pollution for each kWh", key: "intensity_gco2e_per_kwh", color: COLORS.clean, y: "gCO₂e/kWh",
      say: (v) => `${Math.round(v)} grams`, unit: "gCO₂e per kWh generated", basis: "Lifecycle emissions per unit of generation (not a Scope 2 factor)"},
    {title: "Total pollution from power", key: "emissions_mtco2e", color: COLORS.emissions, y: "Billion tonnes CO₂e a year", scale: 1 / 1000,
      say: (v) => `${v.toFixed(1)} billion tonnes`, unit: "billion tonnes CO₂e per year", basis: "Lifecycle emissions from electricity generation"}
  ];
  const slider = html`<input type="range" class="tl-slider" aria-label="Year" min="0" max=${rows.length - 1}>`;
  const button = html`<button type="button" class="chip tl-play"></button>`;
  const year = html`<p class="tl-readout"></p>`;
  for (const p of panels) {
    p.value = (d) => d[p.key] * (p.scale ?? 1);
    p.readout = html`<p class="tl-readout"></p>`;
    p.chart = html`<div></div>`;
    p.width = 0;
  }
  let i = rows.length - 1, timer = null;
  function draw(p) {
    if (!p.width) return;
    p.chart.replaceChildren(Plot.plot({width: p.width, height: 220, ariaLabel: `${p.title}, world, ${first} to ${rows[i].year}`,
      x: {domain: [first, last], label: null, tickFormat: "d", ticks: 5}, y: {domain: [0, Math.max(...rows.map(p.value)) * 1.08], label: p.y, grid: true},
      marks: [Plot.ruleY([0]), Plot.lineY(rows.slice(0, i + 1), {x: "year", y: p.value, stroke: p.color, strokeWidth: 2.5}),
        Plot.dot([rows[i]], {x: "year", y: p.value, fill: p.color, r: 5})]}));
  }
  function show() {
    slider.value = i;
    slider.setAttribute("aria-valuetext", String(rows[i].year));
    button.textContent = timer ? "❚❚ Pause" : "▶ Play";
    year.replaceChildren(html`<span class="tl-year">${rows[i].year}</span>`);
    for (const p of panels) { p.readout.replaceChildren(html`<strong style=${`color:${p.color}`}>${p.say(p.value(rows[i]))}</strong>`); draw(p); }
  }
  const stop = () => { clearInterval(timer); timer = null; show(); };
  const play = () => {
    if (i >= rows.length - 1) i = 0;
    clearInterval(timer);
    timer = setInterval(() => { if (i >= rows.length - 1) stop(); else { i++; show(); } }, 450);
    show();
  };
  button.onclick = () => (timer ? stop() : play());
  slider.oninput = () => { i = +slider.value; stop(); };
  let started = false;
  const observers = panels.map((p) => {
    const o = new ResizeObserver(([entry]) => {
      const w = Math.floor(entry.contentRect.width);
      if (!w || w === p.width) return;
      p.width = w; draw(p);
      if (!started) { started = true; if (!still()) play(); }
    });
    o.observe(p.chart);
    return o;
  });
  invalidation?.then(() => { observers.forEach((o) => o.disconnect()); clearInterval(timer); });
  show();
  return html`<div class="card timeline">${year}<div class="tl-controls">${button}${slider}</div>
    <div class="grid grid-cols-2">${panels.map((p) => html`<div><h3>${p.title}</h3>${p.readout}${p.chart}
      ${note({unit: p.unit, source: "Ember, Yearly Electricity Data (CC BY 4.0), Ember's world total", year: last, basis: p.basis})}</div>`)}</div></div>`;
}

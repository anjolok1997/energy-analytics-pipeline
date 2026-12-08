import * as Plot from "npm:@observablehq/plot";
import {html} from "npm:htl";
import {note, COLORS, CO2_PROD, CO2_WORLD_SUM, PRELIM} from "./common.js";
import {chips} from "./ui.js";

// "Watch it change": one bar per year since 1950, revealed in order. Axes stay fixed and bars
// start at 0. Plays once, can be paused or dragged, and stays still if the reader asks for less motion.
export function timeline(warming, meta, invalidation) {
  const views = {
    temp: {tab: "World temperature", rows: warming.temperature.filter((d) => d.year >= 1950), key: "anomaly_vs_1880_1900_c",
      color: COLORS.emissions, y: "°C above the 1880–1900 average",
      say: (v) => `${v.toFixed(1)} °C`, what: "warmer than the 1880–1900 average",
      note: () => note({unit: "°C, annual mean", source: "NASA GISS/GISTEMP v4", year: meta.temperature_year,
        basis: "Shifted by us from NASA's 1951–1980 base to the 1880–1900 average (the IPCC uses 1850–1900)"})},
    co2: {tab: "World CO₂", rows: warming.co2_world.filter((d) => d.year >= 1950), key: "co2_gt",
      color: "#4b5563", y: `Billion tonnes of fossil CO₂ a year (${meta.co2_year} is preliminary)`,
      say: (v) => `${v.toFixed(1)} billion tonnes`, what: "of fossil CO₂ from countries that year, not counting international flights and shipping",
      note: () => note({unit: `Gt CO₂ per year (${CO2_WORLD_SUM.toLowerCase()})`, source: "Global Carbon Project via Our World in Data",
        year: `${meta.co2_year} (preliminary)`, basis: CO2_PROD, extra: PRELIM})}
  };
  const still = matchMedia("(prefers-reduced-motion: reduce)").matches;
  const pick = chips(Object.keys(views), {label: "What to watch", format: (k) => views[k].tab});
  const readout = html`<p class="tl-readout"></p>`;
  const chart = html`<div></div>`;
  const button = html`<button type="button" class="chip tl-play"></button>`;
  const slider = html`<input type="range" class="tl-slider" aria-label="Year">`;
  const foot = html`<div></div>`;
  const root = html`<div class="card story timeline"><h2 class="tl-title">Watch the change since 1950</h2>
    ${pick}${readout}${chart}<div class="tl-controls">${button}${slider}</div>${foot}</div>`;
  let view = views.temp, i = view.rows.length - 1, timer = null, bars = [], width = 0;

  function show() {
    const d = view.rows[i];
    bars.forEach((b, j) => (b.style.opacity = j <= i ? 1 : 0.08));
    readout.replaceChildren(html`<span class="tl-year">${d.year}</span> <strong style=${`color:${view.color}`}>${view.say(d[view.key])}</strong> <span>${view.what}${view === views.co2 && d.year === meta.co2_year ? " (preliminary)" : ""}</span>`);
    slider.value = i;
    slider.setAttribute("aria-valuetext", `${d.year}: ${view.say(d[view.key])} ${view.what}`);
    button.textContent = timer ? "❚❚ Pause" : "▶ Play";
  }
  function draw() {
    if (!width) return;
    const plot = Plot.plot({width, height: width < 500 ? 200 : 240, ariaLabel: `${view.tab}, one bar for each year from 1950`,
      x: {label: null, tickFormat: "d"}, y: {label: view.y, grid: true},
      marks: [Plot.rectY(view.rows, {x1: (d) => d.year - 0.42, x2: (d) => d.year + 0.42, y: view.key, fill: view.color}), Plot.ruleY([0])]});
    chart.replaceChildren(plot);
    bars = [...plot.querySelectorAll("g[aria-label=rect] rect")];
    show();
  }
  function stop() { clearInterval(timer); timer = null; show(); }
  function play() {
    if (i >= view.rows.length - 1) i = 0;
    clearInterval(timer);
    timer = setInterval(() => { if (i >= view.rows.length - 1) stop(); else { i++; show(); } }, 180);
    show();
  }
  function choose() {
    view = views[pick.value];
    slider.min = 0; slider.max = view.rows.length - 1;
    i = view.rows.length - 1; stop(); foot.replaceChildren(view.note()); draw();
    if (!still) play();
  }
  button.onclick = () => (timer ? stop() : play());
  slider.oninput = () => { i = +slider.value; stop(); };
  pick.addEventListener("input", (e) => { e.stopPropagation(); choose(); });
  slider.min = 0; slider.max = view.rows.length - 1; foot.replaceChildren(view.note());

  let started = false;
  const observer = new ResizeObserver(([entry]) => {
    const w = Math.floor(entry.contentRect.width);
    if (!w || w === width) return;
    width = w; draw();
    if (!started) { started = true; if (!still) play(); }
  });
  observer.observe(chart);
  invalidation?.then(() => { observer.disconnect(); clearInterval(timer); });
  return root;
}

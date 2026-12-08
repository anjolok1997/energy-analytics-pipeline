import {html} from "npm:htl";

// One colour per decoupling group, used on every page (colour-blind safe, checked with a colour-vision simulation).
export const CLASS_NAMES = [
  "Absolute decoupling",
  "Flat emissions",
  "Relative decoupling",
  "Coupled",
  "Emissions falling, economy flat or shrinking",
  "Emissions flat or rising, economy flat or shrinking",
  "n/a"
];
export const CLASS_COLORS = ["#00604f", "#56b4e9", "#e69f00", "#a63a00", "#4b2e83", "#d6609d", "#bdbdbd"];
export const classColor = {domain: CLASS_NAMES, range: CLASS_COLORS, legend: true};
export const COLORS = {clean: "#00604f", emissions: "#a63a00", temperature: "#b45309", neutral: "#6b7280", gap: "#bdbdbd"};

export const CO2_PROD = "Fossil CO₂ (fossil fuels + cement), territorial, excluding land use. CO₂ only, not all greenhouse gases";
export const CO2_CONS = "Fossil CO₂ adjusted for trade (consumption-based), excluding land use. CO₂ only";
export const GDP = "GDP, PPP, constant 2021 international $ (World Bank)";
// World total shown on the Overview: the sum of countries, so it leaves out international
// aviation and shipping (bunker fuels), which no country is assigned. OWID's "World" row
// includes them, which is why it is about 1.2 Gt higher.
export const CO2_WORLD_SUM = "Sum of countries, excl. international aviation and shipping";
export const PRELIM = "The latest year's CO₂ figures are preliminary: the Global Carbon Project usually revises them in its next release.";

// The three statistical terms used across the site, in plain words.
export const PLAIN = [
  ["Trend (%/yr)", "the average yearly change over the whole period. It is fitted through every year's value (a log-linear trend), so one unusual first or last year can't decide it."],
  ["95% range", "the band the underlying yearly change very likely lies in, given the ups and downs from year to year. When the whole band is below zero, the fall is statistically clear."],
  ["Robust", "the country lands in the same group with a second way of fitting the trend that is less swayed by unusual years (Theil–Sen) and with the period starting in 2015, and none of its trends is within 0.1 %/yr of a group line. Not robust means a small change in method or data could move it to another group."]
];
// Plain-English names for the decoupling groups; the formal name stays in the data and Methods.
export const PLAIN_GROUP = {
  "Absolute decoupling": "Economy up, CO₂ down",
  "Flat emissions": "Economy up, CO₂ flat",
  "Relative decoupling": "CO₂ up, but more slowly than the economy",
  "Coupled": "CO₂ up as fast as the economy, or faster",
  "Emissions falling, economy flat or shrinking": "CO₂ down, economy not growing",
  "Emissions flat or rising, economy flat or shrinking": "CO₂ not falling, economy not growing",
  "n/a": "Not enough data"
};
export const plainGroup = (name) => PLAIN_GROUP[name ?? "n/a"] ?? name;

export function plainWords() {
  return html`<details class="plain"><summary>What the terms mean</summary><dl>${PLAIN.map(([t, d]) => html`<dt>${t}</dt><dd>${d}</dd>`)}${Object.entries(PLAIN_GROUP).map(([t, d]) => html`<dt>${d}</dt><dd>formal name: ${t}</dd>`)}</dl></details>`;
}

// Footer under every chart: unit, source, data year and basis (acceptance check).
export function note({unit, source, year, basis, extra}) {
  return html`<div class="foot"><b>Unit:</b> ${unit} · <b>Source:</b> ${source} · <b>Data year:</b> ${year}${
    basis ? html` · <b>Basis:</b> ${basis}` : ""}${extra ? html`<details><summary>How to read this chart</summary>${extra}</details>` : ""}</div>`;
}

export const fmt = {
  pct: (x, d = 0) => (x == null ? "n/a" : `${x.toFixed(d)}%`),
  trend: (x) => (x == null ? "n/a" : `${x > 0 ? "+" : ""}${x.toFixed(1)} %/yr`),
  ci: (lo, hi) => (lo == null ? "" : `(${lo.toFixed(1)} to ${hi.toFixed(1)})`),
  mt: (x) => (x == null ? "n/a" : `${Math.round(x).toLocaleString("en-GB")} Mt`),
  num: (x, d = 0) => (x == null ? "n/a" : x.toLocaleString("en-GB", {maximumFractionDigits: d, minimumFractionDigits: d})),
  g: (x) => (x == null ? "n/a" : `${Math.round(x)} g`)
};

export function dot(className) {
  const i = CLASS_NAMES.indexOf(className ?? "n/a");
  return html`<span class="dot" style="background:${CLASS_COLORS[i < 0 ? 6 : i]}"></span>${plainGroup(className)}`;
}

export function findingRow(findings, id, start = 2010) {
  return findings.rows.find((r) => r.finding_id === id && (r.window_start === start || id === "F5" || id.startsWith("F7") || id === "F8"));
}

// Shown when a source couldn't be downloaded and the build used its last good copy.
const SOURCE_NAMES = {owid_energy: "Our World in Data energy", owid_co2: "Global Carbon Project CO₂ (via OWID)",
  worldbank: "World Bank GDP and population", ember: "Ember electricity", gistemp: "NASA GISTEMP temperature",
  noaa_roni: "NOAA El Niño index (RONI)"};
export function staleBanner(meta) {
  if (!meta.stale?.length) return "";
  return html`<div class="stale"><b>Stale data:</b> ${meta.stale.map((d) => `${SOURCE_NAMES[d.source] ?? d.source} (last good copy from ${String(d.data_fetched_at).slice(0, 10)})`).join(", ")}. The source couldn't be reached when this site was built, so its figures may be out of date. Details on the <a href="./data-health">Data health</a> page.</div>`;
}

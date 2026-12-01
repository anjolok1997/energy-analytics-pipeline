import {html} from "npm:htl";

// One colour per decoupling group, used on every page (colour-blind safe, Dark2).
export const CLASS_NAMES = [
  "Absolute decoupling",
  "Flat emissions",
  "Relative decoupling",
  "Coupled",
  "Emissions falling, economy flat or shrinking",
  "Emissions flat or rising, economy flat or shrinking",
  "n/a"
];
export const CLASS_COLORS = ["#1b9e77", "#66a61e", "#e6ab02", "#d95f02", "#7570b3", "#e7298a", "#bdbdbd"];
export const classColor = {domain: CLASS_NAMES, range: CLASS_COLORS, legend: true};
export const COLORS = {clean: "#1b9e77", emissions: "#d95f02", temperature: "#b45309", neutral: "#6b7280", gap: "#bdbdbd"};

export const CO2_PROD = "Fossil CO₂ (fossil fuels + cement), territorial, excluding land use. CO₂ only, not all greenhouse gases";
export const CO2_CONS = "Fossil CO₂ adjusted for trade (consumption-based), excluding land use. CO₂ only";
export const GDP = "GDP, PPP, constant 2021 international $ (World Bank)";

// Footer under every chart: unit, source, data year and basis (acceptance check).
export function note({unit, source, year, basis, extra}) {
  return html`<div class="foot"><b>Unit:</b> ${unit} · <b>Source:</b> ${source} · <b>Data year:</b> ${year}${
    basis ? html` · <b>Basis:</b> ${basis}` : ""}${extra ? html`<br>${extra}` : ""}</div>`;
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
  return html`<span class="dot" style="background:${CLASS_COLORS[i < 0 ? 6 : i]}"></span>${className ?? "n/a"}`;
}

export function findingRow(findings, id, start = 2010) {
  return findings.rows.find((r) => r.finding_id === id && (r.window_start === start || id === "F5" || id.startsWith("F7") || id === "F8"));
}

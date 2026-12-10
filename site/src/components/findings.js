// Finding sentences: fixed templates,
// with every value filled from mart_findings. No generated text: if a claim guard fails,
// the build fails and a person rewrites the template.
import {unsureCount} from "./common.js";

// Margin-of-error clause for a list of countries whose CO₂ fell on the central estimate.
const margin = (list, of, what, zero) => {
  const m = list.length, n = unsureCount(list), who = m === 1 ? "that one country" : null;
  if (!m) return "";
  if (!n) return `For ${who ?? `all ${of}${m}`}, the whole 95% range shows ${zero} falling`;
  return `For ${who ?? `${n} of ${of}${m}`}, we can’t be sure ${what} fell`;
};

const r = (x, d = 1) => (x == null ? "n/a" : Number(x).toFixed(d));
const p0 = (x) => (x == null ? "n/a" : `${Math.round(x)}%`);
const ordinal = (n) => (n == null ? "n/a" : `${n}${["th", "st", "nd", "rd"][(n % 100 > 10 && n % 100 < 14) || n % 10 > 3 ? 0 : n % 10]}`);
const list = (xs) => (xs.length <= 1 ? xs.join("") : `${xs.slice(0, -1).join(", ")} and ${xs[xs.length - 1]}`);
// Copernicus ERA5 rank of 2025, quoted on the Climate context page (Copernicus C3S, Jan 2026).
// Typed by hand from that source, so it is only shown while NASA's latest year is 2025.
const COPERNICUS_RANK = {2025: 3};

export function findingCards(f, meta, decoupling) {
  const get = (id, start) => f.rows.find((x) => x.finding_id === id && (start == null || x.window_start === start));
  const F1 = get("F1", 2010), F1b = get("F1", 2015), F2 = get("F2", 2010), F3 = get("F3", 2010);
  const F4 = get("F4", 2010), F5 = get("F5"), F6 = get("F6", 2010), F7 = get("F7"), F7c = get("F7c"), F8 = get("F8");
  const w = f.f5;
  const named6 = f.f6_named.map((d) => d.country);
  const pivots = f.f1_pivots.filter((d) => d.window_start === 2010);
  const pivots15 = f.f1_pivots.filter((d) => d.window_start === 2015);
  const prelim = (y) => (y === meta.co2_year ? `${y}; ${y} figures are preliminary` : `${y}`);
  const the = (c) => (["United States", "United Kingdom", "Netherlands", "Philippines", "United Arab Emirates", "Democratic Republic of Congo"].includes(c) ? `the ${c}` : c);
  const poss = (c) => (c.endsWith("s") ? `${the(c)}'` : `${the(c)}'s`);
  // F2's starting list: "economy up, CO₂ down" on CO₂ released here, among countries with both counts.
  const windowRows = (basis) => decoupling.filter((d) => d.basis === basis && d.window_start === 2010 && d.window_end === F2.window_end);
  const bothCounts = new Set(windowRows("consumption").filter((d) => d.class_id !== 7).map((d) => d.iso_code));
  const f2Down = windowRows("production").filter((d) => d.class_name === "Absolute decoupling" && bothCounts.has(d.iso_code));
  if (f2Down.length !== F2.n_countries) throw new Error("F2: country list does not match the finding");
  // Countries that join the list only when imports are counted.
  const grouped = new Set(windowRows("production").filter((d) => d.class_id !== 7).map((d) => d.iso_code));
  const downHere = new Set(f2Down.map((d) => d.iso_code));
  const f2Join = windowRows("consumption").filter((d) => d.class_name === "Absolute decoupling" && grouped.has(d.iso_code) && !downHere.has(d.iso_code));
  if (f2Join.length !== F2.k2) throw new Error("F2: joining countries do not match the finding");
  const lower = (s) => s.replace(/^F/, "f");
  const joinClause = margin(f2Join, "the ", "CO₂ including imports", "CO₂ including imports");
  const f2Unsure = `${[margin(f2Down, "the ", "CO₂ released there", "CO₂ released there"), lower(joinClause)].filter(Boolean).join("; ")}.`;
  const sentenceCase = (s) => (s ? `${s}.` : "");
  const f2Story = {
    left: sentenceCase(margin(f2Down, "the ", "that CO₂", "that CO₂")),
    joined: sentenceCase(margin(f2Join, "those ", "that CO₂", "that CO₂"))};
  const itsCO2 = (basis) => (basis === "production" ? "CO₂ released in the country" : "CO₂ from what it uses, including imports,");
  const f2Changes = F2.k + F2.k2, f2NotRobust = f.f2_moves.filter((d) => !d.robust_both).length;
  const f2Split = `${F2.k} drop off the list, ${F2.k2} join it`;
  const f6Years = list(f.f6_years.map((d) => d.year).map(String)).replace(" and ", " or ");
  const f6NoData = F6.value_3 ?? 0, f6Small = (F6.value_1 ?? 0) - f6NoData;
  const f6Clean = f.f6_clean_left_out.map((d) => d.country);
  const f2Base = `Of the ${F2.n_countries} countries that decoupled absolutely on CO₂ released in each country over 2010–${F2.window_end}, ${F2.k} did not on CO₂ from what each country uses, including imports. ${r(F2.value_1, 0)} moved to flat emissions (that CO₂ within ±0.5 %/yr), ${r(F2.value_2, 0)} to relative decoupling and ${r(F2.value_3, 0)} to coupled. In the other direction, ${F2.k2} countries decoupled absolutely only when imports are included.`;
  const f1Base = `Among the ${F1.n_countries} countries with data on both CO₂ released in each country and CO₂ from what each country uses, including imports, those that decoupled absolutely (economy growing, CO₂ falling by more than 0.5% a year) over 2010–${F1.window_end} emitted ${r(F1.value_1)}% of the group's CO₂ released in each country in ${F1.window_end}. Counting CO₂ from what each country uses, including imports, the countries that decoupled absolutely emitted ${r(F1.value_2)}% of the group's CO₂ on that count. Fossil CO₂, excluding land use; data to ${F1.window_end}.`;
  return [
    {
      id: "F1", question: "Decoupling", page: "./decoupling",
      headline: `${r(F1.value_1)}% → ${r(F1.value_2)}%`,
      title: pivots.length ? `Counting trade shrinks absolute decoupling, but it depends on ${list(pivots.map((d) => the(d.country)))}` : "Counting trade shrinks absolute decoupling",
      robust: pivots.length === 0,
      caveat: pivots.map((d) => `Not robust: depends on ${the(d.country)}. Its ${itsCO2(d.basis)} ${d.co2_trend < 0 ? "fell" : "rose"} ${Math.abs(d.co2_trend).toFixed(2)}% a year, ${d.is_absolute ? "just past" : "just short of"} the 0.5% cut-off for decoupling. If ${the(d.country)} ${d.is_absolute ? "did not count" : "counted"} as decoupling, ${r(F1.value_1)}% → ${r(F1.value_2)}% would become ${r(d.production_pct_if_flipped)}% → ${r(d.consumption_pct_if_flipped)}% and the result would reverse.`).join(" "),
      // The Overview card already shows the borderline note as its caveat, so its definition leaves it out.
      definition: pivots.length ? f1Base : undefined,
      sentence: f1Base
        + (pivots.length ? pivots.map((d) => ` Not robust: for ${the(d.country)}, ${itsCO2(d.basis)} ${d.co2_trend < 0 ? "fell" : "rose"} ${Math.abs(d.co2_trend).toFixed(2)}% a year, within 0.1 of the 0.5% cut-off for absolute decoupling, so it ${d.is_absolute ? "just counts" : "just misses counting"} as absolute decoupling. If it ${d.is_absolute ? "did not count" : "counted"}, the figures would be ${r(d.production_pct_if_flipped)}% vs ${r(d.consumption_pct_if_flipped)}%, and the result would reverse.`).join("") : " No single borderline country reverses this result."),
      footer: `${F1.n_countries} of ${meta.universe} countries (≥ 1M people) have data on both counts. The result doesn't depend on the weighting: weighted by CO₂ released in each country for both counts, it is ${r(F1.value_1)}% vs ${r(F1.value_3)}%. 2015–${F1b.window_end}: ${r(F1b.value_1)}% vs ${r(F1b.value_2)}%${pivots15.length ? ` (also depends on ${list(pivots15.map((d) => `${the(d.country)}: ${r(d.consumption_pct_if_flipped)}% if it ${d.is_absolute ? "did not count" : "counted"} as decoupling`))})` : ""}.`
    },
    {
      id: "F2", question: "Decoupling", page: "./decoupling",
      headline: `${F2.k} of ${F2.n_countries}`,
      unsure: f2Unsure,
      story: f2Story,
      title: `Trade may change who counts as decoupled, both ways (${f2NotRobust === f2Changes ? `none of the ${f2Changes} changes is robust` : `${f2NotRobust} of ${f2Changes} changes not robust`})`,
      robust: f2NotRobust === 0,
      caveat: `Not robust: ${f2NotRobust === f2Changes ? `each of the ${f2Changes} changes` : `${f2NotRobust} of the ${f2Changes} changes`} (${f2Split}) could change with a second trend method or a 2015 start, or because a trend sits within 0.1 %/yr of a group line.`,
      definition: f2NotRobust ? `${f2Base} ${f2Unsure} Fossil CO₂, excluding land use; data to ${F2.window_end}.` : undefined,
      sentence: `${f2Base} ${f2Unsure} ${f2NotRobust === f2Changes ? `None of the ${f2Changes} changes (${f2Split}) is robust` : `${f2NotRobust} of the ${f2Changes} changes (${f2Split}) are not robust`}: a second trend method, a 2015 start or a trend within 0.1 %/yr of a group line could put them in a different group. Fossil CO₂, excluding land use; data to ${F2.window_end}.`,
      footer: `Most of the change is a move into the flat band, a much weaker result than becoming coupled. The countries are listed in the table on the Findings page, with robustness flags.`
    },
    {
      id: "F3", question: "Fastest cutters", page: "./fastest-cutters",
      headline: `${F3.k} of 10`,
      title: "Percentage leaders aren't tonnage leaders",
      sentence: `Over 2010–${F3.window_end}, the 10 countries whose fossil CO₂ (CO₂ released in each country) fell fastest in % per year and the 10 that cut the most tonnes share only ${F3.k}. Both lists include only countries whose fall is statistically clear (the whole 95% range is below zero). Data to ${prelim(F3.window_end)}.`,
      footer: `${F3.n_countries} of ${meta.universe} countries have a statistically clear fall.`
    },
    {
      id: "F4", question: "Fastest cutters", page: "./fastest-cutters",
      headline: `${F4.k} of ${F4.n_countries}`,
      title: "Hardly anyone is cutting at the 1.5 °C pace, on central estimates",
      sentence: `On central estimates, over 2010–${F4.window_end}, only ${F4.k} of ${F4.n_countries} countries' fossil CO₂ (CO₂ released in each country) fell as fast as the average 1.5 °C pathway requires from 2019 to 2030 (about ${r(F4.value_2)} %/yr, our arithmetic from the IPCC's 48% median cut). That is a global average pathway, not a national fair share. Data to ${prelim(F4.window_end)}.`,
      footer: f.f4_list.map((d) => `${d.country}: ${r(d.trend_pct_yr)} %/yr (95% range ${r(d.trend_ci_low)} to ${r(d.trend_ci_high)}), ${d.decoupling_class_name}`).join("; ")
    },
    {
      id: "F5", question: "Power", page: "./power",
      headline: `${r(F5.value_2)} %/yr`,
      title: "The world's power barely changed, then got cleaner, while emissions rose",
      sentence: `The lifecycle carbon intensity of the world's electricity barely changed in 2010–2015 (${r(F5.value_1)} %/yr, 95% range ${r(w.early_power_intensity.trend_ci_low)} to ${r(w.early_power_intensity.trend_ci_high)}). It then fell ${r(Math.abs(F5.value_2))} %/yr in 2015–${F5.window_end} (${r(w.late_power_intensity.trend_ci_low)} to ${r(w.late_power_intensity.trend_ci_high)}), but power-sector emissions still grew ${r(F5.value_3)} %/yr (${r(w.late_power_emissions.trend_ci_low)} to ${r(w.late_power_emissions.trend_ci_high)}). 'World' is Ember's world total; lifecycle gCO₂e/kWh; data to ${F5.window_end}.`,
      footer: `Source: Ember, Yearly Electricity Data (CC BY 4.0).`
    },
    {
      id: "F6", question: "Power", page: "./power",
      headline: `${F6.k} of ${F6.n_countries}`,
      title: `Cleaner electricity, yet power emissions rising (${F6.k2} of the ${F6.k} statistically clear)`,
      robust: true,
      short: `In ${F6.k} of the ${F6.n_countries} countries generating at least 5 TWh (${F6.k2} of them statistically clear), each kWh of electricity got cleaner from 2010 to the latest year (${f6Years}), yet total power-sector emissions rose. Generation grew faster than the grid got cleaner.`,
      sentence: `In ${F6.k} of the ${F6.n_countries} countries generating at least 5 TWh, ${F6.k2} of them statistically clear, each kWh of electricity got cleaner from 2010 to the latest year (${f6Years}), with carbon intensity falling by more than 0.5% a year, while total power-sector emissions rose by more than 0.5% a year: generation grew faster than the grid got cleaner. These include ${list(named6)}.${f6Clean.length ? ` Grids that are at least 95% clean (${list(f6Clean.map(the))}) are left out: their small rise in lifecycle emissions comes from generating more clean power, which Ember counts at a small rate per kWh for building and running the plants, not from fossil power.` : ""} Lifecycle emissions, Ember data.`,
      footer: `Not ranked: ${f6Small} countries generate less than 5 TWh, plus ${f6NoData} with no data in Ember. Countries are named only if both trends are statistically clear in both the 2010 and the 2015 window and neither trend is within 0.1 %/yr of the ±0.5 %/yr cut-off.`
    },
    {
      id: "F7", question: "Fairness", page: "./fairness",
      headline: `${p0(F7.value_1)} of people, ${p0(F7.value_2)} of CO₂`,
      title: "Countries whose share of CO₂ is larger than their share of people",
      sentence: `Among the ${F7.n_countries} countries studied, those whose share of these countries' CO₂ is larger than their share of these countries' population hold ${p0(F7.value_1)} of the people and emit ${p0(F7.value_2)} of the fossil CO₂ (CO₂ released in each country, ${prelim(F7.window_end)}). Counting CO₂ from what each country uses, including imports (${F7c.window_end}, ${F7c.n_countries} countries with data): ${p0(F7c.value_1)} of the people, ${p0(F7c.value_2)} of the CO₂.`,
      footer: `Countries with a bigger share of the CO₂ of the countries studied than of their people are, by definition, above their share; what matters is how big the gap is. Shares are of the ${F7.n_countries} countries (≥ 1M people) with data.`
    },
    {
      id: "F8", question: "Climate context", page: "./climate-context",
      headline: `${F8.n_countries} warmest years: all since 2015`,
      title: "The warmest years are all recent",
      sentence: `In NASA GISTEMP, the ${F8.n_countries} warmest years since 1880 are all 2015 or later (global mean surface temperature, data to ${F8.window_end}).`,
      footer: `Context, not cause. ${F8.window_end} was ${r(F8.value_1, 2)} °C above the 1880–1900 average (NASA's 1951–1980 anomalies shifted by us by +${r(F8.value_2, 2)} °C) and the ${ordinal(F8.value_3)} warmest year in NASA's record.${COPERNICUS_RANK[F8.window_end] ? ` Copernicus (ERA5), quoted on the Climate context page, ranks it ${ordinal(COPERNICUS_RANK[F8.window_end])}: the datasets differ slightly, and each ranking is right for its own data.` : ""} Source: NASA GISS/GISTEMP.`
    }
  ];
}

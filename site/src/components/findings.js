// Finding sentences: the templates signed off in 05-methods-notes.md §6 (revision 2),
// with every value filled from mart_findings. No generated text: if a claim guard fails,
// the build fails and a person rewrites the template.
const r = (x, d = 1) => (x == null ? "n/a" : Number(x).toFixed(d));
const p0 = (x) => (x == null ? "n/a" : `${Math.round(x)}%`);

export function findingCards(f, meta) {
  const get = (id, start) => f.rows.find((x) => x.finding_id === id && (start == null || x.window_start === start));
  const F1 = get("F1", 2010), F1b = get("F1", 2015), F2 = get("F2", 2010), F3 = get("F3", 2010);
  const F4 = get("F4", 2010), F5 = get("F5"), F6 = get("F6", 2010), F7 = get("F7"), F7c = get("F7c"), F8 = get("F8");
  const w = f.f5;
  const named6 = f.f6_named.map((d) => d.country);
  return [
    {
      id: "F1", question: "Decoupling", page: "./decoupling",
      headline: `${r(F1.value_1)}% → ${r(F1.value_2)}%`,
      title: "Counting trade shrinks absolute decoupling",
      sentence: `Among the ${F1.n_countries} countries with both production- and consumption-based CO₂ data, those that decoupled absolutely over 2010–${F1.window_end} emitted ${r(F1.value_1)}% of the group's production-based CO₂ in ${F1.window_end}. Measured on a consumption basis, the countries that decoupled absolutely emitted ${r(F1.value_2)}% of the group's consumption-based CO₂. Fossil CO₂, excluding land use; data to ${F1.window_end}.`,
      footer: `${F1.n_countries} of ${meta.universe} countries (≥ 1M people) have both production- and consumption-based data. The result doesn't depend on the weighting: weighted by production CO₂ for both bases, it is ${r(F1.value_1)}% vs ${r(F1.value_3)}%. 2015–${F1b.window_end}: ${r(F1b.value_1)}% vs ${r(F1b.value_2)}%.`
    },
    {
      id: "F2", question: "Decoupling", page: "./decoupling",
      headline: `${F2.k} of ${F2.n_countries}`,
      title: "Trade changes who counts as decoupled, both ways",
      sentence: `Of the ${F2.n_countries} countries that decoupled absolutely on a production basis over 2010–${F2.window_end}, ${F2.k} did not on a consumption basis. ${r(F2.value_1, 0)} moved to flat emissions (consumption CO₂ within ±0.5 %/yr), ${r(F2.value_2, 0)} to relative decoupling and ${r(F2.value_3, 0)} to coupled. In the other direction, ${F2.k2} countries decoupled absolutely only on a consumption basis. Fossil CO₂, excluding land use; data to ${F2.window_end}.`,
      footer: `Most of the change is a move into the flat band, a much weaker result than becoming coupled. The countries are listed in the table on the Findings page, with robustness flags.`
    },
    {
      id: "F3", question: "Fastest cutters", page: "./fastest-cutters",
      headline: `${F3.k} of 10`,
      title: "Percentage leaders aren't tonnage leaders",
      sentence: `Over 2010–${F3.window_end}, the 10 countries whose production-based fossil CO₂ fell fastest in % per year and the 10 that cut the most tonnes share only ${F3.k}. Both lists include only countries whose fall is statistically clear (95% interval below zero). Data to ${F3.window_end}.`,
      footer: `${F3.n_countries} of ${meta.universe} countries have a statistically clear fall.`
    },
    {
      id: "F4", question: "Fastest cutters", page: "./fastest-cutters",
      headline: `${F4.k} of ${F4.n_countries}`,
      title: "Hardly anyone is cutting at the 1.5 °C pace",
      sentence: `Over 2010–${F4.window_end}, only ${F4.k} of ${F4.n_countries} countries' production-based fossil CO₂ fell as fast as the average 1.5 °C pathway requires from 2019 to 2030 (about ${r(F4.value_2)} %/yr, our arithmetic from the IPCC's 48% median cut). That is a global average pathway, not a national fair share. Data to ${F4.window_end}.`,
      footer: f.f4_list.map((d) => `${d.country}: ${r(d.trend_pct_yr)} %/yr (95% interval ${r(d.trend_ci_low)} to ${r(d.trend_ci_high)}), ${d.decoupling_class_name}`).join("; ")
    },
    {
      id: "F5", question: "Power", page: "./power",
      headline: `${r(F5.value_2)} %/yr`,
      title: "The world's power barely changed, then got cleaner, while emissions rose",
      sentence: `The lifecycle carbon intensity of the world's electricity barely changed in 2010–2015 (${r(F5.value_1)} %/yr, 95% interval ${r(w.early_power_intensity.trend_ci_low)} to ${r(w.early_power_intensity.trend_ci_high)}). It then fell ${r(Math.abs(F5.value_2))} %/yr in 2015–${F5.window_end} (${r(w.late_power_intensity.trend_ci_low)} to ${r(w.late_power_intensity.trend_ci_high)}), but power-sector emissions still grew ${r(F5.value_3)} %/yr (${r(w.late_power_emissions.trend_ci_low)} to ${r(w.late_power_emissions.trend_ci_high)}). 'World' is Ember's world total; lifecycle gCO₂e/kWh; data to ${F5.window_end}.`,
      footer: `Source: Ember, Yearly Electricity Data (CC BY 4.0).`
    },
    {
      id: "F6", question: "Power", page: "./power",
      headline: `${F6.k} of ${F6.n_countries}`,
      title: "Cleaner grids, rising emissions",
      sentence: `In ${F6.k} of the ${F6.n_countries} countries generating at least 5 TWh, ${F6.k2} of them statistically clear, electricity got cleaner per kWh over 2010–${F6.window_end} (intensity falling by more than 0.5 %/yr) while total power-sector emissions rose by more than 0.5 %/yr. These include ${named6.join(", ")}. Lifecycle, Ember data to ${F6.window_end}, or each country's latest year.`,
      footer: `${r(F6.value_1, 0)} countries generate less than 5 TWh and aren't ranked. Countries are named only if both trends are statistically clear in both the 2010 and the 2015 window and its trend isn't within 0.1 %/yr of the ±0.5 %/yr cut-off.`
    },
    {
      id: "F7", question: "Fairness", page: "./fairness",
      headline: `${p0(F7.value_1)} → ${p0(F7.value_2)}`,
      title: "Above-share emitters",
      sentence: `Countries whose share of world CO₂ is larger than their share of world population hold ${p0(F7.value_1)} of people and emit ${p0(F7.value_2)} of fossil CO₂ (production basis, ${F7.window_end}). On a consumption basis (${F7c.window_end}, ${F7c.n_countries} countries with data): ${p0(F7c.value_1)} of people, ${p0(F7c.value_2)} of CO₂.`,
      footer: `c > p is partly true by definition; what matters is the size of the gap. Shares are of the ${F7.n_countries} countries (≥ 1M people) with data.`
    },
    {
      id: "F8", question: "Climate context", page: "./climate-context",
      headline: `${F8.n_countries} warmest years: all since 2015`,
      title: "The warmest years are all recent",
      sentence: `In NASA GISTEMP, the ${F8.n_countries} warmest years since 1880 are all 2015 or later (global mean surface temperature, data to ${F8.window_end}).`,
      footer: `Context, not cause. ${F8.window_end} was ${r(F8.value_1, 2)} °C above the 1880–1900 average (NASA's 1951–1980 anomalies shifted by us by +${r(F8.value_2, 2)} °C). Source: NASA GISS/GISTEMP.`
    }
  ];
}

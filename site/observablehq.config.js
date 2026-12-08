// Decoupling Watch: static site built from the tested dbt tables.
// Data loaders (src/data/*.json.py) run with the pipeline's Python (SITE_PYTHON),
// read the DuckDB warehouse (SITE_DUCKDB) and only select and reshape; every number
// comes from a dbt model that passed its tests.
export default {
  title: "Decoupling Watch",
  root: "src",
  output: "dist",
  pages: [
    {name: "Overview", path: "/"},
    {name: "Questions", collapsible: false, pages: [
      {name: "Decoupling", path: "/decoupling"},
      {name: "Fastest cutters", path: "/fastest-cutters"},
      {name: "Power", path: "/power"},
      {name: "Fairness", path: "/fairness"}
    ]},
    {name: "Explore", collapsible: false, pages: [
      {name: "Country", path: "/country"},
      {name: "Climate context", path: "/climate-context"}
    ]},
    {name: "Evidence", collapsible: false, pages: [
      {name: "Findings", path: "/findings"},
      {name: "Methods & caveats", path: "/methods"},
      {name: "Data health", path: "/data-health"}
    ]}
  ],
  interpreters: {".py": [process.env.SITE_PYTHON || "python3"]},
  style: "style.css",
  footer: `Decoupling Watch · real public data only, rebuilt when sources update (not live) ·
    Data: <a href="https://ourworldindata.org">Our World in Data</a> (CC BY 4.0), Global Carbon Project via OWID,
    <a href="https://data.worldbank.org">World Bank WDI</a> (CC BY 4.0, World Bank dataset terms),
    <a href="https://ember-energy.org/data/">Ember</a> (CC BY 4.0), NASA GISS/GISTEMP,
    NOAA Climate Prediction Center (RONI, public domain) ·
    <a href="https://github.com/anjolok1997/energy-analytics-pipeline">code</a> (Apache-2.0)`,
  sidebar: true,
  toc: false,
  pager: false,
  search: false,
  linkify: true,
  cleanUrls: true
};

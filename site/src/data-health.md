---
title: Data health
---

```js
const health = FileAttachment("data/health.json").json();
const meta = FileAttachment("data/meta.json").json();
import {staleBanner} from "./components/common.js";
```

# Data health

<p class="q">Can you trust what you see? How fresh each source is, what was checked on this build, and what went wrong in recent pipeline runs.</p>

${staleBanner(meta)}

```js
const res = health.dbt.results;
const tests = res.filter((d) => d.type === "test");
const passed = tests.filter((d) => d.status === "pass").length;
const failed = tests.filter((d) => ["fail", "error"].includes(d.status));
const nodes = res.length;
const warned = tests.filter((d) => d.status === "warn");
const guards = tests.filter((d) => d.name.startsWith("assert_finding_"));
const when = health.dbt.generated_at ? new Date(health.dbt.generated_at).toLocaleString("en-GB", {dateStyle: "medium", timeStyle: "short", timeZone: "UTC"}) + " UTC" : "unknown";
```

<div class="answer">${failed.length === 0
  ? html`<span class="ok">All ${passed} data tests passed</span> on this build (${when}), including ${guards.length} checks that the findings still hold. (${nodes} build steps in total: the ${passed} tests plus the models and seeds they check.)${warned.length ? ` ${warned.length} warning(s).` : ""}`
  : html`<span class="bad">${failed.length} check(s) failed</span> on this build (${when}). The site is published only when every check passes, so these pages show the last data that passed.`}</div>

## Sources

<p class="q">Three different dates per source: when we last checked it, when the source itself last changed, and the latest year it has data for.</p>

```js
Inputs.table(health.sources.map((d) => ({...d, source_updated: d.source_updated ?? "not published by the source"})), {select: false, columns: ["source", "last_checked", "source_updated", "latest_data_year", "n_rows", "sha256"],
  header: {source: "Source", last_checked: "Last checked by us", source_updated: "Source file last updated", latest_data_year: "Latest data year", n_rows: "Rows loaded", sha256: "File fingerprint (sha256)"},
  format: {latest_data_year: (x) => String(x), last_checked: (x) => (x ? x.slice(0, 16).replace("T", " ") + " UTC" : "n/a"), 
    sha256: (x) => (x ? x.slice(0, 12) : ""), n_rows: (x) => x.toLocaleString("en-GB")}, sort: null, rows: 10, layout: "auto"})
```

<p class="foot">A weekly run of a yearly dataset doesn't make the data newer: the "latest data year" is what the charts can show. If a source republishes the same file, the pipeline recognises the fingerprint and skips it.</p>

## Run triage

<p class="q">Every pipeline step records its result. When one fails or is skipped, a fixed rule names the cause and the next step.</p>

```js
const triageRows = health.triage.map((d) => d.source === "demo_bad_data"
  ? {...d, status: "expected failure (deliberate test)",
     what_happened: "Deliberate test: a copy of the data with a 140% share and a negative carbon intensity was fed to the quality gate, which stopped it as intended.",
     next_step: "Nothing: this test runs on every build to prove the gate works."}
  : d);
display(health.triage.length
  ? Inputs.table(triageRows, {select: false, columns: ["started_at", "source", "step", "status", "cause", "what_happened", "next_step", "failed_checks"],
      header: {started_at: "When (UTC)", source: "Source", step: "Step", status: "Result", cause: "Cause", what_happened: "What happened", next_step: "What happens next", failed_checks: "Failed checks"},
      format: {started_at: (x) => x.slice(0, 16).replace("T", " "), failed_checks: (x) => x ?? ""},
      sort: null, rows: 15, layout: "auto"})
  : html`<p>No failed or skipped steps recorded.</p>`);
```

<p class="foot">Rows whose source is <code>demo_bad_data</code> come from the build's deliberate test: it feeds a copy of the data with a 140% renewables share and a negative carbon intensity into the quality gate, to prove the gate stops it. That copy never reaches these pages. Causes: <i>data_quality</i> (a data test failed), <i>skipped_unchanged</i> (same file as last time), <i>source_unavailable</i>, <i>source_changed_format</i>, <i>stale_data</i>, <i>finding_broken</i> (a finding no longer holds), <i>our_setup</i>, <i>unknown</i>.</p>

## Recent runs

```js
Inputs.table(health.runs.map((d) => ({...d, state: d.source === "demo_bad_data" ? "expected failure (deliberate test)" : d.state})), {select: false, columns: ["started_at", "dag_id", "source", "state", "steps_recorded"],
  header: {started_at: "Started (UTC)", dag_id: "Pipeline", source: "Source", state: "Result", steps_recorded: "Steps"},
  format: {started_at: (x) => x.slice(0, 16).replace("T", " ")}, sort: null, rows: 10})
```

## Checks on this build

```js
const byType = d3.rollups(tests, (v) => v.length, (d) => d.status).map(([status, n]) => ({status, n}));
display(Inputs.table(byType, {select: false, header: {status: "Result", n: "Checks"}, sort: null}));
display(Inputs.table(tests, {select: false, columns: ["name", "status", "failures"], header: {name: "Check", status: "Result", failures: "Rows failing"}, rows: 12}));
```

<p class="foot">Checks cover keys and joins, value ranges, shares adding up, minimum country counts, data freshness, one decoupling group per country, known country gaps (Kosovo, Taiwan, Venezuela), the 1880–1900 temperature baseline and the eight findings. Built ${meta.built}.</p>

# How I built this with AI

[← Back to README](../README.md)

This project was built with AI coding agents (OpenBot, running Claude) working as a small
team: a product manager, a data engineer, a climate researcher, an analyst reviewer and a
mock hiring manager. Every change came in as a pull request with CI. These are real
catches from the process, each now covered by a test, a rule or a note:

- **An AI-written sentence mixed two measures.** A generated briefing said China used
  10,564 TWh of electricity "(88% still fossil)", but 88% was the fossil share of *all
  energy*; for electricity it's 58%. Briefings were dropped from the site, and finding
  sentences now quote only figures from the tested tables.
- **A plausible explanation was wrong.** The first note on OWID's method change said
  "hydro countries move up". The researcher's review recomputed it per fuel: falling hydro
  simply costs fewer points, and geothermal and biomass weigh relatively more. The
  data-engineer agent also caught its own wrong footnote by checking that the fuel columns
  add up exactly.
- **A green run that hid a failure.** A mock hiring-manager review, reading the code,
  suspected that a file which failed the quality gate would be skipped as "unchanged" the
  next week. Reproduced: yes, and the raw table still held the bad rows. Fixed with
  candidate → gate → promote and a fail-then-re-run test.
- **A new check found an old bug.** Adding the bad-data check to Postgres showed that
  reloading a raw table failed once dbt had built a view on it. It had been on `main` since
  the start and had never been reloaded in CI.
- **Silent gaps.** Kosovo was dropped because OWID gives it no ISO code. A tiny all-hydro
  grid shows 100.28% clean power from rounding. Kuwait's 1991 oil-well fires broke a
  "CO₂ per person ≤ 100 t" test that looked safe. Each is now handled and documented.
- **Revisions change findings.** Ember's November release moved F6 from 15 to 23
  countries; the claim still holds, and the difference is recorded rather than hidden.
- **Process.** A pull request was merged while its CI was still running; the follow-up
  fix came as its own PR. Auto-merge stays off.

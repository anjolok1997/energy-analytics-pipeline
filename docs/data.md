# Data and licences

[← Back to README](../README.md)

All data is real and public; credits and licences are in [ATTRIBUTION.md](../ATTRIBUTION.md).
The Apache-2.0 licence covers this repository's code, not the data.

CI runs on small samples cut from the published files, unchanged
([tests/fixtures/README.md](../tests/fixtures/README.md)). One test copies sample rows and
breaks two values on purpose to prove the quality gate blocks bad data; that copy exists
only inside the test and the build's deliberate check.

**Known data notes**
- OWID's 2026 energy method change lowers renewables shares; before/after numbers in
  [docs/changes/owid-catalog-migration.md](changes/owid-catalog-migration.md).
- Ember revised recent years in its 17 Nov 2026 release (e.g. Pakistan's 2024 power
  intensity 374 → 334 g/kWh), which raised F6 from 15 to 23 countries versus the
  September data.
- Kosovo has no ISO code in OWID's files; it's mapped to the World Bank's `XKX`. Taiwan
  (not in the World Bank list) and Venezuela (no World Bank PPP GDP) show as n/a, with
  the reason, wherever GDP is needed.

# Changelog

## 1.0.0

- Initial official release of the `external-fact-driven-coding` Model Bundle.
- Declared host-neutral `ExternalSystem`, `Observation`, `TechTopic`, and seam stub `Codebase` entities with Model Policies (`RequirementLine`, `SyncCodeLinks`), Entity Policies (`InspectLatestCode`, `SlimReadOnlyClone`, `RiskProportionalRecords`), `spec Active`, `for-file`/`verify-links` ops, and optional `service observe`.
- Bundled zero-dependency Python 3 `.adm/scripts/code-links.py` supporting multi-entity configuration, multi-path and `git diff --no-renames` (`--diff`) lookup, `**/` globstar matching, and `@label`/`#symbol`/`verified_by` verification.
- Added reference example instances under `examples/adm_instances/`.

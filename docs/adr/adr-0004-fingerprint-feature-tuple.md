# ADR-0004 — Reproducibility Fingerprint: Feature Version Tuple

| Field | Value |
|---|---|
| ADR ID | ADR-0004 |
| Status | **Approved** |
| Date | 2026-07-10 |
| Amends | `docs/04-data-and-reproducibility.md` §9 (Reproducibility Fingerprint), §10 (Database Categories, editorially) |
| Related | `docs/18-feature-engine.md` §10 (Versioning); AC-18-8 |

## Context

`docs/04` §9 originally listed a single field, `feature_engine_version`, as part of the mandatory reproducibility fingerprint persisted for every completed pipeline run. `docs/18` §10 later established that the Feature Engine has **five independently versioned artifacts**, not one: feature definition version (per feature), feature engine (code) version, feature schema (registry schema) version, vector schema version, and engine configuration version. `docs/18` §10 stated that the fingerprint's single field "expands to this tuple" and flagged the required `docs/04` amendment as pending (§16, AC-18-8, End-Matter §3).

A single `feature_engine_version` field cannot, by itself, uniquely identify which feature definitions, which registry schema, which vector schema, and which configuration produced a given decision — replay requires all five.

## Decision

Expand the reproducibility fingerprint field list in `docs/04` §9 to five fields, replacing the single `feature_engine_version` entry:

- `feature_definition_version`
- `feature_engine_version`
- `feature_schema_version`
- `feature_vector_schema_version`
- `feature_configuration_version`

All five are sourced from `registry`, mandatory on every completed run (signal, veto, or No Trade), and immutable once referenced (P-06), consistent with every other fingerprint field.

## Consequences

- `docs/04` §9's fingerprint field table is updated to list all five fields in place of the single prior entry.
- `docs/18` §10, AC-18-8, and End-Matter §3 are updated to record this ADR as the resolution rather than an open item.
- `docs/04` §1's layer-versioning table (L3 "version key": `feature_engine_version`) is **not** changed by this ADR — that field identifies which engine-code version produced an L3 row for lineage/rebuild purposes, a narrower concept than the full per-decision fingerprint tuple this ADR expands. Do not conflate the two.
- Any future fingerprint consumer (replay tooling, T-REPLAY comparisons) must compare all five fields, not just one, when determining whether two runs are on identical feature-computation versions.

# Data Quality Catalogue

Permanent record of every data artifact, schema difference, encoding change and
known failure discovered in Aurum research M76–M92.

**Purpose.** An artifact discovered once and written only into a milestone
report will be rediscovered — or worse, not rediscovered — by the next study.
These files are the durable form. Every entry names how it was detected and
what to do about it, so a future study can check for it mechanically.

| File | Contents |
|---|---|
| `vendor_artifacts.yaml` | Defects in vendor-supplied data |
| `schema_differences.yaml` | Field name/meaning differences between datasets and venues |
| `encoding_changes.yaml` | Dated changes in how a vendor encodes a field |
| `known_failures.yaml` | Methodological failures in Aurum's own pipeline, and operational failures against vendor APIs |
| `validation_rules.yaml` | Mechanical checks derived from the above |

## Conventions

- `status: VERIFIED` — established by measurement, with the evidence path given.
- `status: UNKNOWN` — observed but not explained. The observation is still
  actionable; the cause is not asserted.
- `affected_period` uses ISO dates. `open` means the end is not established.
- Every entry carries `detection` (how to find it again) and `mitigation`
  (what to do). An entry without both is incomplete.

## How to use this

Before any study that consumes a field, grep this catalogue for that field and
that instrument. `validation_rules.yaml` is the machine-readable subset: those
checks should run at ingestion, not in research scripts.

# P-AREE — Aurum Research & Edge Evolution Engine

A workstream independent of PEI-Q1. It turns Aurum's strategy history into
a research queue:
- inventory;
- diagnosis;
- per-strategy conditional research;
- versioned evolution;
- published-paper intake.

All of it runs under Aurum's existing preregistration and holdout
governance.

| file | deliverable | status |
|---|---|---|
| [`00-environment-and-isolation-audit.md`](00-environment-and-isolation-audit.md) | D1 environment and PEI-Q1 boundary | COMPLETE |
| [`01-historical-inventory.md`](01-historical-inventory.md), [`inventory.json`](inventory.json) | D2 inventory, 27 rows, evidence verified at pinned commits | COMPLETE |
| [`02-rehabilitation-shortlist.md`](02-rehabilitation-shortlist.md) | D3 five-strategy shortlist | COMPLETE (proposals) |
| [`03-published-research-pipeline.md`](03-published-research-pipeline.md) | D4 pipeline design and three pilot papers | DESIGN; nothing ingested |
| [`04-pilot-s01-preregistration.md`](04-pilot-s01-preregistration.md) | D5 frozen plan (sha pinned in `pilot.py`) | FROZEN, commit `9742537`, before any return |
| [`05-pilot-s01-results.md`](05-pilot-s01-results.md), `pilot_s01_results.json`, `pilot_s01_opportunity_ledger.csv.gz` | D5 discovery results | see file |
| [`06-research-roadmap.md`](06-research-roadmap.md) | D6 roadmap and research queue | PROPOSED |
| [`07-methodology-ledger.md`](07-methodology-ledger.md) | Phase 8 learning ledger | LIVE; RE-15 / N-001 records PEI-Q1's P910-X notice |
| [`08-pilot-review-and-allocation.md`](08-pilot-review-and-allocation.md), `design_study_open_drift.json` | S01 scientific review, OPEN_DRIFT design calibration (EXPLORE only), next allocation | COMPLETE: recommends B (MONTH_END_REBAL) |
| [`09-s02-data-provenance.md`](09-s02-data-provenance.md), `s02_provenance.json` | S02 data provenance: coverage, timestamps, raw-price proof, IEF unavailable | COMPLETE |
| [`10-s02-preregistration.md`](10-s02-preregistration.md), `s02_causality_audit.json`, `s02_power.json` | S02 MONTH_END_REBAL frozen design, look-ahead audit (0/716), power and falsifier simulation | FROZEN, **NOT RUN**: deprioritised by the 2026-10-23 intraday scope correction; approval request withdrawn |
| [`11-intraday-scope-and-shortlist.md`](11-intraday-scope-and-shortlist.md) | Intraday scope correction; revised top five (C1 FX fix, C2 month-end last hour, C3 gold failed breakout, C4 intraday momentum, C5 OPEN_DRIFT) | CURRENT PRIORITIES |
| [`12-exposure-ledger.md`](12-exposure-ledger.md), `exposure_ledger.json` | Cross-family historical exposure ledger (15 rows, evidence-verified) | COMPLETE |
| [`13-family-holdout-architecture.md`](13-family-holdout-architecture.md) | Family-specific holdout registry proposal (no protection changed) | PROPOSAL, awaiting owner |
| [`14-s03-preregistration.md`](14-s03-preregistration.md), `s03_provenance.json`, `s03_causality_audit.json`, `s03_power.json` | S03 month-end last-hour US-index pressure (ES/NQ) | FROZEN, **NOT RUN**: awaiting owner review |
| [`15-c3-preregistration.md`](15-c3-preregistration.md), `c3_provenance.json` | C3 gold failed breakout (DOC-24 canonical) | DRAFT: owner decisions G1-G3 needed before freezing |
| [`16-s03-c3-requirements-and-next-steps.md`](16-s03-c3-requirements-and-next-steps.md) | Data-quality and cost requirements; exact next steps | CURRENT |
| `power_audit_s01.json` | cost-monotonicity audit of S01's adequacy numbers (`power_audit.py`) | COMPLETE: no violation |

**Code:** `apps/core/scripts/research/aree/`.
- `lse.py`: partition-guarded fetch.
- `core.py`: sessions, rule, execution, features.
- `stats.py`, `pilot.py`, `inventory.py`.
- `power_audit.py`: RE-15 guard.
- `design_study.py`: EXPLORE-only power calibration.
- `aree_data.py` (guarded fetch with family floors), `exposure.py`, `s03_core.py`, `s03_provenance.py`, `s03_power.py`, `s03_month_end.py` (`run` gated on `AREE_S03_APPROVED`), `c3_guard.py` (FX-fix mask, C3 partitions), `c3_provenance.py`.
- `s02_data.py`, `s02_core.py`, `s02_provenance.py`, `s02_power.py`, `s02_month_end.py`: S02 (`run` gated on `AREE_S02_APPROVED`).

**Tests:** `apps/core/tests/test_aree_pilot.py`. These are structural
only: they need no network and no data.

**Reproduce:**

```bash
cd apps/core/scripts/research/aree
python3 inventory.py verify     # needs the eager-tesla and determined-volta commits fetched
python3 pilot.py run            # needs LSE access; refuses if the preregistration changed
```

**Nothing here is a validated edge.** No trading, no orders, no challenge
purchase.

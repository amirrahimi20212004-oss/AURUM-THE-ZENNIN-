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
| [`12-exposure-ledger.md`](12-exposure-ledger.md), `exposure_ledger.json` | Cross-family historical exposure ledger (17 rows, evidence-verified; R02 corrected for GLD exposure, RE-21) | COMPLETE |
| [`13-family-holdout-architecture.md`](13-family-holdout-architecture.md) | Family-specific holdout registry proposal | superseded by ADR-0067 |
| [`../../adr/adr-0067-family-partition-registry.md`](../../adr/adr-0067-family-partition-registry.md), `partition_registry.json` | Family partition registry; `guard2` as an ADDITIONAL, tightening-only layer (no unlocks) | PROPOSED ADR, implemented; awaiting owner sign-off |
| [`14-s03-preregistration.md`](14-s03-preregistration.md), `s03_provenance.json`, `s03_causality_audit.json`, `s03_power.json` | S03 month-end last-hour US-index pressure (ES/NQ) | FROZEN, **NOT RUN**: awaiting owner review |
| [`15-c3-preregistration.md`](15-c3-preregistration.md), `c3_provenance.json`, `c3_signals.json` | C3 gold failed breakout (DOC-24 canonical): adapter gates 1-7, signals-only setup counts, power | FROZEN FOR REVIEW, **NOT RUN**: owner Q1 (regime timeframe) and Q2 (underpowered: MDE ~0.33 R) |
| [`16-s03-c3-requirements-and-next-steps.md`](16-s03-c3-requirements-and-next-steps.md) | Data-quality and cost requirements; exact next steps | CURRENT |
| [`17-s03-final-audit.md`](17-s03-final-audit.md), `s03_final_audit.json` | S03 final pre-run audit (data properties only) | COMPLETE: READY FOR OWNER REVIEW |
| [`18-c3-integrity-and-information-gate.md`](18-c3-integrity-and-information-gate.md), `c3_funnel.json`, `c3_candidate_manifest.json`, `information_value.json` | C3 integrity, decision funnel, power and information value; regime discrepancy; S03 recommendation; GO/NO-GO | CURRENT: C3 v1 NO-GO; S03 GO as a large-effect screen on approval |
| [`19-s03-run-blocker.md`](19-s03-run-blocker.md), `s03_input_manifest.json`, `s03_runner_v1_1_PROPOSED.patch` | S03 run approval checks: one condition fails (unused GLD daily load refused by guard2); remedy R1 proposed | **NOT RUN**: owner decision on R1/R2 |
| [`20-doc24-reconciliation-and-allocation.md`](20-doc24-reconciliation-and-allocation.md) | DOC-24 spec history and reconciliation proposal R1; C3 archival; updated intraday allocation | CURRENT |
| [`21-s03-v1-1-amendment.md`](21-s03-v1-1-amendment.md), `s03_v1_1_input_manifest.json` | S03 v1 → v1.1 (daily inputs SPY/TLT only); pinned hashes; pre-run evidence | FROZEN before the run (`ee06b7f`) |
| [`22-s03-v1-1-results.md`](22-s03-v1-1-results.md), `s03_v1_1_results.json` | S03 v1.1: the single approved exploratory run | COMPLETE: claim A NOT SUPPORTED; closed |
| [`23-c3-archival-record.md`](23-c3-archival-record.md) | C3 archived: UNRESOLVED, not disproven; no outcome consumed | ARCHIVED |
| [`24-feasibility-screen-and-priorities.md`](24-feasibility-screen-and-priorities.md), `feasibility_screen.json` | Early feasibility screen (spec, code, tests) and re-ranking | CURRENT |
| [`25-ftmo-cost-measurement-requirements.md`](25-ftmo-cost-measurement-requirements.md) | Read-only FTMO quote and specification measurement; `ftmo_quotes.py` | AWAITING OWNER COLLECTION |
| [`26-s03-numerical-audit-and-erratum.md`](26-s03-numerical-audit-and-erratum.md) | S03 numerical audit; erratum: the signed CI is [-0.386, +0.100] | COMPLETE |
| [`27-ftmo-pilot-instructions.md`](27-ftmo-pilot-instructions.md) | FTMO read-only pilot (5-10 sessions): data quality and preliminary spreads | AWAITING OWNER COLLECTION |
| [`28-coverage-map-hypotheses-and-recommendation.md`](28-coverage-map-hypotheses-and-recommendation.md), `coverage_audit.json`, `vendor_catalog_2026-10-23.json`, `hypotheses_screen.json` | Coverage map; four new hypotheses screened; recommendation N1 (Gotobi) | CURRENT, awaiting approval |
| [`29-n1-gotobi-design-gate.md`](29-n1-gotobi-design-gate.md) | N1 design gate: mechanism evidence, corrected power, economics, forward protocol, cost | COMPLETE: **NO-GO** for the historical runner now |
| [`30-pei-q1-exposure-declaration-request.md`](30-pei-q1-exposure-declaration-request.md) | Exposure-declaration request for PEI-Q1 (no outcomes asked) | FOR THE OWNER TO SEND |
| [`31-n1-gotobi-preregistration-DRAFT.md`](31-n1-gotobi-preregistration-DRAFT.md) | The canonical N1 hypothesis, partitions, inference, falsifiers, rejection rules | DRAFT (not frozen; blocked on P1-P3) |
| [`32-research-allocation-gate.md`](32-research-allocation-gate.md), `power_design_audit.json` | N1 estimands and power audit; literature and holiday verification; four-way independence; N2 audit; new mechanisms; ranked allocation | COMPLETE: N1 PARKED (registration only); allocation ranked |
| [`33-forward-observation-protocol-PROPOSAL.md`](33-forward-observation-protocol-PROPOSAL.md) | Forward observation: passive append-only COLLECT separated from per-look INSPECT; required guard changes listed, not made | PROPOSAL: owner decision and ADR needed |
| `power_audit_s01.json` | cost-monotonicity audit of S01's adequacy numbers (`power_audit.py`) | COMPLETE: no violation |

**Code:** `apps/core/scripts/research/aree/`.
- `lse.py`: partition-guarded fetch.
- `core.py`: sessions, rule, execution, features.
- `stats.py`, `pilot.py`, `inventory.py`.
- `power_audit.py`: RE-15 guard.
- `design_study.py`: EXPLORE-only power calibration.
- `aree_data.py` (guarded fetch with family floors), `exposure.py`, `s03_core.py`, `s03_provenance.py`, `s03_power.py`, `s03_month_end.py` (`run` gated on `AREE_S03_APPROVED`), `c3_guard.py` (FX-fix mask, C3 partitions), `c3_provenance.py`, `s03_final_audit.py`.
- C3: `c3_adapter.py` (in-memory adapter around the unchanged canonical strategy and regime engine; PROVISIONAL), `c3_exec.py` (G1-G3 execution model), `c3_signals.py` (signals-only audit), `c3_run.py` (`run` gated on `AREE_C3_APPROVED`).
- `guard2.py`: ADR-0067 partition registry guard (additional layer).
- `s02_data.py`, `s02_core.py`, `s02_provenance.py`, `s02_power.py`, `s02_month_end.py`: S02 (`run` gated on `AREE_S02_APPROVED`).

**Tests:** `apps/core/tests/test_aree_*.py` (pilot, S02, S03, C3 guard, C3 adapter gates, C3 run, guard2). These are structural
only: they need no network and no data.

**Reproduce:**

```bash
cd apps/core/scripts/research/aree
python3 inventory.py verify     # needs the eager-tesla and determined-volta commits fetched
python3 pilot.py run            # needs LSE access; refuses if the preregistration changed
```

**Nothing here is a validated edge.** No trading, no orders, no challenge
purchase.

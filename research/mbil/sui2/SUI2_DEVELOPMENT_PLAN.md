# SUI-2 Development Plan (DESIGN ONLY)

## 1. Stages

| Stage | Content | Depends on | Data / cost | Stop point |
|---|---|---|---|---|
| **S2-0** | Owner review of this package; decisions on prereg draft open items O-1…O-5 | — | £0 | Owner decisions |
| **S2-1** | Freeze SUI-2 preregistration v1.0 (final architecture + prereg + synthetic design), with a freeze record and hashes. Seeds fixed | S2-0 | £0 | Freeze commit |
| **S2-2** | **Derive every DERIVE expectation** (generator-level, independent seed, engine-independent code); freeze | S2-1 | £0, synthetic | Derivation record |
| S2-3 | Implement `research/mbil/sui2/` (new transition families, outcomes, LATE flag, imputed-bar validity, chain rule, onset estimator v2, M8 v2), importing the SUI-1 guards, sessions, availability, bars30 and state functions **unchanged**; unit tests on hand-built inputs; code freeze | S2-2 | £0 | Code freeze |
| S2-4 | Single synthetic gate run (SYN-S2-1…13 + regression) | S2-3 | £0 | Report; DESIGN_INVALID handling per A3 |
| S2-5 | Optional **EXPLORATORY** run on held CME NQ 2010–2021 | S2-4 pass + separate approval | £0 | Report labelled EXPLORATORY |
| S2-6 | Confirmatory run on independent data | Data decision (data requirements §3) + approval | Purchase or feed | Report |

## 2. Smallest useful next milestone

**S2-1 + S2-2: freeze the SUI-2 specification and derive all synthetic expectations.** No engine code; £0; synthetic only.

**Why this is the smallest useful step:**
* It turns this draft into a binding, reviewable specification.
* It fixes every expected value **before** any SUI-2 code or run exists, removing the calibration exposure that
  SUI-1's SYN-4 had.
* It surfaces any logically infeasible gate at the derivation stage, the cheapest point to correct it.
* It is the precondition for S2-3 / S2-4.

## 3. Governance checkpoints

| Checkpoint | Rule |
|---|---|
| Before S2-1 | Open items O-1…O-5 decided |
| Before S2-3 | Expectations frozen (S2-2) |
| Before S2-5 | All synthetic gates pass; separate approval; EXPLORATORY label |
| Throughout | SUI-1 v1.2 and D2 untouched; no MTI-01, GMI-3, prediction ledger, forecasting or trading |

## 4. GO / HOLD / NO-GO

| Item | Recommendation |
|---|---|
| Publish this design package (done) | **GO** |
| S2-1 + S2-2 (freeze specification, derive expectations) | **GO, recommended next**; needs owner approval of the package and O-1…O-5 |
| S2-3 / S2-4 (implementation, synthetic gates) | **HOLD** (after S2-2) |
| S2-5 exploratory NQ run | **HOLD** (after S2-4; separate approval) |
| S2-6 / confirmatory data purchase | **HOLD** (owner decision; quote needed) |
| Any change to SUI-1 v1.2 or the D2 verdict | **NO-GO** |
| MTI-01, GMI-3, prediction ledger, forecasting, trading | **NO-GO** |

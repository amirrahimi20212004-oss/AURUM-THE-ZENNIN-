# SUI-1 Final Implementation Authorisation Checklist (for owner review; 2026-11-19)

Nothing below is implemented or executed. Each line is either verified now or needs an owner decision.

## A. Documents to approve

| # | Item | Status |
|---|---|---|
| A1 | `ADR-MBIL-001-CANONICAL-STATE.md`: canonical dimensions, projections of the three existing regime notions, 30-min record, liquidity = `unavailable`, point-in-time guarantees G1–G9 | **Owner approval needed** |
| A2 | `SUI1_PREREGISTRATION.md`: frozen definitions (§2), metrics (§3), synthetic gates (§4), real-data acceptance and verdicts (§5), leakage audit (§6), implementation plan (§7), cost (§8) | **Owner approval needed** |
| A3 | The synthetic calibration rule: thresholds revisable only on synthetic evidence, before real data, by a recorded and approved version | **Owner decision** |
| A4 | Real-data thresholds F2–F4 (≥ 100 confirmed per type per segment; ≤ 3 confirmed changes per session per dimension; median retrospective delay ≤ 2 bars). These are a-priori judgements, not data-derived | **Owner confirmation** |

## B. Verified now (read-only)

| # | Check | Result |
|---|---|---|
| B1 | Frozen loader unchanged: `build_catalogue.py` SHA-256 = TPI Stage I freeze record | `308cbddf…91ed0`: match |
| B2 | `tpi_catalogue.py` unchanged | `b3a6c507…2e332f`: match |
| B3 | `mr1/pit_store.py` (to be reused unchanged) | `8ab31e57…28ff`, recorded |
| B4 | Data files and hashes | NQ.FUT `1aa81ebb…`, NQ.c.0 `ee2435ea…` (TPI freeze record) |
| B5 | Expected session counts | A 1,571 / B 1,143 included (TPI Stage I audit) |
| B6 | Full-sample thresholds in existing code identified | R1 S0 terciles; TPI I.5 stratification cuts; TPI II standardisation, terciles and propensity models. **None will be imported** (prereg §6.1) |
| B7 | MBIL-1 revisions preserved | v1.0 file and record, v1.1 record, coherence-review record: all unchanged |

## C. Protections (confirmed for the proposed run)

| # | Protection |
|---|---|
| C1 | **£0**; held CME files only; no network, BigQuery, purchases or paid services |
| C2 | No 2022+ data; the 18 protected / contaminated files are refused by name; the loader asserts < 2022-01-01 |
| C3 | No returns, outcomes, forecasts or P&L computed; no outcome store exists |
| C4 | No existing frozen research is modified; the run aborts if any pinned hash differs |
| C5 | Write-once outputs; registry rows appended only |

## D. Recommended authorisation sequence (two steps)

| Step | What would be authorised | Stop point |
|---|---|---|
| **D1** | Implement `research/mbil/sui1/` per prereg §7 and run **synthetic gates SYN-1…SYN-10 only** | Report the gates. If any fails: DESIGN_INVALID → a proposed synthetic-only revision for approval |
| **D2** | After D1 passes: run once on the 2010–2021 CME data (§1). Report F1–F6, the verdict and the diagnostics | STOP; no follow-on study without separate authorisation |

## E. Recommendation

| Item | Verdict |
|---|---|
| Implementation | **GO, as D1 then D2**, once A1–A4 are approved |
| Anything outcome-based, protected, purchased, or beyond SUI-1's scope | **NO-GO** |

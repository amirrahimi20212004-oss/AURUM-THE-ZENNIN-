# S03 and C3 — Data-Quality and Execution-Cost Requirements, and Next Steps

**Date:** 2026-10-23.
- No historical outcome test has been run for either experiment.
- No reserved holdout was read.
- No PEI-Q1 workspace was accessed.
- No frozen evidence was changed.

## 1. Data-quality requirements (gates before any run)

| requirement | S03 (ES/NQ last hour) | C3 (gold failed breakout) |
|---|---|---|
| Coverage vs the rule calendar | per-session RTH minute counts; last-hour completeness (`s03_provenance.json`) | 5m bars by UTC hour-of-week; daily and weekend breaks (`c3_provenance.json`) |
| Clock | 1m change cross-correlation, futures vs ETF; peak must be at lag 0 in both DST regimes | 5m change cross-correlation, XAU/USD vs GC.F; peak must be at lag 0 |
| Integrity | 0 duplicates, 0 OHLC violations, no fill | same |
| Contract and roll | no intraday contract switch: the intraday basis-jump check vs the ETF | GC.F used only as a clock and price cross-check; XAU/USD is the traded series |
| Price type | futures trade prints | **XAU/USD candle price type (bid/mid/last) unknown.** Costs assume mid ± half spread; recorded as an open item |
| Volume semantics | Median RTH volume 1.7k–2.9k contracts a minute (plausible). The earlier 11-contract bar was isolated. Volume is **not used** by S03 | volume not used |
| Missing data | an event drops if its entry or exit bar is missing or window coverage < 90% (logged, outcome-independent) | the canonical code's own INSUFFICIENT_DATA handling; mask gaps handled the same way |
| Exposure | SEEN (X06, X07): exploratory ceiling | 2016–2022 SEEN (X06); 2009–2015 proposed reserve, refused by code |
| Protected windows | none (US-index windows are not PEI-Q1's) | FX-fix mask 15:30–16:30 London on signals **and** positions (`c3_guard.py`, tested in both DST regimes) |

## 2. Execution-cost requirements

| item | S03 | C3 |
|---|---|---|
| Measured spread | ES 0.409 bp, NQ 0.266 bp (close window; P904) | XAU/USD 0.27 bp (NY 10:00–11:00), 0.55 bp (NY open); GC.F 0.49 bp (P831) |
| Unmeasured | FTMO US500.cash (assumed 1 bp); futures commission (assumed 0.45 bp) | **all non-NY-morning hours.** Scenarios ×1 / ×3 / ×6 |
| Commission | assumed | FTMO XAUUSD 0.28 bp round trip (published, P910) |
| Slippage | entry and exit at bar prices; ×2 and ×5 cost stress | stop-fill extra 0 / 0.5 / 2 bp; gap-through at the bar open |
| Financing | none (intraday) | none for H-C3-2; published swaps for any canonical trade held past 17:00 ET |
| Reported | gross, net per scenario, break-even bp | the same, in R and in bp |
| **Needed to move beyond research** | the owner's FTMO cost measurement (P912 §C protocol extends naturally to 15:00–16:00) | session-specific XAU spread measurement (Asia and London) |

## 3. Exact safe next step

| experiment | state | next step | who |
|---|---|---|---|
| **S03** | frozen design and code, causality audit 0/3,577, power simulated, provenance done | **The owner reviews `14-s03-preregistration.md`.** If approved: `AREE_S03_APPROVED=<sha> python3 s03_month_end.py run`, once | owner, then AREE |
| **C3** | draft preregistration; spec recovered; canonical code located; mask and partitions implemented and tested; provenance running | **The owner decides G1 (time exit), G2 (mask: as proposed?), G3 (fill rule) and the R2 harness route.** AREE then builds the adapter and its acceptance tests, freezes, and submits for review | owner, then AREE |
| **Holdout architecture** | proposal (`13`) | owner approval → ADR-0067 → `guard2` beside `lse.guard`, with the monotonicity property tests. **No protection changes before that** | owner |
| **C1 FX fix** | coordination-blocked | waits for PEI-Q1's published exposure. AREE does nothing on FX fix data | PEI-Q1 / owner |

## 4. Update after owner Decisions A–E (2026-10-23)

| experiment | state now | next step | who |
|---|---|---|---|
| **S03** | final audit complete (`17`). No blocking defect; four findings recorded (79 usable ES events, early-close drops, the QQQ extended-hours vendor quirk, design contamination via P904 H1) | owner reviews `14` + `17`; if approved, the command in `17` §8, once | owner, then AREE |
| **C3** | G1–G3 implemented; adapter gates 1–7 pass (gate 2 parity unavailable → PROVISIONAL); signals-only counts done; preregistration **frozen for review** (`15`) | owner rules **Q1** (regime 5m live vs 15m DOC-24) and **Q2** (underpowered by design, MDE ≈ 0.33 R: approve as descriptive or close) | owner |
| **Holdouts** | ADR-0067 proposed; `guard2` implemented as an **additional** layer; monotonicity tested over > 10,000 previously refused cases; no unlock path | owner sign-off of ADR-0067 | owner |
| **C1** | still coordination-blocked (registry C10 PROTECTED) | PEI-Q1 exposure publication | PEI-Q1 / owner |

# F1/F2 Amendment 1 — measurement-only sensitivity analyses (2026-11-09)

**Before unlocking primary outcomes; the original specification is preserved unchanged.**

`F1F2_FROZEN_READY_SPEC.md` (frozen at `74d4f35`) is **not edited**. This amendment adds only *reported*
sensitivity analyses and data-handling clarifications. It does **not** change:
* any hypothesis (F1-P, F2a, F2b-P);
* any feature definition, the 60-s horizon, model, test or α;
* any economic criterion (E1–E4), or the sample-size rule;
* any decision rule.

The primary analysis, and every decision, remains exactly as frozen.

**Basis.** Every amendment is motivated only by Stage A *measurement* findings and Databento documentation:
* timestamps, staleness, gaps;
* the evaluability filter;
* the cross-fitting design.

No primary future-return outcome or P&L was inspected. The full primary analysis stays locked (no
`FINAL_UNLOCK.json`).

| ID | Finding | Amendment (reported only, never decisive) |
|---|---|---|
| **A1** | Databento's issue tracker documents GLBX.MDP3 `ts_recv` running **1 s ahead** from 2018-05-06 to 2018-08-03 (a leap-second problem in the capture; regeneration pending). Another entry says from 2018-04-01; Stage A's 2018-04-09 is normal (0.16 ms), which supports 05-06. Stage A's 2018-05-16 shows +1.000 s. **6 of the 80 sessions** fall in the window: A 2018-05-16; B1 2018-07-30 and 2018-07-05; B2 2018-06-12 and 2018-05-31; B3 2018-07-24 | **S-A1:** repeat F1-P, F2a, F2b-P and F1-E/F2-E excluding (i) sessions in 2018-05-06…2018-08-03 and (ii) any session whose median `ts_recv − ts_event` lies outside [−1 ms, +100 ms]. Retaining these sessions in the primary analysis is justified because every predictor, target and fill uses the one `ts_recv` clock. A uniform offset preserves the information-set-to-fill interval exactly (test `test_uniform_receive_clock_offset_is_equivariant`); it shifts only the wall-clock grid and session edges by 1 s |
| **A2** | 2017 sessions show 15–21% of records with `ts_recv` < `ts_event`, i.e. the exchange (tag 60) and capture clocks are not mutually consistent. Databento states that publisher timestamps are not adjusted or synchronised to its capture clock. Before 2017-05-21, all records carry F_BAD_TS_RECV and `ts_recv` is derived from SendingTime | **Clarification:** `ts_event` is used **only** for diagnostics. No feature, target, fill or threshold reads `ts_event` (verified: it is referenced only in `stage_a.py` diagnostics). No sampled session falls before 2017-05-21; the fetcher refuses such dates |
| **A3** | The frozen F1-E forecast is cross-fitted **across sessions in 5 folds**. A session's forecast never uses its own data, but it can use coefficients fitted on *later* calendar sessions, which a live trader would not have | **S-A3 (forward-only economic value):** the executable rule is re-run with forecasts fitted only on sessions strictly **earlier** in calendar time (expanding window, minimum 16 training sessions; earlier sessions are not traded). Net per trade/day, base and stress, are reported beside the frozen F1-E/F2-E |
| **A4** | The frozen validity filter excludes decision times whose **future** exit window contains a data gap or invalid book. This is an evaluability filter (a live trader could not know it), affecting ≤ 3.4% of one session's grid points | **S-A4:** in the executable sensitivity, those decisions are kept. A position whose scheduled exit falls inside an invalid interval exits at the first valid quote after it, with stress costs |
| **A5** | Stage B integrity | A Stage B session failing decode, single-instrument, sort or official-record-count checks is **excluded and reported**. Any substitute session would need a separate purchase approval, so none is made automatically. Analysis then proceeds with G − 1 clusters |

**Implementation:** S-A1, S-A3 and S-A4 will be added to the locked `f1f2_final.py` workflow, with tests, **before**
the owner is asked for `FINAL_UNLOCK.json`. Their results are reported in a separate "sensitivity" section and
cannot change a PASS/FAIL or close/inconclusive statement.

# Appendix A: Experiment registry (verbatim, 117 rows)

Source: `research/two_model/EXPERIMENT_REGISTRY.csv` (append-only). Copied without editing; `|` replaced by `/`. Columns `mechanism`, `controls` and `gates` are in the CSV.

## A1. A1  (FA, model A)

| Field | Value |
|---|---|
| hypothesis | Sweep-and-reclaim of PD/ON high-low aligned with 15m swing bias; 25pt stop, BE@+1R, 1.6R target |
| data_required | LSE futures/NASDAQ100 1m 2017-04..2026-11 |
| data_status | AVAILABLE |
| splits | DEV/VAL/HOLDOUT |
| primary_metric | mean net R; P(+1R before -1R) |
| controls | C-rand,C-time |
| gates | G1-G4 |
| status | COMPLETED |
| preregistered_utc | 2026-11-08T05:00Z |
| result_summary | DEV n=344 mean=-0.060R [-0.174,0.060] P(+1R)=0.490 (C-rand -0.022); VAL n=165 mean=-0.071R; Holm p=1.0 |
| verdict | REJECTED at G1 (no positive DEV expectancy; not better than controls); holdout unopened |

## A2. A2  (FA, model A)

| Field | Value |
|---|---|
| hypothesis | Sweep-and-reclaim of 60-min consolidation high-low aligned with bias |
| data_required | LSE futures/NASDAQ100 1m 2017-04..2026-11 |
| data_status | AVAILABLE |
| splits | DEV/VAL/HOLDOUT |
| primary_metric | mean net R |
| controls | C-rand,C-time |
| gates | G1-G4 |
| status | COMPLETED |
| preregistered_utc | 2026-11-08T05:00Z |
| result_summary | DEV n=491 mean=-0.096R [-0.184,-0.006] P(+1R)=0.461 (C-rand -0.037); VAL n=241 mean=-0.010R; Holm p=1.0 |
| verdict | REJECTED at G1 (no positive DEV expectancy; not better than controls); holdout unopened |

## A3. A3  (FA, model A)

| Field | Value |
|---|---|
| hypothesis | Breakout of 60-min consolidation in bias direction |
| data_required | LSE futures/NASDAQ100 1m 2017-04..2026-11 |
| data_status | AVAILABLE |
| splits | DEV/VAL/HOLDOUT |
| primary_metric | mean net R |
| controls | C-rand,C-time |
| gates | G1-G4 |
| status | COMPLETED |
| preregistered_utc | 2026-11-08T05:00Z |
| result_summary | DEV n=400 mean=-0.003R [-0.105,0.100] P(+1R)=0.502 (C-rand -0.038); VAL n=204 mean=-0.094R; Holm p=1.0 |
| verdict | REJECTED at G1 (no positive DEV expectancy; not better than controls); holdout unopened |

## A4. A4  (FA, model A)

| Field | Value |
|---|---|
| hypothesis | A1 without bias filter |
| data_required | LSE futures/NASDAQ100 1m 2017-04..2026-11 |
| data_status | AVAILABLE |
| splits | DEV/VAL/HOLDOUT |
| primary_metric | mean net R; A1-A4 difference |
| controls | C-rand,C-time |
| gates | G1-G4 |
| status | COMPLETED |
| preregistered_utc | 2026-11-08T05:00Z |
| result_summary | DEV n=1126 mean=-0.011R [-0.071,0.052] P(+1R)=0.513 (C-rand -0.024); VAL n=562 mean=-0.061R; Holm p=1.0 |
| verdict | REJECTED at G1 (no positive DEV expectancy; not better than controls); holdout unopened |

## A5. A5  (FA, model A)

| Field | Value |
|---|---|
| hypothesis | A1 plus QQQ options-level confluence |
| data_required | QQQ point-in-time open interest by strike |
| data_status | BLOCKED: no historical OI; OPRA trades/greeks only since 2025-10 |
| splits | - |
| primary_metric | - |
| controls | - |
| gates | - |
| status | BLOCKED |
| preregistered_utc | 2026-11-08T05:00Z |
| result_summary | — |
| verdict | BLOCKED (data) |

## A6. B-A  (FB, model B)

| Field | Value |
|---|---|
| hypothesis | 5m 60-min-extreme rejection bar; 12.5pt stop; 50% at +1R; runner to VWAP else 2R |
| data_required | LSE futures/NASDAQ100 1m 2017-04..2026-11 |
| data_status | AVAILABLE |
| splits | DEV/VAL/HOLDOUT |
| primary_metric | mean net R |
| controls | C-rand,C-time |
| gates | G1-G4 |
| status | COMPLETED |
| preregistered_utc | 2026-11-08T05:00Z |
| result_summary | DEV n=2723 mean=-0.132R [-0.172,-0.092] P(+1R)=0.459 (C-rand -0.062); VAL n=1265 mean=-0.077R; Holm p=1.0 |
| verdict | REJECTED at G1 (no positive DEV expectancy; not better than controls); holdout unopened |

## A7. B-B  (FB, model B)

| Field | Value |
|---|---|
| hypothesis | B-A within 5pt of prior-day volume POC/VAH/VAL |
| data_required | LSE futures/NASDAQ100 1m 2017-04..2026-11 (1m-approx profile) |
| data_status | AVAILABLE (approximation) |
| splits | DEV/VAL/HOLDOUT |
| primary_metric | mean net R; filter vs base |
| controls | C-rand,C-time,B-A |
| gates | G1-G4 |
| status | COMPLETED |
| preregistered_utc | 2026-11-08T05:00Z |
| result_summary | DEV n=713 mean=-0.102R [-0.175,-0.026] P(+1R)=0.472 (C-rand -0.064); VAL n=171 mean=-0.133R; Holm p=1.0 |
| verdict | REJECTED at G1 (no positive DEV expectancy; not better than controls); holdout unopened |

## A8. B-Bt  (FB, model B)

| Field | Value |
|---|---|
| hypothesis | B-A within 5pt of prior-day TPO POC/VAH/VAL |
| data_required | LSE futures/NASDAQ100 1m 2017-04..2026-11 |
| data_status | AVAILABLE |
| splits | DEV/VAL/HOLDOUT |
| primary_metric | mean net R; filter vs base |
| controls | C-rand,C-time,B-A |
| gates | G1-G4 |
| status | COMPLETED |
| preregistered_utc | 2026-11-08T05:00Z |
| result_summary | DEV n=760 mean=-0.107R [-0.179,-0.040] P(+1R)=0.471 (C-rand -0.059); VAL n=175 mean=-0.097R; Holm p=1.0 |
| verdict | REJECTED at G1 (no positive DEV expectancy; not better than controls); holdout unopened |

## A9. B-C  (FB, model B)

| Field | Value |
|---|---|
| hypothesis | B-A plus options gamma/positioning levels |
| data_required | QQQ/NDX point-in-time OI by strike |
| data_status | BLOCKED: no historical OI |
| splits | - |
| primary_metric | - |
| controls | - |
| gates | - |
| status | BLOCKED |
| preregistered_utc | 2026-11-08T05:00Z |
| result_summary | — |
| verdict | BLOCKED (data) |

## A10. B-D  (FB, model B)

| Field | Value |
|---|---|
| hypothesis | B-A plus order-flow absorption / imbalance / replenishment |
| data_required | CME NQ L3 orders + trades with aggressor side (tick, nanosecond timestamps) |
| data_status | BLOCKED: CME Group Lite required; free futures tick has no side/quotes |
| splits | - |
| primary_metric | - |
| controls | - |
| gates | - |
| status | BLOCKED |
| preregistered_utc | 2026-11-08T05:00Z |
| result_summary | — |
| verdict | BLOCKED (data) |

## A11. B-E  (FB, model B)

| Field | Value |
|---|---|
| hypothesis | B-A plus failed-auction confirmation (outside prior VA, close back inside) |
| data_required | LSE futures/NASDAQ100 1m 2017-04..2026-11 |
| data_status | AVAILABLE |
| splits | DEV/VAL/HOLDOUT |
| primary_metric | mean net R; filter vs base |
| controls | C-rand,C-time,B-A |
| gates | G1-G4 |
| status | COMPLETED |
| preregistered_utc | 2026-11-08T05:00Z |
| result_summary | DEV n=292 mean=-0.213R [-0.317,-0.100] P(+1R)=0.422 (C-rand -0.065); VAL n=136 mean=-0.070R; Holm p=1.0 |
| verdict | REJECTED at G1 (no positive DEV expectancy; not better than controls); holdout unopened |

## A12. B-F  (FB, model B)

| Field | Value |
|---|---|
| hypothesis | Combined available filters B-B AND B-E |
| data_required | LSE futures/NASDAQ100 1m 2017-04..2026-11 |
| data_status | PROVISIONAL (C,D missing) |
| splits | DEV/VAL/HOLDOUT |
| primary_metric | mean net R; filter vs base |
| controls | C-rand,C-time,B-A |
| gates | G1-G4 |
| status | COMPLETED |
| preregistered_utc | 2026-11-08T05:00Z |
| result_summary | DEV n=137 mean=-0.319R [-0.471,-0.156] P(+1R)=0.375 (C-rand -0.054); VAL n=30 mean=0.068R; Holm p=1.0 |
| verdict | REJECTED at G1 (no positive DEV expectancy; not better than controls); holdout unopened |

## A13. X1  (EXEC, model A,B)

| Field | Value |
|---|---|
| hypothesis | Cost/latency/ordering sensitivity of every FA/FB variant (zero/base/stress/MNQ; +1 bar latency; optimistic ordering) |
| data_required | LSE futures/NASDAQ100 1m 2017-04..2026-11 |
| data_status | AVAILABLE (no bid/ask: PROVISIONAL) |
| splits | DEV |
| primary_metric | mean net R by scenario |
| controls | - |
| gates | report-only |
| status | COMPLETED |
| preregistered_utc | 2026-11-08T05:00Z |
| result_summary | No variant positive under base/stress/MNQ costs; max zero-cost +0.025R (A3); same-bar ambiguity <=1% |
| verdict | Results robust to execution assumptions (PROVISIONAL: no bid/ask) |

## A14. P1  (PROP, model A)

| Field | Value |
|---|---|
| hypothesis | Prop-firm lifecycle EV of Model A under parameterised rulebooks |
| data_required | verified current firm rules |
| data_status | BLOCKED for verification: firm sites not on network allowlist; scenarios labelled UNVERIFIED |
| splits | - |
| primary_metric | expected net cash per attempt |
| controls | zero-edge baseline |
| gates | report-only |
| status | COMPLETED (UNVERIFIED rules) |
| preregistered_utc | 2026-11-08T05:00Z |
| result_summary | Expected cash per attempt below zero-edge random baseline at every sizing (e.g. 10 MNQ T1: A1 $45 vs random $197) |
| verdict | No account recommended |

## A15. N1-A1  (N1, model A)

| Field | Value |
|---|---|
| hypothesis | A1 with stop/target/tolerance scaled by prior RTH close / 25,000 (trader-era geometry); everything else identical |
| data_required | LSE futures/NASDAQ100 1m 2017-04..2026-11 |
| data_status | AVAILABLE |
| splits | DEV/VAL/HOLDOUT |
| primary_metric | mean net R |
| controls | C-rand,C-time (same scaled bracket) |
| gates | G1-G4; Holm over all 18 FA/FB/N1 tests |
| status | COMPLETED |
| preregistered_utc | 2026-11-08T05:40Z |
| result_summary | DEV n=366 mean=-0.195R [-0.311,-0.075] (C-rand -0.087); VAL n=170 mean=-0.091R [-0.249,0.085] |
| verdict | REJECTED at G1; holdout unopened |

## A16. N1-A2  (N1, model A)

| Field | Value |
|---|---|
| hypothesis | A2 with stop/target/tolerance scaled by prior RTH close / 25,000 (trader-era geometry); everything else identical |
| data_required | LSE futures/NASDAQ100 1m 2017-04..2026-11 |
| data_status | AVAILABLE |
| splits | DEV/VAL/HOLDOUT |
| primary_metric | mean net R |
| controls | C-rand,C-time (same scaled bracket) |
| gates | G1-G4; Holm over all 18 FA/FB/N1 tests |
| status | COMPLETED |
| preregistered_utc | 2026-11-08T05:40Z |
| result_summary | DEV n=494 mean=-0.071R [-0.168,0.026] (C-rand -0.120); VAL n=241 mean=-0.150R [-0.290,-0.001] |
| verdict | REJECTED at G1; holdout unopened |

## A17. N1-A3  (N1, model A)

| Field | Value |
|---|---|
| hypothesis | A3 with stop/target/tolerance scaled by prior RTH close / 25,000 (trader-era geometry); everything else identical |
| data_required | LSE futures/NASDAQ100 1m 2017-04..2026-11 |
| data_status | AVAILABLE |
| splits | DEV/VAL/HOLDOUT |
| primary_metric | mean net R |
| controls | C-rand,C-time (same scaled bracket) |
| gates | G1-G4; Holm over all 18 FA/FB/N1 tests |
| status | COMPLETED |
| preregistered_utc | 2026-11-08T05:40Z |
| result_summary | DEV n=400 mean=-0.067R [-0.179,0.044] (C-rand -0.103); VAL n=204 mean=-0.097R [-0.257,0.061] |
| verdict | REJECTED at G1; holdout unopened |

## A18. N1-A4  (N1, model A)

| Field | Value |
|---|---|
| hypothesis | A4 with stop/target/tolerance scaled by prior RTH close / 25,000 (trader-era geometry); everything else identical |
| data_required | LSE futures/NASDAQ100 1m 2017-04..2026-11 |
| data_status | AVAILABLE |
| splits | DEV/VAL/HOLDOUT |
| primary_metric | mean net R |
| controls | C-rand,C-time (same scaled bracket) |
| gates | G1-G4; Holm over all 18 FA/FB/N1 tests |
| status | COMPLETED |
| preregistered_utc | 2026-11-08T05:40Z |
| result_summary | DEV n=1272 mean=-0.101R [-0.164,-0.038] (C-rand -0.101); VAL n=577 mean=-0.066R [-0.152,0.028] |
| verdict | REJECTED at G1; holdout unopened |

## A19. N1-B-A  (N1, model B)

| Field | Value |
|---|---|
| hypothesis | B-A with stop/target/tolerance scaled by prior RTH close / 25,000 (trader-era geometry); everything else identical |
| data_required | LSE futures/NASDAQ100 1m 2017-04..2026-11 |
| data_status | AVAILABLE |
| splits | DEV/VAL/HOLDOUT |
| primary_metric | mean net R |
| controls | C-rand,C-time (same scaled bracket) |
| gates | G1-G4; Holm over all 18 FA/FB/N1 tests |
| status | COMPLETED |
| preregistered_utc | 2026-11-08T05:40Z |
| result_summary | DEV n=2915 mean=-0.339R [-0.382,-0.298] (C-rand -0.220); VAL n=1267 mean=-0.181R [-0.255,-0.102] |
| verdict | REJECTED at G1; holdout unopened |

## A20. N1-B-B  (N1, model B)

| Field | Value |
|---|---|
| hypothesis | B-B with stop/target/tolerance scaled by prior RTH close / 25,000 (trader-era geometry); everything else identical |
| data_required | LSE futures/NASDAQ100 1m 2017-04..2026-11 |
| data_status | AVAILABLE |
| splits | DEV/VAL/HOLDOUT |
| primary_metric | mean net R |
| controls | C-rand,C-time (same scaled bracket) |
| gates | G1-G4; Holm over all 18 FA/FB/N1 tests |
| status | COMPLETED |
| preregistered_utc | 2026-11-08T05:40Z |
| result_summary | DEV n=316 mean=-0.253R [-0.375,-0.131] (C-rand -0.211); VAL n=100 mean=-0.070R [-0.316,0.221] |
| verdict | REJECTED at G1; holdout unopened |

## A21. N1-B-Bt  (N1, model B)

| Field | Value |
|---|---|
| hypothesis | B-Bt with stop/target/tolerance scaled by prior RTH close / 25,000 (trader-era geometry); everything else identical |
| data_required | LSE futures/NASDAQ100 1m 2017-04..2026-11 |
| data_status | AVAILABLE |
| splits | DEV/VAL/HOLDOUT |
| primary_metric | mean net R |
| controls | C-rand,C-time (same scaled bracket) |
| gates | G1-G4; Holm over all 18 FA/FB/N1 tests |
| status | COMPLETED |
| preregistered_utc | 2026-11-08T05:40Z |
| result_summary | DEV n=345 mean=-0.261R [-0.373,-0.145] (C-rand -0.198); VAL n=95 mean=-0.209R [-0.450,0.080] |
| verdict | REJECTED at G1; holdout unopened |

## A22. N1-B-E  (N1, model B)

| Field | Value |
|---|---|
| hypothesis | B-E with stop/target/tolerance scaled by prior RTH close / 25,000 (trader-era geometry); everything else identical |
| data_required | LSE futures/NASDAQ100 1m 2017-04..2026-11 |
| data_status | AVAILABLE |
| splits | DEV/VAL/HOLDOUT |
| primary_metric | mean net R |
| controls | C-rand,C-time (same scaled bracket) |
| gates | G1-G4; Holm over all 18 FA/FB/N1 tests |
| status | COMPLETED |
| preregistered_utc | 2026-11-08T05:40Z |
| result_summary | DEV n=308 mean=-0.290R [-0.399,-0.168] (C-rand -0.212); VAL n=136 mean=-0.141R [-0.379,0.160] |
| verdict | REJECTED at G1; holdout unopened |

## A23. N1-B-F  (N1, model B)

| Field | Value |
|---|---|
| hypothesis | B-F with stop/target/tolerance scaled by prior RTH close / 25,000 (trader-era geometry); everything else identical |
| data_required | LSE futures/NASDAQ100 1m 2017-04..2026-11 |
| data_status | AVAILABLE |
| splits | DEV/VAL/HOLDOUT |
| primary_metric | mean net R |
| controls | C-rand,C-time (same scaled bracket) |
| gates | G1-G4; Holm over all 18 FA/FB/N1 tests |
| status | COMPLETED |
| preregistered_utc | 2026-11-08T05:40Z |
| result_summary | DEV n=50 mean=-0.544R [-0.791,-0.298] (C-rand -0.214); VAL n=15 mean=0.414R [-0.344,1.319] |
| verdict | REJECTED at G1; holdout unopened |

## A24. P8-F1  (PHASE8, model B)

| Field | Value |
|---|---|
| hypothesis | Accuracy of 1m-approximated prior-day volume profile vs exact tick-built profile (20 random sessions) |
| data_required | LSE futures/NASDAQ100 tick trades (20 sessions) |
| data_status | AVAILABLE |
| splits | DEV/VAL sample |
| primary_metric | abs error of POC/VAH/VAL |
| controls | - |
| gates | report-only |
| status | COMPLETED |
| preregistered_utc | 2026-11-08T06:00Z |
| result_summary | median abs err POC/VAH/VAL 0.88/0.63/0.50 pts; within 5pt 85/90/95%; tick vol == 1m vol |
| verdict | Approximation adequate; does not explain Model B failure |

## A25. P8-F2  (PHASE8, model A,B)

| Field | Value |
|---|---|
| hypothesis | Same-bar stop/target ambiguity rate (is 1s resolution needed?) |
| data_required | 1m bars |
| data_status | AVAILABLE |
| splits | DEV |
| primary_metric | share of trades whose outcome differs pessimistic vs optimistic |
| controls | - |
| gates | report-only |
| status | COMPLETED |
| preregistered_utc | 2026-11-08T06:00Z |
| result_summary | <=1.0% of trades in every variant |
| verdict | 1s resolution unnecessary; uncertainty closed |

## A26. A-INT  (INTERVIEW, model A)

| Field | Value |
|---|---|
| hypothesis | Interview Model A: short sweep of a high inside the swing range WITH a QQQ options-related level above it; 25pt stop, BE@+1R, +40pt target |
| data_required | QQQ point-in-time OI by strike + the trader's level-selection rule |
| data_status | BLOCKED: no historical OI; OPRA data only from 2025-10 (inside holdout); selection rule unstated |
| splits | - |
| primary_metric | - |
| controls | - |
| gates | - |
| status | BLOCKED |
| preregistered_utc | 2026-11-08T07:00Z |
| result_summary | — |
| verdict | BLOCKED (data + specification) |

## A27. B-INT  (INTERVIEW, model B)

| Field | Value |
|---|---|
| hypothesis | Interview Model B: prior-day VP/TPO levels + options confluence + order-flow absorption confirmation; 12.5pt stop; BE on impulse; 80% at 4R |
| data_required | CME NQ L3 orders + aggressor-side trades; OI; mechanical absorption definition |
| data_status | BLOCKED: paid feed; L3 only from 2026-02 (inside holdout); trader has not formalised the criteria |
| splits | - |
| primary_metric | - |
| controls | - |
| gates | - |
| status | BLOCKED |
| preregistered_utc | 2026-11-08T07:00Z |
| result_summary | — |
| verdict | BLOCKED (data + specification) |

## A28. AV2-S  (V2, model A)

| Field | Value |
|---|---|
| hypothesis | Short-only sweep-and-reclaim of PD/ON/60m-consolidation high lying within 15m swing range [SL2,SH2]; v1 exits |
| data_required | LSE futures/NASDAQ100 1m 2017-04..2026-11 |
| data_status | AVAILABLE |
| splits | DEV/VAL (holdout locked) |
| primary_metric | mean net R |
| controls | C-rand-samedir,C-time |
| gates | G1-G3; Holm over 6 V2 tests (24-test Holm reported) |
| status | COMPLETED |
| preregistered_utc | 2026-11-08T07:00Z |
| result_summary | DEV n=592 mean=-0.103R [-0.180,-0.020] (C-rand -0.113); VAL n=295 mean=-0.118R [-0.241,0.011]; Holm p=1.0 |
| verdict | REJECTED at G1 (skeleton without central component); holdout unopened |

## A29. AV2-SD  (V2, model A)

| Field | Value |
|---|---|
| hypothesis | AV2-S and 15m swing bias DOWN |
| data_required | LSE futures/NASDAQ100 1m 2017-04..2026-11 |
| data_status | AVAILABLE |
| splits | DEV/VAL |
| primary_metric | mean net R |
| controls | C-rand-samedir,C-time |
| gates | G1-G3 |
| status | COMPLETED |
| preregistered_utc | 2026-11-08T07:00Z |
| result_summary | DEV n=136 mean=-0.168R [-0.324,-0.011] (C-rand -0.091); VAL n=88 mean=-0.176R [-0.393,0.051]; Holm p=1.0 |
| verdict | REJECTED at G1 (skeleton without central component); holdout unopened |

## A30. BV2-VA-4R  (V2, model B)

| Field | Value |
|---|---|
| hypothesis | 5m failed auction at prior volume VA (beyond VAL/VAH, close back inside VA); 12.5 stop; BE on +1R touch; 80% at 4R; 20% runner to BE/close |
| data_required | LSE futures/NASDAQ100 1m 2017-04..2026-11 |
| data_status | AVAILABLE |
| splits | DEV/VAL |
| primary_metric | mean net R; share reaching 4R |
| controls | C-rand,C-time |
| gates | G1-G3 |
| status | COMPLETED |
| preregistered_utc | 2026-11-08T07:00Z |
| result_summary | DEV n=1234 mean=-0.085R [-0.171,0.006] (C-rand -0.068); VAL n=671 mean=-0.013R [-0.133,0.109]; Holm p=1.0; 80%-target hit DEV 0.094 |
| verdict | REJECTED at G1 (skeleton without central component); holdout unopened |

## A31. BV2-VA-VW  (V2, model B)

| Field | Value |
|---|---|
| hypothesis | As BV2-VA-4R but 80% target = VWAP if >=1R away at entry else 4R |
| data_required | LSE futures/NASDAQ100 1m 2017-04..2026-11 |
| data_status | AVAILABLE |
| splits | DEV/VAL |
| primary_metric | mean net R |
| controls | C-rand,C-time |
| gates | G1-G3 |
| status | COMPLETED |
| preregistered_utc | 2026-11-08T07:00Z |
| result_summary | DEV n=1234 mean=-0.106R [-0.187,-0.020] (C-rand -0.072); VAL n=671 mean=-0.023R [-0.138,0.097]; Holm p=1.0; 80%-target hit DEV 0.109 |
| verdict | REJECTED at G1 (skeleton without central component); holdout unopened |

## A32. BV2-PD-4R  (V2, model B)

| Field | Value |
|---|---|
| hypothesis | 5m failed auction at prior-day RTH low/high (beyond and close back inside prior range); interview exits (4R) |
| data_required | LSE futures/NASDAQ100 1m 2017-04..2026-11 |
| data_status | AVAILABLE |
| splits | DEV/VAL |
| primary_metric | mean net R |
| controls | C-rand,C-time |
| gates | G1-G3 |
| status | COMPLETED |
| preregistered_utc | 2026-11-08T07:00Z |
| result_summary | DEV n=1228 mean=-0.061R [-0.147,0.024] (C-rand -0.048); VAL n=666 mean=-0.129R [-0.259,0.015]; Holm p=1.0; 80%-target hit DEV 0.099 |
| verdict | REJECTED at G1 (skeleton without central component); holdout unopened |

## A33. BV2-PD-VW  (V2, model B)

| Field | Value |
|---|---|
| hypothesis | As BV2-PD-4R with VWAP-else-4R main target |
| data_required | LSE futures/NASDAQ100 1m 2017-04..2026-11 |
| data_status | AVAILABLE |
| splits | DEV/VAL |
| primary_metric | mean net R |
| controls | C-rand,C-time |
| gates | G1-G3 |
| status | COMPLETED |
| preregistered_utc | 2026-11-08T07:00Z |
| result_summary | DEV n=1228 mean=-0.050R [-0.132,0.036] (C-rand -0.052); VAL n=666 mean=-0.157R [-0.281,-0.027]; Holm p=1.0; 80%-target hit DEV 0.138 |
| verdict | REJECTED at G1 (skeleton without central component); holdout unopened |

## A34. L1  (V2, model A,B)

| Field | Value |
|---|---|
| hypothesis | Payoff ladder of the trader's brackets on random entries vs driftless theory (P(+1R)=0.5; P(+1.6R/+1R)=0.625; P(+4R/+1R)=0.25; gross EV 0) |
| data_required | LSE futures/NASDAQ100 1m 2017-04..2026-11 |
| data_status | AVAILABLE |
| splits | DEV+VAL |
| primary_metric | conditional hit probabilities |
| controls | theory |
| gates | report-only |
| status | COMPLETED |
| preregistered_utc | 2026-11-08T07:00Z |
| result_summary | A: P(+1R first)=0.4995, P(+1.6R/+1R)=0.6343 (theory .625), gross -0.0005R; B: P(+4R/+1R)=0.2409 (theory .25) |
| verdict | Coin-flip premise holds for random entries and implies ~zero gross EV |

## A35. P2  (V2, model A)

| Field | Value |
|---|---|
| hypothesis | Zero-edge coin-flip with trader's Model A bracket, 1/2/5 NQ, 1-2 trades/session, generic 50K/100K/150K EOD-trailing templates, 250-day eval cap; compare P(pass) with reported ~0.4 and gambler's-ruin MLL/(MLL+target) |
| data_required | LSE futures/NASDAQ100 1m 2017-04..2026-11 |
| data_status | AVAILABLE (rules UNVERIFIED) |
| splits | DEV+VAL |
| primary_metric | P(pass), months to resolution, E[cash] |
| controls | analytic gambler's ruin |
| gates | report-only |
| status | COMPLETED (UNVERIFIED rules) |
| preregistered_utc | 2026-11-08T07:00Z |
| result_summary | Zero-edge coin flip passes 12-30% across feasible cells (1 NQ G50 base: 0.258); P(>=4/10/0.26)=0.24 |
| verdict | Reported ~4/10 pass rate and 40-50% ROI not distinguishable from zero edge |

## A36. OF-F0  (MECH-OF, model B)

| Field | Value |
|---|---|
| hypothesis | Tick-test signing of free LSE NQ prints vs exchange aggressor side (20 DEV/VAL sessions) |
| data_required | LSE ticks (held) + Databento GLBX.MDP3 trades (20 days) |
| data_status | PENDING DATA (Databento account + allowlist) |
| splits | DEV/VAL sample |
| primary_metric | agreement rate |
| controls | - |
| gates | report-only (>=90% = usable) |
| status | COMPLETED (pilot) |
| preregistered_utc | 2026-11-08T08:00Z |
| result_summary | tick rule vs exchange aggressor: 77% trades / 84% volume; LSE tape ~73% of CME volume |
| verdict | Free LSE tape NOT usable for signed flow (<90%) |

## A37. OF-F1  (MECH-OF, model B)

| Field | Value |
|---|---|
| hypothesis | E1: absorption at BV2-VA failed auctions (sell-aggressor vol at <=VAL / median displayed bid size >=5, penetration <=2pts, last-minute buy>=sell aggressor); exits BV2-VA-4R |
| data_required | Databento GLBX.MDP3 tbbo NQ front month, event windows |
| data_status | PENDING DATA (cost check first; within $125 credits expected) |
| splits | DEV 2017-05..2021 / VAL 2022-2023; holdout locked |
| primary_metric | mean net R; filter-vs-base |
| controls | BV2-VA without absorption; C-rand; executed-volume-only control |
| gates | G1-G3; Holm |
| status | STOPPED at Stage 0 (pilot): alignment stop rule triggered; AR found non-discriminative |
| preregistered_utc | 2026-11-08T08:00Z |
| result_summary | Official quote mbp-1 $94.50 (56.4 GB) full DEV+VAL; pilot $2.51; tbbo $104.76; spec clarified pre-data (e1/E1_SPEC_v1_1.md) |
| verdict | Not tested (v1.2). Candidate v1.3 proposed (per-level ratio; CME 1m bars) |

## A38. OF-F2  (MECH-OF, model B)

| Field | Value |
|---|---|
| hypothesis | Exhaustion: aggressor volume per point in final push < 0.5x prior push at 60-min extreme |
| data_required | Databento tbbo |
| data_status | PENDING DATA |
| splits | DEV/VAL |
| primary_metric | mean net R |
| controls | B-A base; C-rand |
| gates | G1-G3 |
| status | DESIGNED |
| preregistered_utc | 2026-11-08T08:00Z |
| result_summary | — |
| verdict | — |

## A39. OF-F3  (MECH-OF, model B)

| Field | Value |
|---|---|
| hypothesis | Pipeline positive control: 1-min aggressor imbalance vs same-minute return |
| data_required | Databento trades |
| data_status | PENDING DATA |
| splits | DEV/VAL |
| primary_metric | correlation |
| controls | shuffled minutes |
| gates | validity check (failure invalidates F1) |
| status | DESIGNED |
| preregistered_utc | 2026-11-08T08:00Z |
| result_summary | — |
| verdict | — |

## A40. O1  (MECH-OPT, model A)

| Field | Value |
|---|---|
| hypothesis | Negative naive-sign QQQ GEX day -> last-30-min momentum (Baltussen et al. 2021) |
| data_required | QQQ OI + IV daily |
| data_status | BLOCKED for confirmation: pre-holdout OI affordable only 2023-03-28..2023-12-29 |
| splits | exploratory only |
| primary_metric | mean R by GEX sign |
| controls | GEX>0 days; permuted GEX |
| gates | exploratory |
| status | DESIGNED/BLOCKED |
| preregistered_utc | 2026-11-08T08:00Z |
| result_summary | — |
| verdict | — |

## A41. O2  (MECH-OPT, model A)

| Field | Value |
|---|---|
| hypothesis | Expiry-day pinning of NQ close to mapped max-OI QQQ strike (Ni-Pearson-Poteshman 2005) |
| data_required | QQQ OI |
| data_status | BLOCKED for confirmation (as O1) |
| splits | exploratory only |
| primary_metric | distance to strike |
| controls | random listed strikes; non-expiry days |
| gates | exploratory |
| status | DESIGNED/BLOCKED |
| preregistered_utc | 2026-11-08T08:00Z |
| result_summary | — |
| verdict | — |

## A42. O3  (MECH-OPT, model A)

| Field | Value |
|---|---|
| hypothesis | Trader Model A: AV2-S shorts with a top-3 call-OI strike (<=7 DTE) mapped 0-41 NQ pts above swept high |
| data_required | QQQ OI + NQ/QQQ ratio |
| data_status | BLOCKED for confirmation (as O1) |
| splits | exploratory only |
| primary_metric | mean net R |
| controls | arbitrary listed strike at matched distance; AV2-S base |
| gates | exploratory |
| status | DESIGNED/BLOCKED |
| preregistered_utc | 2026-11-08T08:00Z |
| result_summary | — |
| verdict | — |

## A43. E1-P0  (MECH-OF, model B)

| Field | Value |
|---|---|
| hypothesis | E1 Stage-0 pilot (outcome-blind): 119 mbp-1 windows |
| data_required | Databento GLBX.MDP3 mbp-1 NQ.c.0 |
| data_status | SPENT <= $2.69 of credits (approved cap $2.70) |
| splits | DEV/VAL sample |
| primary_metric | validity checks |
| controls | - |
| gates | v1.2 stop rules |
| status | COMPLETED |
| preregistered_utc | 2026-11-08T07:30Z |
| result_summary | side N 0%; pre-trade BBO confirmed (93%); LSE/CME >1 tick on 9.5% of minutes (STOP); prevalence 19.5% after uint32 fix |
| verdict | Stage 1 not authorised under v1.2 |

## A44. E1-D0  (MECH-OF, model B)

| Field | Value |
|---|---|
| hypothesis | Zero-cost diagnostic on pilot data: CME bar rebuild, LSE/CME tape comparison, signal-flip, v1.3 causal audit |
| data_required | held pilot mbp-1 + LSE |
| data_status | $0 |
| splits | DEV/VAL pilot |
| primary_metric | validity |
| controls | - |
| gates | report-only |
| status | COMPLETED |
| preregistered_utc | 2026-11-08T09:00Z |
| result_summary | LSE is a different vendor tape (69% of CME prints; 7.2% prints absent from CME at same price within 1s; ~5ms lag); eligibility flips 1.9%; pooled ratio rejected (7.1x inflation); episode ratio frozen in v1.3 |
| verdict | CME bars needed for a clean E1 |

## A45. F1-v1.3  (MECH-OF, model B)

| Field | Value |
|---|---|
| hypothesis | E1 v1.3: episode replenishment RR>=5 & LASTMIN>=0 (secondary RR>=2) on CME-tape BV2-VA signals; exits BV2-VA-4R |
| data_required | Databento ohlcv-1m + mbp-1 (CME) |
| data_status | PENDING APPROVAL (DEV bars quote $5.99) |
| splits | DEV then VAL; holdout locked |
| primary_metric | mean net R; filter-vs-base |
| controls | BV2-VA base; C-rand; executed-volume-only control |
| gates | G1-G3; Holm(2) |
| status | FROZEN (no data) |
| preregistered_utc | 2026-11-08T09:00Z |
| result_summary | — |
| verdict | — |

## A46. E1-R1  (MECH-OF, model B)

| Field | Value |
|---|---|
| hypothesis | CME DEV rebuild (outcome-blind): bars verification, BV2-VA signals and prior-day VA on CME vs LSE, power |
| data_required | Databento GLBX.MDP3 ohlcv-1m NQ.c.0 DEV |
| data_status | SPENT $5.99 quoted (cap $6.10) |
| splits | DEV |
| primary_metric | agreement/power |
| controls | - |
| gates | report-only |
| status | COMPLETED |
| preregistered_utc | 2026-11-08T10:30Z |
| result_summary | integrity clean; roll on Sunday after expiry (18 cross-contract prior days removed); VAL /diff/>5pt 6.1%; signal Jaccard 0.742 (~15% change); A1 MDE 0.31-0.37R; DEV mbp-1 windows quote $49.98 (expected ~$34.73) |
| verdict | Order-book DEV purchase worthwhile for large effects only; awaiting approval |

## A47. E1-IE  (MECH-OF, model B)

| Field | Value |
|---|---|
| hypothesis | Information-efficiency audit: stratified session subsets, official subset costs, clustered MDE, sequential OCs, economic audit |
| data_required | official per-piece quotes; pilot features |
| data_status | $0 |
| splits | DEV |
| primary_metric | MDE / expected cost |
| controls | - |
| gates | report-only |
| status | COMPLETED |
| preregistered_utc | 2026-11-08T12:00Z |
| result_summary | subsets $9.96/$19.77/$29.99/$51.72; MDE full 0.30-0.71R; 3-stage OBF (4.431/2.805/1.981, alpha<=0.025 non-binding) E[cost/H0] $27.32, power 74%; stage 1 official $10.3104 |
| verdict | Recommend 3-stage plan; approve stage 1 cap $10.50 |

## A48. E1-S1  (MECH-OF, model B)

| Field | Value |
|---|---|
| hypothesis | E1 v1.3.1 Stage 1 (look 1, t=0.2): A1/A2 absorption filter vs BV2-VA base on CME, session bootstrap |
| data_required | Databento mbp-1 (stage-1 478 pieces + held pilot) + ohlcv-1m |
| data_status | SPENT worst-case $10.4214 (cap $10.50) |
| splits | DEV stage 1 (119 sessions) |
| primary_metric | delta mean net R |
| controls | base without absorption |
| gates | Bonferroni 0.0125 OBF 5.041/3.191/2.254; futility max z<0 |
| status | COMPLETED (interim) |
| preregistered_utc | 2026-11-09T00:00Z |
| result_summary | base mean -0.138R (681 signals); A1 n=38 delta -0.039 CI [-0.49,0.53] z=-0.15; A2 n=70 delta +0.017 CI [-0.38,0.43] z=0.08 |
| verdict | CONTINUE per frozen rule (no boundary; max z>=0); no edge shown; large effect not yet excluded |

## A49. EX1  (REGIME, model -)

| Field | Value |
|---|---|
| hypothesis | Adaptive regime walk-forward: S1 ORB, S2 intraday momentum, S3 VWAP reversion, S4 gap fade; U1-U4 unconditional, H1-H4 prespecified conditionals, P-CELL/P-RIDGE portfolio policies (nested selection) |
| data_required | Databento GLBX.MDP3 ohlcv-1m NQ.c.0 DEV (held) |
| data_status | AVAILABLE ($0) |
| splits | DEV walk-forward OOS 2019-2021; VAL reserved; HOLDOUT locked |
| primary_metric | OOS net pts & R per trade (>= +2.0 pts and +0.05 R) |
| controls | no-trade, best-in-training, feature circular-shift placebo, action-shift placebo |
| gates | effect + 2/3 years + Holm(m=36) + placebo |
| status | COMPLETED |
| preregistered_utc | 2026-11-09 (commit 9961f71) |
| result_summary | OOS per trade: U1 +1.61 pts, U2 -1.75, U3 -2.68, U4 -1.43, H1 +2.98 (+0.034R), H2 -0.71, H3 -6.18, H4 +2.26 (+0.112R; 2020 n=29 drives it), P-CELL -3.01, P-RIDGE +0.35; min raw p 0.103; all Holm p = 1.00; no placebo p < 0.05 |
| verdict | STOP: no survivor; $2.56 VAL purchase not recommended |

## A50. MD-F1  (MECH-INFO, model -)

| Field | Value |
|---|---|
| hypothesis | Depth-normalised OFI over [t-60s,t) has partial correlation >0 with the 60-s future vol-scaled mid change beyond past-return + time-of-day baseline; decay curve 1/10/30/300 s |
| data_required | Databento GLBX.MDP3 mbp-1 NQ.c.0, 40 random year-stratified DEV sessions full RTH |
| data_status | Stage A 20 sessions PURCHASED $5.90 (cap $6.20); next stage quoted $20.93 (B1-B3), not purchased |
| splits | DEV random sessions only |
| primary_metric | partial rho vs break-even 0.06 |
| controls | h=1s positive control, contemporaneous R2 validity check, cross-session shifted predictor |
| gates | Holm ledger m=39 (p<=0.00128); CR1 session-clustered slope; economic endpoint gated |
| status | CLOSED via E-ECON-0 STOP; frozen docs/lock preserved; 60-session purchase not made |
| preregistered_utc | 2026-11-09 (commit 74d4f35) |
| result_summary | — |
| verdict | — |

## A51. MD-F2  (MECH-INFO, model -)

| Field | Value |
|---|---|
| hypothesis | After extreme 1-s sweeps (>=p99 aggressor volume, >=4 ticks): F2a mean signed 60-s change != 0; F2b signed change decreases with replenishment ratio beyond OFI |
| data_required | same purchase as MD-F1 |
| data_status | Stage A 20 sessions PURCHASED $5.90 (cap $6.20); next stage quoted $20.93 (B1-B3), not purchased |
| splits | DEV random sessions only |
| primary_metric | signed future mid change (pts) vs cost 0.6 |
| controls | unconditional event mean; OFI baseline |
| gates | Holm ledger m=39 (p<=0.00128); CR1 session-clustered slope; economic endpoint gated |
| status | CLOSED via E-ECON-0 STOP; frozen docs/lock preserved; 60-session purchase not made |
| preregistered_utc | 2026-11-09 (commit 74d4f35) |
| result_summary | — |
| verdict | — |

## A52. MD-F3  (MECH-INFO, model -)

| Field | Value |
|---|---|
| hypothesis | Range compression adds to HAR-intraday forecasts of next-30-min log RV |
| data_required | held CME DEV ohlcv-1m |
| data_status | HELD ($0) |
| splits | EX1 walk-forward folds |
| primary_metric | OOS QLIKE reduction >=2% |
| controls | HAR-intraday baseline |
| gates | Diebold-Mariano, session blocks |
| status | DESIGNED - optional, awaiting approval |
| preregistered_utc | — |
| result_summary | — |
| verdict | — |

## A53. E-ECON-0  (MECH-INFO, model -)

| Field | Value |
|---|---|
| hypothesis | Economic-necessity screen: frozen OFI60 partial rho vs stress break-even 0.104 (60 s, aggressive, forward-only causal execution) |
| data_required | 20 held Stage A mbp-1 sessions |
| data_status | HELD ($0); sessions now exploratory |
| splits | DEV 2017-2021 |
| primary_metric | one-sided 95% upper bound of partial rho |
| controls | B1 baseline; session-cluster bootstrap |
| gates | STOP <0.104 / CONTINUE / INCONCLUSIVE |
| status | COMPLETED |
| preregistered_utc | 2026-11-09 (commit 2b1f1ce) |
| result_summary | rho=-0.008, upper95 0.0067 (CR1) / 0.0052 (boot); forward-only net/trade base -0.28, stress -0.73 pts; cross-fit base -0.82 |
| verdict | STOP: aggressive 60-s OFI line economically non-viable |

## A54. MR1-DEMO  (INFRA, model -)

| Field | Value |
|---|---|
| hypothesis | M-R1 point-in-time replay kernel demonstration (not an outcome hypothesis; NOT counted in the multiplicity ledger) |
| data_required | held CME NQ DEV 1m bars; ALFRED vintages; FOMC calendar (free) |
| data_status | $0 |
| splits | DEV 2019-07-17..2019-08-14 (exploratory, already explored) |
| primary_metric | leakage audit / cycle completion |
| controls | prefix-invariance, future-perturbation, clock-gated evaluator |
| gates | - |
| status | COMPLETED |
| preregistered_utc | episode fixed in AURUM_MINIMAL_DEMONSTRATION.md |
| result_summary | frozen baseline WAIT 21/21; coverage 19/21; Brier 0.264 vs 0.25 (no skill); leakage audit PASS; proposals MR1-P4/P5 PROPOSED_UNVALIDATED (development-only, hindsight-tagged) |
| verdict | mechanics demonstrated; no predictive claim |

## A55. SDZ-PRIMARY  (PA-SEQ, model -)

| Field | Value |
|---|---|
| hypothesis | 15-min displacement-origin S/D zone (/body/>=1.5 ATR15; origin candle, width 0.1-1.0 ATR): after interaction A and rebound B >= 1.0 ATR, revisit C and 5-min close break D predict continuation beyond matched random entries; T1 (stop beyond zone, 1.5R, 15:55) has positive net expectancy. R sensitivity {0.5,1.5} prespecified |
| data_required | held CME NQ DEV 1m RTH grid (market_cme_dev.pkl) |
| data_status | HELD ($0) |
| splits | DEV 2017-04..2021-12 only (exploratory; already explored); VAL/HOLDOUT untouched |
| primary_metric | T1 net pts/trade; 60-min continuation (ATR) minus matched control C5 |
| controls | C1 no rebound, C2 small rebound, C3 swing levels, C4 direct break, C5 matched random (year, ATR tercile, trend sign, hour) |
| gates | PROMISING needs T1 CI>0 + continuation>C5 CI>0 + >=3/5 years; session-clustered bootstrap B=2000 |
| status | COMPLETED (exploratory) |
| preregistered_utc | 2026-11-10 (commit 326f254) |
| result_summary | 992 sessions: 106 interactions, 38 meaningful rebounds, 10 primary breaks (~2.5/yr). Q1 break by close 28.9% [13.5,44.7], by next close 71.1%; ret60 +0.71 ATR [-0.39,+2.17] (n=7); diff vs C5 +0.53 [-0.76,+2.18]; T1 +4.08 pts [-9.70,+18.11] (n=9); R=1.5 cell T1 +16.88 on n=5 (not an edge). See sdz/SDZ_RESULTS.md |
| verdict | NO INCREMENTAL EDGE (frozen rule; power-limited, n=7-10); scope: RTH-only, zones live <=1 session. Reference screenshots (received after results) show an overnight multi-day version - NOT tested |

## A56. SDZ-LOOSE-POSTHOC  (PA-SEQ, model -)

| Field | Value |
|---|---|
| hypothesis | Same sequence and rules with looser zones (/body/>=1.0 ATR15, width <=1.5 ATR); chosen AFTER seeing the primary's small counts |
| data_required | held CME NQ DEV 1m RTH grid (market_cme_dev.pkl) |
| data_status | HELD ($0) |
| splits | DEV 2017-04..2021-12 only (exploratory; already explored); VAL/HOLDOUT untouched |
| primary_metric | T1 net pts/trade; 60-min continuation (ATR) minus matched control C5 |
| controls | C1 no rebound, C2 small rebound, C3 swing levels, C4 direct break, C5 matched random (year, ATR tercile, trend sign, hour) |
| gates | PROMISING needs T1 CI>0 + continuation>C5 CI>0 + >=3/5 years; session-clustered bootstrap B=2000 |
| status | COMPLETED (exploratory, POST-HOC) |
| preregistered_utc | not preregistered (post-hoc sensitivity, 2026-11-10) |
| result_summary | 1,058 interactions, 408 rebounds, 98 breaks (~25/yr). Q1 break by close 25.2% [20.9,29.7], by next close 62.5%; larger rebound -> fewer failures (Holm p<0.002; survives time-left check); ret60 +0.10 ATR [-0.16,+0.40] (n=75); diff vs C5 +0.11 [-0.14,+0.41]; T1 +1.31 pts [-5.42,+8.23] (n=91; 2/5 yrs >0); T2 +3.75 [-1.76,+9.51]; T3 +4.10 [-5.06,+14.50]; no ret60 condition survives Holm (lower-high raw p 0.03, Holm 0.30) |
| verdict | NO INCREMENTAL EDGE (not distinguishable from matched random entries); scope: RTH-only, zones live <=1 session. Reference screenshots (received after results) show an overnight multi-day version - NOT tested |

## A57. ONZ-SEQ  (ONZ, model -)

| Field | Value |
|---|---|
| hypothesis | Overnight multi-day zone sequence (zone = complete 15-min base before a displacement >= 1.25 U; 5-day life; touch -> rebound >= 1 U -> return -> first completed 15-min close beyond the far boundary): the first break continues more than matched random entries at 240 trading minutes. Separate from SDZ (regular hours) |
| data_required | held Databento GLBX.MDP3 ohlcv-1m NQ.c.0 DEV, full Globex session |
| data_status | HELD ($0) |
| splits | DEV 2017-04..2021-12 only (exploratory; already explored); VAL/HOLDOUT untouched; 2026 screenshot episode not used |
| primary_metric | paired difference first break - matched random, 240-min move in U; smallest effect of interest 0.15 SD |
| controls | ordinary zone breaks (no / smaller rebound); matched random entries (year, U tercile, clock hour, prior 240-min trend sign) |
| gates | PROMISING: CI of difference > 0 and a policy passes; NO INCREMENTAL EDGE: CI below smallest effect of interest and no policy passes; week-clustered bootstrap B=2000 |
| status | CLOSED (COMPLETED (exploratory; single run)) |
| preregistered_utc | 2026-11-11 (commit 3e78ce5) |
| result_summary | 1,246 zones, 661 rebounds, 491 first-break signals. Zone closed through within 1 day 58.7% [55.5,62.0], by expiry 77.3%. First break reclaimed within a day 66.1% (matched random same distance 62.2%, post-hoc). 240-min move -0.12 U [-0.38,+0.13]; difference vs matched -0.19 U [-0.48,+0.06] (n=487), below the 0.42 U effect of interest. Rebound size, lower highs and second breaks add nothing. Unplanned: ordinary breaks continue more than the sequence (-0.45 U [-0.87,-0.06] at 240 min). See onz/ONZ_RESULTS.md |
| verdict | NO INCREMENTAL EDGE (adequately powered; applies to this zone definition on 2017-2021); CLOSED 2026-11-11 by owner: accepted as exploratory evidence; no further variants or validation spend without a new economic hypothesis; knowledge entry KB-ONZ-2026-11 |

## A58. ONZ-P1  (ONZ, model -)

| Field | Value |
|---|---|
| hypothesis | Policy P1: enter at the first confirmed break (15-min close beyond the far boundary); stop 1 tick beyond the zone, 1.5R target, 1-day limit; net expectancy > 0 |
| data_required | held Databento GLBX.MDP3 ohlcv-1m NQ.c.0 DEV, full Globex session |
| data_status | HELD ($0) |
| splits | DEV 2017-04..2021-12 only (exploratory; already explored); VAL/HOLDOUT untouched; 2026 screenshot episode not used |
| primary_metric | net points per trade after $4.50 RT + 1 tick per market fill |
| controls | matched random entries with the same stop distance; ordinary-break trades |
| gates | net > 0 with Holm (m=3) p < 0.05 and >= 3 positive years |
| status | CLOSED (COMPLETED (exploratory; single run)) |
| preregistered_utc | 2026-11-11 (commit 3e78ce5) |
| result_summary | n=466; -1.97 pts/trade [-5.92,+2.13]; -0.04 R; win 39.3%; PF 0.90; max DD -1,012 pts; 2/5 years positive; gross -1.34; bearish -7.70 [-13.56,-1.96], bullish +2.52; vs matched random -2.78 [-7.07,+1.46]; Holm p 1.00 |
| verdict | NO POSITIVE EXPECTANCY; CLOSED 2026-11-11 by owner: accepted as exploratory evidence; no further variants or validation spend without a new economic hypothesis; knowledge entry KB-ONZ-2026-11 |

## A59. ONZ-P2  (ONZ, model -)

| Field | Value |
|---|---|
| hypothesis | Policy P2: enter only at a second confirmed break after the first break was reclaimed (15-min close back beyond the near boundary); same exits; net expectancy > 0 and better than P1 |
| data_required | held Databento GLBX.MDP3 ohlcv-1m NQ.c.0 DEV, full Globex session |
| data_status | HELD ($0) |
| splits | DEV 2017-04..2021-12 only (exploratory; already explored); VAL/HOLDOUT untouched; 2026 screenshot episode not used |
| primary_metric | net points per trade; P2 - P1 |
| controls | matched random entries with the same stop distance |
| gates | net > 0 with Holm (m=3) p < 0.05 and >= 3 positive years |
| status | CLOSED (COMPLETED (exploratory; single run)) |
| preregistered_utc | 2026-11-11 (commit 3e78ce5) |
| result_summary | n=217; -1.45 pts/trade [-6.82,+4.56]; -0.13 R; win 35.9%; PF 0.92; 3/5 years positive; P2 - P1 +0.52 pts [-5.95,+7.16], -0.09 R [-0.28,+0.09]; second-break 240-min move vs first -0.04 U [-0.44,+0.36]; Holm p 1.00 |
| verdict | NO POSITIVE EXPECTANCY; not better than P1; CLOSED 2026-11-11 by owner: accepted as exploratory evidence; no further variants or validation spend without a new economic hypothesis; knowledge entry KB-ONZ-2026-11 |

## A60. ONZ-P3  (ONZ, model -)

| Field | Value |
|---|---|
| hypothesis | Policy P3: no trade at the first break; enter on a retest confirmation (price trades back to the far boundary, then a 15-min close beyond it again, before any reclaim); same exits; net expectancy > 0 |
| data_required | held Databento GLBX.MDP3 ohlcv-1m NQ.c.0 DEV, full Globex session |
| data_status | HELD ($0) |
| splits | DEV 2017-04..2021-12 only (exploratory; already explored); VAL/HOLDOUT untouched; 2026 screenshot episode not used |
| primary_metric | net points per trade |
| controls | matched random entries with the same stop distance |
| gates | net > 0 with Holm (m=3) p < 0.05 and >= 3 positive years |
| status | CLOSED (COMPLETED (exploratory; single run)) |
| preregistered_utc | 2026-11-11 (commit 3e78ce5) |
| result_summary | n=338; -1.36 pts/trade [-6.95,+4.30]; -0.08 R; win 38.5%; PF 0.93; 1/5 years positive; Holm p 1.00 |
| verdict | NO POSITIVE EXPECTANCY; CLOSED 2026-11-11 by owner: accepted as exploratory evidence; no further variants or validation spend without a new economic hypothesis; knowledge entry KB-ONZ-2026-11 |

## A61. MR2-H1  (MR2, model -)

| Field | Value |
|---|---|
| hypothesis | M1 (L2 logistic on trailing returns and realised volatility) beats M0 on next-session NQ direction |
| data_required | Databento GLBX.MDP3 ohlcv-1h NQ.FUT (parent) 2010-06-06..2017-01-01; FOMC/ALFRED calendar (free) |
| data_status | NOT PURCHASED: re-quoted $0.739 on 2026-11-11 (cap $1.00); awaiting owner authorisation and credit confirmation |
| splits | discovery 2010-2016 (never used by Aurum), expanding walk-forward; GO -> DEV 2017-2021 then VAL once; holdout never |
| primary_metric | Brier score of P(up next session), one-sided block-bootstrap, Holm m=3 |
| controls | M0 unconditional Beta posterior; decision policy vs M0 policy after stress costs |
| gates | GO: Holm p<0.05 on its step + Brier gain vs M0 >= 0.00125 + recalibration slope 0.5-1.5 + stress net vs M0 >= +0.5 pts/day + own stress net > 0 + positive vs M0 in >=3 full years; else INCONCLUSIVE/STOP |
| status | PREREGISTERED v1.1 (amended before purchase; frozen, not run) |
| preregistered_utc | 2026-11-11 (MR2_PREREG.md v1.0 @9a98246 + MR2_AMENDMENT_1.md v1.1) |
| result_summary | pipeline power (v2): false GO 0/100; P(GO) 1% at the economic minimum, 55% at ~61% accuracy; M2-vs-M1 and M3-vs-M2 contrasts nearly powerless (1-29%) |
| verdict | — |

## A62. MR2-H2  (MR2, model -)

| Field | Value |
|---|---|
| hypothesis | M2 (M1 + drawdown, 1-year trend, volatility percentile, scheduled-release flag) beats M1 |
| data_required | Databento GLBX.MDP3 ohlcv-1h NQ.FUT (parent) 2010-06-06..2017-01-01; FOMC/ALFRED calendar (free) |
| data_status | NOT PURCHASED: re-quoted $0.739 on 2026-11-11 (cap $1.00); awaiting owner authorisation and credit confirmation |
| splits | discovery 2010-2016 (never used by Aurum), expanding walk-forward; GO -> DEV 2017-2021 then VAL once; holdout never |
| primary_metric | Brier score of P(up next session), one-sided block-bootstrap, Holm m=3 |
| controls | M0 unconditional Beta posterior; decision policy vs M0 policy after stress costs |
| gates | GO: Holm p<0.05 on its step + Brier gain vs M0 >= 0.00125 + recalibration slope 0.5-1.5 + stress net vs M0 >= +0.5 pts/day + own stress net > 0 + positive vs M0 in >=3 full years; else INCONCLUSIVE/STOP |
| status | PREREGISTERED v1.1 (amended before purchase; frozen, not run) |
| preregistered_utc | 2026-11-11 (MR2_PREREG.md v1.0 @9a98246 + MR2_AMENDMENT_1.md v1.1) |
| result_summary | pipeline power (v2): false GO 0/100; P(GO) 1% at the economic minimum, 55% at ~61% accuracy; M2-vs-M1 and M3-vs-M2 contrasts nearly powerless (1-29%) |
| verdict | — |

## A63. MR2-H3  (MR2, model -)

| Field | Value |
|---|---|
| hypothesis | M3 (M2 + context-dependent weights by high-volatility and down-trend state) beats M2: dynamic relevance |
| data_required | Databento GLBX.MDP3 ohlcv-1h NQ.FUT (parent) 2010-06-06..2017-01-01; FOMC/ALFRED calendar (free) |
| data_status | NOT PURCHASED: re-quoted $0.739 on 2026-11-11 (cap $1.00); awaiting owner authorisation and credit confirmation |
| splits | discovery 2010-2016 (never used by Aurum), expanding walk-forward; GO -> DEV 2017-2021 then VAL once; holdout never |
| primary_metric | Brier score of P(up next session), one-sided block-bootstrap, Holm m=3 |
| controls | M0 unconditional Beta posterior; decision policy vs M0 policy after stress costs |
| gates | GO: Holm p<0.05 on its step + Brier gain vs M0 >= 0.00125 + recalibration slope 0.5-1.5 + stress net vs M0 >= +0.5 pts/day + own stress net > 0 + positive vs M0 in >=3 full years; else INCONCLUSIVE/STOP |
| status | PREREGISTERED v1.1 (amended before purchase; frozen, not run) |
| preregistered_utc | 2026-11-11 (MR2_PREREG.md v1.0 @9a98246 + MR2_AMENDMENT_1.md v1.1) |
| result_summary | pipeline power (v2): false GO 0/100; P(GO) 1% at the economic minimum, 55% at ~61% accuracy; M2-vs-M1 and M3-vs-M2 contrasts nearly powerless (1-29%) |
| verdict | — |

## A64. AP-H02a  (AP-IM, model -)

| Field | Value |
|---|---|
| hypothesis | Baltussen et al. 2021: previous close->15:30 return predicts 15:30-16:00; trade 15:31->16:00 in its sign |
| data_required | Databento GLBX.MDP3 ohlcv-1m NQ full Globex 2017-04-03..2021-12-31 (held, explored DEV; roll weeks excluded) |
| data_status | AVAILABLE ($0) |
| splits | DEV only (R1 development evidence); no VAL, no holdout |
| primary_metric | gross pts/trade > 0 |
| controls | sensitivity entry 15:30; family includes EX1 S2 (same data) |
| gates | PILOT_PREREG §6 verdict rules; Holm m=11 across pilot primaries |
| status | COMPLETED |
| preregistered_utc | 2026-11-11 (research/academic/pilot/PILOT_PREREG.md @474da11) |
| result_summary | n=956 gross +1.67 [-0.22, +3.53] pts; net base +0.95 [-0.95, +2.81]; stress +0.37; variants 2; p=0.0416 Holm=0.3744 |
| verdict | INCONCLUSIVE (development data) |

## A65. AP-H04  (AP-TS, model -)

| Field | Value |
|---|---|
| hypothesis | MOP 2012: sign of trailing 12-month return, monthly NQ position |
| data_required | Databento GLBX.MDP3 ohlcv-1m NQ full Globex 2017-04-03..2021-12-31 (held, explored DEV; roll weeks excluded) |
| data_status | AVAILABLE ($0) |
| splits | DEV only (R1 development evidence); no VAL, no holdout |
| primary_metric | net monthly bp > 0 |
| controls | buy-and-hold comparison (reported) |
| gates | PILOT_PREREG §6 verdict rules; Holm m=11 across pilot primaries |
| status | COMPLETED |
| preregistered_utc | 2026-11-11 (research/academic/pilot/PILOT_PREREG.md @474da11) |
| result_summary | 41 months net +238.06 [+143.16, +342.56] bp/month; long 100% of months; corr with buy-and-hold 1.00: identical to passive exposure; p=0.0002 Holm=0.0020 |
| verdict | SUPPORTED IN DEVELOPMENT DATA (not validated); substantively no timing evidence (rule = buy-and-hold in sample) |

## A66. AP-H05  (AP-TS, model -)

| Field | Value |
|---|---|
| hypothesis | Hurst et al. 2017: 1/3/12-month sign blend scaled to 10% vol (36-month estimate) |
| data_required | Databento GLBX.MDP3 ohlcv-1m NQ full Globex 2017-04-03..2021-12-31 (held, explored DEV; roll weeks excluded) |
| data_status | AVAILABLE ($0) |
| splits | DEV only (R1 development evidence); no VAL, no holdout |
| primary_metric | net monthly bp > 0 |
| controls | - |
| gates | PILOT_PREREG §6 verdict rules; Holm m=11 across pilot primaries |
| status | COMPLETED |
| preregistered_utc | 2026-11-11 (research/academic/pilot/PILOT_PREREG.md @474da11) |
| result_summary | 17 months only; net +86.5 bp/month; no interval (n<20; p set to 1.0); p=1.0000 Holm=1.0000 |
| verdict | INCONCLUSIVE (development data) |

## A67. AP-H08a  (AP-FOMC, model -)

| Field | Value |
|---|---|
| hypothesis | Lucca & Moench 2015: 13:45 prior session -> 13:45 FOMC day vs other days |
| data_required | Databento GLBX.MDP3 ohlcv-1m NQ full Globex 2017-04-03..2021-12-31 (held, explored DEV; roll weeks excluded) |
| data_status | AVAILABLE ($0) |
| splits | DEV only (R1 development evidence); no VAL, no holdout |
| primary_metric | event minus other bp > 0 |
| controls | sensitivity 13:30 window; control AP-H08b |
| gates | PILOT_PREREG §6 verdict rules; Holm m=11 across pilot primaries |
| status | COMPLETED |
| preregistered_utc | 2026-11-11 (research/academic/pilot/PILOT_PREREG.md @474da11) |
| result_summary | 22 of 37 meetings testable; event-other +27.91 [-11.89, +66.86] bp; event-only net +36.75 [+17.96, +56.04] pts; 13:30 window +34.1 bp p=0.038; p=0.0786 Holm=0.5404 |
| verdict | INCONCLUSIVE (development data) |

## A68. AP-H08b  (AP-FOMC, model -)

| Field | Value |
|---|---|
| hypothesis | Control: 08:15 -> 08:15 before NFP/CPI (paper: no drift) |
| data_required | Databento GLBX.MDP3 ohlcv-1m NQ full Globex 2017-04-03..2021-12-31 (held, explored DEV; roll weeks excluded) |
| data_status | AVAILABLE ($0) |
| splits | DEV only (R1 development evidence); no VAL, no holdout |
| primary_metric | two-sided event minus other |
| controls | outside pilot Holm |
| gates | PILOT_PREREG §6 verdict rules; Holm m=11 across pilot primaries |
| status | COMPLETED |
| preregistered_utc | 2026-11-11 (research/academic/pilot/PILOT_PREREG.md @474da11) |
| result_summary | 90 events; event-other -15.32 [-47.96, +11.99] bp; two-sided p=0.31 |
| verdict | CONTROL_NULL_AS_EXPECTED |

## A69. AP-H09  (AP-ANN, model -)

| Field | Value |
|---|---|
| hypothesis | Savor & Wilson 2013: 16:00->16:00 on FOMC/NFP/CPI days vs other days |
| data_required | Databento GLBX.MDP3 ohlcv-1m NQ full Globex 2017-04-03..2021-12-31 (held, explored DEV; roll weeks excluded) |
| data_status | AVAILABLE ($0) |
| splits | DEV only (R1 development evidence); no VAL, no holdout |
| primary_metric | event minus other bp > 0 |
| controls | by kind |
| gates | PILOT_PREREG §6 verdict rules; Holm m=11 across pilot primaries |
| status | COMPLETED |
| preregistered_utc | 2026-11-11 (research/academic/pilot/PILOT_PREREG.md @474da11) |
| result_summary | 112 days; event-other +7.74 [-16.21, +31.63] bp; p=0.2650 Holm=1.0000 |
| verdict | INCONCLUSIVE (development data) |

## A70. AP-H15a  (AP-ON, model -)

| Field | Value |
|---|---|
| hypothesis | Cliff, Cooper & Gulen 2008: night (16:00->09:30) minus day (09:30->16:00) |
| data_required | Databento GLBX.MDP3 ohlcv-1m NQ full Globex 2017-04-03..2021-12-31 (held, explored DEV; roll weeks excluded) |
| data_status | AVAILABLE ($0) |
| splits | DEV only (R1 development evidence); no VAL, no holdout |
| primary_metric | mean night-day bp > 0 |
| controls | - |
| gates | PILOT_PREREG §6 verdict rules; Holm m=11 across pilot primaries |
| status | COMPLETED |
| preregistered_utc | 2026-11-11 (research/academic/pilot/PILOT_PREREG.md @474da11) |
| result_summary | night +8.66 [+4.75, +12.56] bp; day +3.84 [-1.69, +8.99]; night-day +4.81 [-1.78, +11.97]; p=0.0772 Holm=0.5404 |
| verdict | INCONCLUSIVE (development data) |

## A71. AP-H15b  (AP-ON, model -)

| Field | Value |
|---|---|
| hypothesis | Cliff, Cooper & Gulen 2008: first hour 09:30->10:30 declines |
| data_required | Databento GLBX.MDP3 ohlcv-1m NQ full Globex 2017-04-03..2021-12-31 (held, explored DEV; roll weeks excluded) |
| data_status | AVAILABLE ($0) |
| splits | DEV only (R1 development evidence); no VAL, no holdout |
| primary_metric | mean < 0 |
| controls | - |
| gates | PILOT_PREREG §6 verdict rules; Holm m=11 across pilot primaries |
| status | COMPLETED |
| preregistered_utc | 2026-11-11 (research/academic/pilot/PILOT_PREREG.md @474da11) |
| result_summary | first hour +2.29 [-0.89, +5.31] bp (opposite sign); p=0.9272 Holm=1.0000 |
| verdict | NEGATIVE (development data) |

## A72. AP-H16a  (AP-OD, model -)

| Field | Value |
|---|---|
| hypothesis | Boyarchenko, Larsen & Whelan 2023: 02:00->03:00 ET return > 0 |
| data_required | Databento GLBX.MDP3 ohlcv-1m NQ full Globex 2017-04-03..2021-12-31 (held, explored DEV; roll weeks excluded) |
| data_status | AVAILABLE ($0) |
| splits | DEV only (R1 development evidence); no VAL, no holdout |
| primary_metric | mean bp > 0 |
| controls | paper sample overlaps 2017-2020 |
| gates | PILOT_PREREG §6 verdict rules; Holm m=11 across pilot primaries |
| status | COMPLETED |
| preregistered_utc | 2026-11-11 (research/academic/pilot/PILOT_PREREG.md @474da11) |
| result_summary | +0.89 [-0.14, +2.03] bp (paper 1.48); gross +0.74 pts vs base cost 0.725; net stress -0.56; p=0.0548 Holm=0.4384 |
| verdict | INCONCLUSIVE (development data) |

## A73. AP-H16b  (AP-OD, model -)

| Field | Value |
|---|---|
| hypothesis | Same hour after a down vs up regular session (order-imbalance proxy) |
| data_required | Databento GLBX.MDP3 ohlcv-1m NQ full Globex 2017-04-03..2021-12-31 (held, explored DEV; roll weeks excluded) |
| data_status | AVAILABLE ($0) |
| splits | DEV only (R1 development evidence); no VAL, no holdout |
| primary_metric | difference bp > 0 |
| controls | - |
| gates | PILOT_PREREG §6 verdict rules; Holm m=11 across pilot primaries |
| status | COMPLETED |
| preregistered_utc | 2026-11-11 (research/academic/pilot/PILOT_PREREG.md @474da11) |
| result_summary | diff +0.92 [-1.57, +3.28] bp; p=0.2294 Holm=1.0000 |
| verdict | INCONCLUSIVE (development data) |

## A74. AP-H20  (AP-VM, model -)

| Field | Value |
|---|---|
| hypothesis | Moreira & Muir 2017: monthly weight ~ 1/previous-month RV at buy-and-hold vol |
| data_required | Databento GLBX.MDP3 ohlcv-1m NQ full Globex 2017-04-03..2021-12-31 (held, explored DEV; roll weeks excluded) |
| data_status | AVAILABLE ($0) |
| splits | DEV only (R1 development evidence); no VAL, no holdout |
| primary_metric | Sharpe gain > 0 |
| controls | sensitivity 1/vol |
| gates | PILOT_PREREG §6 verdict rules; Holm m=11 across pilot primaries |
| status | COMPLETED |
| preregistered_utc | 2026-11-11 (research/academic/pilot/PILOT_PREREG.md @474da11) |
| result_summary | 52 months; Sharpe 1.02 vs 1.86; gain CI [-1.39, -0.30]; maxDD -0.130 vs -0.114; 1/vol gain -0.42; p=0.9992 Holm=1.0000 |
| verdict | NEGATIVE (development data) |

## A75. AP-H23  (AP-VF, model -)

| Field | Value |
|---|---|
| hypothesis | ABDL 2003: AR(5) on fractionally differenced log RV (30-min returns) vs GARCH(1,1), RiskMetrics, VAR-ABS |
| data_required | Databento GLBX.MDP3 ohlcv-1m NQ full Globex 2017-04-03..2021-12-31 (held, explored DEV; roll weeks excluded) |
| data_status | AVAILABLE ($0) |
| splits | DEV only (R1 development evidence); no VAL, no holdout |
| primary_metric | QLIKE DM vs GARCH |
| controls | d=0.401 sensitivity |
| gates | PILOT_PREREG §6 verdict rules; Holm m=11 across pilot primaries |
| status | COMPLETED |
| preregistered_utc | 2026-11-11 (research/academic/pilot/PILOT_PREREG.md @474da11) |
| result_summary | OOS 2020-2021 n=403; QLIKE 0.220 vs GARCH 0.283 (DM t=3.68); MZ R2 0.57 vs 0.50; d_hat 0.535; p=0.0001 Holm=0.0013 |
| verdict | SUPPORTED IN DEVELOPMENT DATA (not validated) |

## A76. C1-S1  (COND-EX1, model -)

| Field | Value |
|---|---|
| hypothesis | EX1 S1: 4 mechanism-first prespecified conditions (relvol30, release_0830, gap, prev_eff) |
| data_required | Databento GLBX.MDP3 NQ.c.0 ohlcv-1m CME DEV 2017-04..2021-12 (held; EX1 trades regenerated exactly) |
| data_status | AVAILABLE ($0) |
| splits | DEV only (development evidence); VAL not accessed |
| primary_metric | net pts/trade cond minus not-cond, session block bootstrap |
| controls | no-trade; unconditional; matched-frequency shift; Mon/Tue and prev-up filters |
| gates | C1_SPEC §5 (family Holm m=52 + robustness + falsification) |
| status | COMPLETED |
| preregistered_utc | 2026-11-12 (research/conditional/C1_SPEC.md @fccb4f1) |
| result_summary | C1-S1-a: diff -8.59 pts [-17.0,+0.2] Holm52 1.00; C1-S1-b: diff +0.09 pts [-12.8,+13.0] Holm52 1.00; C1-S1-c: diff +3.59 pts [-4.5,+11.5] Holm52 1.00; C1-S1-d: diff -10.72 pts [-19.9,-1.8] Holm52 1.00 |
| verdict | NOT_SUPPORTED (all 4); DEVELOPMENT ONLY |

## A77. C1-S2  (COND-EX1, model -)

| Field | Value |
|---|---|
| hypothesis | EX1 S2: 4 mechanism-first prespecified conditions (opex_week, or_drive, release_0830, relvol30) |
| data_required | Databento GLBX.MDP3 NQ.c.0 ohlcv-1m CME DEV 2017-04..2021-12 (held; EX1 trades regenerated exactly) |
| data_status | AVAILABLE ($0) |
| splits | DEV only (development evidence); VAL not accessed |
| primary_metric | net pts/trade cond minus not-cond, session block bootstrap |
| controls | no-trade; unconditional; matched-frequency shift; Mon/Tue and prev-up filters |
| gates | C1_SPEC §5 (family Holm m=52 + robustness + falsification) |
| status | COMPLETED |
| preregistered_utc | 2026-11-12 (research/conditional/C1_SPEC.md @fccb4f1) |
| result_summary | C1-S2-a: diff -2.27 pts [-6.9,+2.4] Holm52 1.00; C1-S2-b: diff -4.18 pts [-8.3,-0.1] Holm52 1.00; C1-S2-c: diff -2.78 pts [-10.5,+4.4] Holm52 1.00; C1-S2-d: diff +0.13 pts [-4.4,+4.7] Holm52 1.00 |
| verdict | NOT_SUPPORTED (all 4); DEVELOPMENT ONLY |

## A78. C1-S3  (COND-EX1, model -)

| Field | Value |
|---|---|
| hypothesis | EX1 S3: 4 mechanism-first prespecified conditions (on_range, eff30, any_release, va_width) |
| data_required | Databento GLBX.MDP3 NQ.c.0 ohlcv-1m CME DEV 2017-04..2021-12 (held; EX1 trades regenerated exactly) |
| data_status | AVAILABLE ($0) |
| splits | DEV only (development evidence); VAL not accessed |
| primary_metric | net pts/trade cond minus not-cond, session block bootstrap |
| controls | no-trade; unconditional; matched-frequency shift; Mon/Tue and prev-up filters |
| gates | C1_SPEC §5 (family Holm m=52 + robustness + falsification) |
| status | COMPLETED |
| preregistered_utc | 2026-11-12 (research/conditional/C1_SPEC.md @fccb4f1) |
| result_summary | C1-S3-a: diff +1.54 pts [-2.7,+5.7] Holm52 1.00; C1-S3-b: diff +1.08 pts [-3.1,+5.1] Holm52 1.00; C1-S3-c: diff -4.33 pts [-9.3,+1.0] Holm52 1.00; C1-S3-d: diff +0.30 pts [-3.7,+4.3] Holm52 1.00 |
| verdict | NOT_SUPPORTED (all 4); DEVELOPMENT ONLY |

## A79. C1-S4  (COND-EX1, model -)

| Field | Value |
|---|---|
| hypothesis | EX1 S4: 4 mechanism-first prespecified conditions (release_0830, on_range, fb5, vol_exp) |
| data_required | Databento GLBX.MDP3 NQ.c.0 ohlcv-1m CME DEV 2017-04..2021-12 (held; EX1 trades regenerated exactly) |
| data_status | AVAILABLE ($0) |
| splits | DEV only (development evidence); VAL not accessed |
| primary_metric | net pts/trade cond minus not-cond, session block bootstrap |
| controls | no-trade; unconditional; matched-frequency shift; Mon/Tue and prev-up filters |
| gates | C1_SPEC §5 (family Holm m=52 + robustness + falsification) |
| status | COMPLETED |
| preregistered_utc | 2026-11-12 (research/conditional/C1_SPEC.md @fccb4f1) |
| result_summary | C1-S4-a: diff -1.23 pts [-12.7,+10.5] Holm52 1.00; C1-S4-b: diff +3.76 pts [-5.3,+13.2] Holm52 1.00; C1-S4-c: diff -5.30 pts [-13.6,+2.9] Holm52 1.00; C1-S4-d: diff -0.75 pts [-10.4,+9.4] Holm52 1.00 |
| verdict | NOT_SUPPORTED (all 4); DEVELOPMENT ONLY |

## A80. C1-EXPL  (COND-EX1, model -)

| Field | Value |
|---|---|
| hypothesis | EX1 exploratory scan: 53/53/53/42 feature-tercile candidates per strategy on 2017-2019, BH top<=3 checked 2020-2021 |
| data_required | Databento GLBX.MDP3 NQ.c.0 ohlcv-1m CME DEV 2017-04..2021-12 (held; EX1 trades regenerated exactly) |
| data_status | AVAILABLE ($0) |
| splits | discovery 2017-2019; DEV_CHRONO_CHECK 2020-2021 |
| primary_metric | BH q<0.10 |
| controls | as C1 |
| gates | capped at OBSERVED_CORRELATION |
| status | COMPLETED |
| preregistered_utc | 2026-11-12 (research/conditional/C1_SPEC.md @fccb4f1) |
| result_summary | only S4 had q<0.10 (rv20:high +11.85, fb5:low +10.33; 92%/83% of P&L from 2018); 2020-2021: rv20:high -6.68 [-20.4,+8.0], fb5:low +2.71 [-11.1,+16.6] |
| verdict | NOT_SUPPORTED; retained in out/c1_exploratory_log.json |

## A81. C2  (COND-FB-CME, model -)

| Field | Value |
|---|---|
| hypothesis | Model B BV2-VA on CME: R0 reproduction + 5 prespecified auction-theory conditions |
| data_required | CME DEV 2017-2021 + guarded LSE DEV slice |
| data_status | AVAILABLE ($0) |
| splits | DEV only |
| primary_metric | as C2_SPEC |
| controls | as C2_SPEC |
| gates | C2_SPEC |
| status | STOPPED: implementation defect (C2_DEFECT_2026-11-12.md) |
| preregistered_utc | 2026-11-12 (research/conditional/C2_SPEC.md @fccb4f1) |
| result_summary | run raised KeyError before writing any output; no C2 statistic viewed |
| verdict | AWAITING OWNER APPROVAL of minimal fix |

## A82. C2-RUN  (COND-FB-CME, model -)

| Field | Value |
|---|---|
| hypothesis | Model B BV2-VA-4R on CME: R0 reproduction + 5 prespecified auction-theory conditions (after approved fix 51f47fa) |
| data_required | CME NQ ohlcv-1m DEV 2017-2021 + guarded LSE DEV slice (held) |
| data_status | AVAILABLE ($0) |
| splits | DEV only (development evidence); VAL not independent for FB |
| primary_metric | net pts/trade cond minus not-cond, session block bootstrap |
| controls | no-trade; unconditional; matched-frequency shift; Mon/Tue and prev-up filters |
| gates | C2_SPEC (family Holm m=19 + robustness + falsification) |
| status | COMPLETED |
| preregistered_utc | 2026-11-12 (C2_SPEC.md @fccb4f1; fix @51f47fa) |
| result_summary | R0: LSE reproduction exact (4R n=1234 -0.0846R; VW -0.1063R); CME 4R n=1267 -0.083R, 1027 common trades median /dR/ 0, 99.5% same sign; C2-a: diff +1.80 pts [-0.64,+4.41] Holm19 1.00 NOT_SUPPORTED; C2-b: diff +2.51 pts [+0.21,+4.77] Holm19 0.35 PLAUSIBLE_MECHANISM; C2-c: diff +0.59 pts [-1.80,+3.00] Holm19 1.00 NOT_SUPPORTED; C2-d: diff -1.89 pts [-5.72,+1.70] Holm19 1.00 NOT_SUPPORTED; C2-e: diff -0.72 pts [-3.14,+1.78] Holm19 1.00 NOT_SUPPORTED; exploratory: 45 candidates, none BH q<0.10 |
| verdict | C2-b PLAUSIBLE_MECHANISM (not economic: +0.50 pts, stress -0.08); others NOT_SUPPORTED; DEVELOPMENT ONLY |

## A83. S1-TAIL  (COND-EX1, model -)

| Field | Value |
|---|---|
| hypothesis | S1 exceptional-winner investigation: matched neighbours vs stratified random anchors; four groups; move predictability; decomposition; baselines |
| data_required | CME NQ ohlcv-1m DEV 2017-2021 (held) |
| data_status | AVAILABLE ($0) |
| splits | DEV only (exploratory/descriptive) |
| primary_metric | neighbours' scaled mean & tail rate vs stratified random anchors (Holm m=2) |
| controls | stratified & unstratified random anchors; largest losers; median trades; baselines B0-B4 |
| gates | ceiling OBSERVED_CORRELATION / PLAUSIBLE_MECHANISM |
| status | COMPLETED |
| preregistered_utc | 2026-11-12 (S1_TAIL design @51f47fa + amendments 1-3 @b8d5e72) |
| result_summary | neighbours +0.022 scaled (p 0.24), tail 0.5% (p 0.97): winners not recognisable; S1 = convex capture (>=2 sigma mornings 5.9%: +2,849 pts vs -2,332 other); move size predicted by vol_exp/or_width/relvol30//gap/ (rho 0.15-0.31, Holm 0.032); or_drive direction rho +0.10 Holm 0.013; B1 opening-drive +5.0 pts/morning (t 1.8) |
| verdict | winner recognisability NOT SUPPORTED; move-size clustering PLAUSIBLE_MECHANISM; opening-drive direction PLAUSIBLE (weak); DEVELOPMENT ONLY |

## A84. MMF-2010-16  (MMF, model -)

| Field | Value |
|---|---|
| hypothesis | Opening/prior-session features (vol_exp, or_width, relvol30, gap) improve H23/EWMA forecasts of NQ move magnitude (T1-T4) |
| data_required | Databento NQ.FUT ohlcv-1m 2010-06-06..2017-01-01 (joint purchase) |
| data_status | PURCHASED ($9.0704 quoted) |
| splits | independent 2010-2016 (walk-forward OOS 2012-11-01..2016-12-30, n=875) |
| primary_metric | QLIKE (T1-T3), Brier (T4); DM-HAC + block bootstrap |
| controls | M0,M1,M1b,M2,M3,HAR |
| gates | Holm m=8; >=5% gain; MZ slope 0.8-1.2; >=3/4 years |
| status | COMPLETED |
| preregistered_utc | 2026-11-12 (MMF_PROPOSAL v1.0 + MMF_AMENDMENT_1, freeze c9786c6; integrity amendment 63c98d3) |
| result_summary | T2 M4vsM3 +13.3% [8.6,17.2] Holm<1e-4, M5vsM2 +40.7% Holm 0.0004; T3 M4vsM3 +9.0% Holm 0.002, M5vsM2 +23.9% Holm 0.003 (2013 weak, 3/4 years); T1 features -17..-23% (fail); T4 +1.7/+5.1% Holm 0.24-0.27; H23 replication 6/6 |
| verdict | GO_TO_UTILITY_EXPERIMENT (T2,T3; magnitude only, not direction); utility design requires owner approval |

## A85. MR2-2010-16  (M-R2, model -)

| Field | Value |
|---|---|
| hypothesis | M-R2 v1.1 layered next-day direction models (M1 vs M0, M2 vs M1, M3 vs M2) |
| data_required | same joint purchase (hourly aggregated from 1m) |
| data_status | PURCHASED (shared) |
| splits | independent 2010-2016 (forecast days 2013-02-27..2016-12-29, n=903) |
| primary_metric | Brier gain, block bootstrap |
| controls | M0 base rate; no-trade |
| gates | Holm m=3 then candidate rules |
| status | COMPLETED |
| preregistered_utc | 2026-11-12 (MR2_PREREG + amendments 1-2, freeze c9786c6) |
| result_summary | H1 -0.0010 Holm 1.0; H2 -0.0021 Holm 1.0; H3 -0.0044 Holm 1.0; base rate best every year; 107 buffer-forced sessions disclosed (STOP holds on non-forced days) |
| verdict | STOP |

## A86. VE-R1-OPT  (VOL-EDGE, model -)

| Field | Value |
|---|---|
| hypothesis | 10:00 same-day-expiry ATM options (QQQ primary, NQ cross-check): H-V1 MMF encompasses implied variance for 10:00-16:00 RV; H-V2 MMF-conditioned defined-risk short-vol rule beats unconditional, EWMA and matched-frequency selection net of spreads |
| data_required | OPRA cbbo-1m+definition (2013-04+) or GLBX NQ.OPT bbo-1m+definition (2010-06+); Stage 0 ~$1-3 |
| data_status | NOT PURCHASED / $0 design |
| splits | Stage 0 outcome-blind on 2012-11..2016 Fridays; Stage 1 DEV + VAL (unlock) |
| primary_metric | Stage 0: availability, round-trip cost/premium, model-based break-even |
| controls | unconditional, EWMA, rv20, matched-frequency random |
| gates | Stage 0: >=150 days, cost<=6% premium, edge>=1.5x cost |
| status | DESIGNED (feasibility; not run) |
| preregistered_utc | — |
| result_summary | design only; no outcome computed |
| verdict | RECOMMENDED NEXT (Stage 0 only; awaiting approval) |

## A87. VE-R2-XS  (VOL-EDGE, model -)

| Field | Value |
|---|---|
| hypothesis | Information intensity G=sigma_hat/(OR half-width): S1 net R rises with G and S3 net R falls with G (sign-coherent joint test) |
| data_required | held 2010-2016 grid + frozen MMF forecasts ($0) |
| data_status | NOT PURCHASED / $0 design |
| splits | 2012-11..2016 (strategy outcomes unseen); DEV development only; VAL confirmation |
| primary_metric | combined rank-correlation z |
| controls | EWMA, rv20, matched-frequency, circular shift |
| gates | Holm within route |
| status | DESIGNED (feasibility; not run) |
| preregistered_utc | — |
| result_summary | design only; no outcome computed |
| verdict | DEFERRED (low prior; MDE rho 0.056; economic power 0.12-0.39) |

## A88. VE-R3-S1G  (VOL-EDGE, model -)

| Field | Value |
|---|---|
| hypothesis | S1 net R per eligible morning increases with G; fixed trailing-median gate raises net R/morning |
| data_required | $0 |
| data_status | NOT PURCHASED / $0 design |
| splits | as VE-R2 |
| primary_metric | net R per morning |
| controls | as VE-R2 |
| gates | - |
| status | DESIGNED (feasibility; not run) |
| preregistered_utc | — |
| result_summary | design only; no outcome computed |
| verdict | NO-GO (power 0.12 at 0.05R; contrary DEV evidence EX1 H2; subsumed by VE-R2) |

## A89. VE-SEL  (VOL-EDGE, model -)

| Field | Value |
|---|---|
| hypothesis | Forecast-conditioned strategy selector |
| data_required | - |
| data_status | NOT PURCHASED / $0 design |
| splits | - |
| primary_metric | - |
| controls | - |
| gates | - |
| status | DESIGNED (feasibility; not run) |
| preregistered_utc | — |
| result_summary | design only; no outcome computed |
| verdict | NOT PROPOSED (insufficient evidence: no component edge; EX1 selector failed) |

## A90. VE-R1-S0  (VOL-EDGE, model -)

| Field | Value |
|---|---|
| hypothesis | Outcome-blind necessity screen: if MMF's predictive distribution were exact, would a 10:01 QQQ same-day-expiry rule (defined-risk iron fly / long straddle, closed 15:55) have a cost-robust edge detectable on 169 dates, beyond unconditional VRP and beyond EWMA? |
| data_required | OPRA QQQ cbbo-1m 09:58-10:03 ET, 7,844 contracts on 169 dates (quote $0.0229; cap $0.10) |
| data_status | NOT PURCHASED (awaiting approval) |
| splits | 2013-04..2016-12 (MMF OOS window); no outcomes |
| primary_metric | believer upper bound z_UB, z_incremental |
| controls | always-sell, always-buy, EWMA-driven rule |
| gates | G1 usable>=101; G2 z_UB>=2.487; G3 UB_stress>0; G4 z_inc>=2.487; G5 UB_MMF>UB_EWMA |
| status | FROZEN (no data) |
| preregistered_utc | 2026-11-12 (research/volatility_edge/stage0/STAGE0_SPEC.md v1.0) |
| result_summary | not run |
| verdict | — |

## A91. VE-R1-S0-RUN  (VOL-EDGE, model -)

| Field | Value |
|---|---|
| hypothesis | Stage 0 outcome-blind options feasibility screen (as VE-R1-S0, Amendment 1) |
| data_required | OPRA QQQ cbbo-1m 09:58-10:03 ET, 169 dates |
| data_status | PURCHASED (re-quote $0.0229; 168/169 downloaded, 1 HTTP 502 not retried) |
| splits | 2013-04..2016-12; no outcomes |
| primary_metric | favourable-scenario feasibility z |
| controls | always-IFLY, always-LSTR, EWMA driver; scenarios SB-SD; exit 1-3x |
| gates | G1-G5 |
| status | COMPLETED |
| preregistered_utc | 2026-11-12 (STAGE0_SPEC v1.0 + AMENDMENT_1) |
| result_summary | usable 107/169; corr(log IV, log MMF) 0.83; IFLY round trip 25% of credit; favourable z 0.53 (stress 0.38, exit3x 0.19, half-info 0.10); always-trade rules negative; EWMA estimate > MMF |
| verdict | NO-GO (G2, G4, G5 fail); Route 1 closed without Stage 1 |

## A92. H-FOMC-IND  (EVENT-FOMC, model -)

| Field | Value |
|---|---|
| hypothesis | Pre-FOMC drift (Lucca-Moench): mean net log return 13:45 prior trading day -> 13:45 statement day > 0 on NQ (volume-leading non-expiring outright), 53 scheduled meetings 2010-06..2016-12 |
| data_required | NQ.FUT 1m 2010-2016 (held) + MR2 calendar (held) |
| data_status | HELD ($0) |
| splits | 2010-2016 first independent test (DEV spent: AP-H08a); VAL/holdout only by later owner unlock |
| primary_metric | mean net bp per event, session bootstrap |
| controls | non-FOMC same window; NFP/CPI placebo; matched random days; intraday 09:30-13:45 variant |
| gates | p<0.05 & >=25bp & >=4/7 years & leave-two-out>0 & stress>0; NOT_ECONOMIC if upper bound <15bp |
| status | PROPOSED (design approval pending) |
| preregistered_utc | — |
| result_summary | design only; no outcome computed |
| verdict | RANK 1 of reset shortlist; power 0.95 @49bp, 0.51 @25bp |

## A93. H-LETF-DOSE  (LIQ-DEMAND, model -)

| Field | Value |
|---|---|
| hypothesis | Last-30-min continuation proportional to leveraged-ETF rebalancing demand sum L(L-1)*AUM*r_day relative to NQ liquidity (dose-response) |
| data_required | LETF AUM history (NOT held; availability/licensing unverified) |
| data_status | NOT HELD |
| splits | 2010-16 underpowered (small AUM); decisive years are DEV (seen) or protected |
| primary_metric | dose-response slope |
| controls | return-only signal (S2/H02a family) |
| gates | - |
| status | DEFERRED |
| preregistered_utc | — |
| result_summary | design only; no outcome computed |
| verdict | Not testable decisively now |

## A94. H-FOMC-IND-v1  (EVENT-FOMC, model -)

| Field | Value |
|---|---|
| hypothesis | Pre-FOMC drift: long NQ (frozen contract rule) from T-15min prev trading day to T-15min statement day, 53 scheduled meetings 2010-06..2016-12; H0 mean net <= 0 |
| data_required | held NQ.FUT 1m 2010-2016 + Fed historical pages (cached) |
| data_status | HELD ($0) |
| splits | 2010-2016: not used for this hypothesis; NOT untouched (MMF, M-R2, audits used it) |
| primary_metric | mean net bp; p=max(iid t, NW lag2) |
| controls | non-FOMC same-rule windows; random sets; NFP/CPI 08:15 placebo; secondary intraday 09:31->exit (Holm m=2) |
| gates | SUPPORTED: p<.05 & >=25bp & >=4/7 yrs & leave-two-out>0 & stress>0; NEGATIVE mean<=0; NOT_ECONOMIC UB<15; PUBLISHED_SIZE_EXCLUDED UB<49 |
| status | FROZEN (not executed; awaiting run approval) |
| preregistered_utc | 2026-11-15 (research/event_fomc/FOMC_SPEC.md v1.0) |
| result_summary | power (frozen rule, t4 hetero): SUPPORTED 0.90 @49bp, 0.39 @25bp, size 0.02-0.04; INCONCLUSIVE <=0.10 |
| verdict | — |

## A95. H-FOMC-IND-v1.1  (EVENT-FOMC, model -)

| Field | Value |
|---|---|
| hypothesis | As H-FOMC-IND-v1 (unchanged primary hypothesis); Amendment 1: official release times (24 OFFICIAL_PAGE, 29 by official rule/schedule), uniform exit = T-15min, 24h windows; PUBLISHED_SIZE_EXCLUDED on the gross bound |
| data_required | held ($0) |
| data_status | HELD ($0) |
| splits | as v1 |
| primary_metric | as v1 |
| controls | as v1 + descriptive sensitivity (excl. 9 v1.0-unverified; v1.0 windows; official-page-only) |
| gates | as v1; PSE uses gross upper bound < 49bp |
| status | FROZEN v1.1 (not executed; awaiting run approval) |
| preregistered_utc | 2026-11-15 (FOMC_AMENDMENT_1.md) |
| result_summary | bars stamped at open (verified); PSE calibration 4.1-4.6% (6.1% under strong year clustering); NOT_ECONOMIC unreachable |
| verdict | — |

## A96. H-FOMC-IND-v1.1-RUN  (EVENT-FOMC, model -)

| Field | Value |
|---|---|
| hypothesis | Pre-FOMC drift, NQ, 53 scheduled meetings 2010-06..2016-12, 24h windows ending T-15min (frozen v1.1) |
| data_required | held NQ.FUT 1m 2010-2016 |
| data_status | HELD ($0) |
| splits | 2010-2016 first independent test for this hypothesis |
| primary_metric | mean net bp |
| controls | non-FOMC windows; random sets; NFP/CPI placebo; intraday variant |
| gates | frozen v1.1 |
| status | COMPLETED |
| preregistered_utc | 2026-11-15 (v1.1, commit 09e9ccc) |
| result_summary | mean net -8.4bp (gross -6.1, stress -10.3), SE 9.6-10.2, p 0.81, 95% UB net +8.7 / gross +11.1; 2/7 years positive; leave-two-out -15.1; excess vs non-FOMC -12.4; intraday -15.6; placebo +3.7 |
| verdict | NEGATIVE (published 49bp and >=15bp net excluded); hypothesis closed; no validation |

## A97. H-REB-1  (FLOW-REBAL, model -)

| Field | Value |
|---|---|
| hypothesis | Calendar 60/40 stock-bond rebalancing signal at month-end predicts lower (higher) NQ returns after equity out(under)performance |
| data_required | NQ held; SPX + 10y returns (FRED free, to verify, or ES/ZN daily ~$0.04) |
| data_status | PARTIAL (no purchase) |
| splits | 2010-2021 lies inside the published 1997-2023 sample (in-sample replication only); post-sample = protected 2024-2026 |
| primary_metric | slope of month-end NQ return on standardised Calendar signal |
| controls | placebo dates, bond leg, equity-only reversal, day-of-month, quarter-end |
| gates | - |
| status | DESIGNED (feasibility only; not frozen) |
| preregistered_utc | — |
| result_summary | power 0.43-0.64 at published 17bp (full transmission), 0.2-0.4 attenuated; MDE 25-29bp |
| verdict | NO-GO now: not independent of publication, underpowered; monitor until ~5y post-publication data or observed flow data |

## A98. XI-PSP-SMT  (CROSS-INDEX, model -)

| Field | Value |
|---|---|
| hypothesis | Hourly NQ/ES divergence: PSP (opposite candle colours) and SMT (one index strictly breaks previous-hour extreme, other protects); combined aligned PSP->SMT predicts beta-hedged relative strength (primary, RTH, H=1h) |
| data_required | LSE free SP500 + NASDAQ100 1m 2017-04..2021-12 (not downloaded; ~1.65M rows each); CME ES 2010-2016 ~$8.52 for confirmation |
| data_status | NOT HELD (free source verified by metadata) |
| splits | 2017-04..2021-12 first test (cross-index unseen); confirmation 2010-2016 (paid ES) or protected 2022+ |
| primary_metric | mean beta-hedged relative return, day-clustered |
| controls | matched random hours; time-shifted ES placebo; NQ-only previous-hour sweep; magnitude-matched spread move; role reversal |
| gates | - |
| status | DESIGNED (Stage 0 proposed; awaiting approval) |
| preregistered_utc | — |
| result_summary | no outcome computed; break-even IC ~0.2 at 1h relative after ~3bp costs |
| verdict | GO for outcome-blind Stage 0 only (free data download needs approval); NO-GO for trading interpretation |

## A99. XI-PSP-SMT-S0  (CROSS-INDEX, model -)

| Field | Value |
|---|---|
| hypothesis | Stage 0 structural audit for H-XI-1 (combined aligned PSP->SMT, 1h beta-hedged relative strength) |
| data_required | LSE free NASDAQ100 + SP500 1m 2017-04..2021-12 |
| data_status | HELD (ES downloaded free; NQ re-used) |
| splits | 2017-2021 first test; no protected data |
| primary_metric | structural only |
| controls | - |
| gates | power rule: MDE(ICC .1) <= 3bp |
| status | COMPLETED (Stage 0); Stage 1 FROZEN, not run |
| preregistered_utc | 2026-11-16 (XI_STAGE1_SPEC.md v1.0) |
| result_summary | LSE unadjusted, rolls at session open Mon-Wed of expiry week (NQ verified vs CME); ES roll minute unverifiable -> expiry weeks excluded; 239 primary events/208 days; corr 0.90; MDE 2.3bp vs 3bp break-even |
| verdict | PASS (req 5 with mitigation); awaiting Stage 1 approval |

## A100. H-XI-1-RUN  (CROSS-INDEX, model -)

| Field | Value |
|---|---|
| hypothesis | Combined aligned PSP->SMT (consecutive valid RTH hours, same strong index) predicts next-hour beta-hedged relative strength |
| data_required | LSE free NQ+ES 1m 2017-04..2021-12 |
| data_status | HELD ($0) |
| splits | 2017-2021 first cross-index test |
| primary_metric | mean R_rel bp, day bootstrap |
| controls | magnitude-matched (S5), random hours, time-shifted ES placebo, role reversal, NQ-only sweep |
| gates | frozen XI_STAGE1_SPEC v1.0 |
| status | COMPLETED (runner v2 after S5 defect) |
| preregistered_utc | 2026-11-16 (XI_STAGE1_SPEC.md v1.0) |
| result_summary | primary +0.46bp [-0.79,+1.74], p 0.24, UB +1.53 < 3bp cost; S2 SMT-alone +0.71bp Holm 0.032 (UB 1.18, not economic); S5 combined-minus-control +0.01; placebos ~0 |
| verdict | COST_EXCLUDED (primary); combined pattern adds nothing beyond relative-move control; no economic edge |

## A101. TPI-R1  (TPI, model -)

| Field | Value |
|---|---|
| hypothesis | Round-number asymmetry: crossing a 100-pt NQ multiple -> continuation; touch without crossing -> reversal; each vs matched placebo levels (Osler stop/take-profit clustering) |
| data_required | held CME NQ.FUT 1m 2010-2016 (independent) + DEV 2017-2021 |
| data_status | HELD ($0) |
| splits | 2010-2016 unseen for level-event hypotheses; DEV explored; 2022+ protected |
| primary_metric | cross-minus-placebo 30-min continuation |
| controls | placebo non-round levels matched on distance/vol/time |
| gates | - |
| status | DESIGNED (Stage 0 proposed, outcome-blind) |
| preregistered_utc | — |
| result_summary | no outcome computed; MDE ~3-4bp vs costs ~2-4bp |
| verdict | CONDITIONAL GO for design-only Stage 0 |

## A102. TPI-A-D-F  (TPI, model -)

| Field | Value |
|---|---|
| hypothesis | Failed breakouts/breakdowns, trapped-reversal continuation, pullbacks, regime interaction |
| data_required | - |
| data_status | - |
| splits | - |
| primary_metric | - |
| controls | - |
| gates | - |
| status | NOT PROPOSED |
| preregistered_utc | — |
| result_summary | same mechanisms as rejected Model A/B, AV2, BV2, ONZ, SDZ, S1/S2, H-XI-1, E-ECON-0 |
| verdict | NO-GO (repackaging) |

## A103. TPI-R1-S0  (TPI, model -)

| Field | Value |
|---|---|
| hypothesis | Stage 0 outcome-blind feasibility for H-R1 (100-pt NQ futures levels: crossing -> continuation, touch without crossing -> reversal, vs matched placebo levels) |
| data_required | held CME NQ.FUT 1m 2010-2016 calendar front + NQ.c.0 1m 2017-2021 |
| data_status | HELD ($0) |
| splits | 2010-06..2016-12 and 2017-04..2021-12; no protected data; no outcomes |
| primary_metric | (Stage 1, not run) DiD of signed 30-min returns real vs placebo |
| controls | 5 placebo grids/session; strata direction x hour x vol tercile x regime x type |
| gates | outcome-blind counts, contamination, power, cost hurdle |
| status | CLOSED (Stage 0) |
| preregistered_utc | 2026-11-17 |
| result_summary | 3,242 resolved real events (2,477 CROSS / 765 reject), 45% in 2020-21; 2017-21 placebo contaminated (69% of placebo levels <1u from a round level, 60% overlap real events in time) as u grew to ~40 pt vs fixed 100-pt grid; clean 2010-16 MDE ~5 bp vs 2.5 bp cost; economic verdict needs gross >=3.4 bp (cont.) / >=4.9 bp (rev.); mechanism needs paid tick/MBO data |
| verdict | NO-GO for Stage 1 (proposal frozen, not recommended) |

## A104. TPI-FRAMEWORK  (TPI, model -)

| Field | Value |
|---|---|
| hypothesis | Mechanism-first TPI architecture: Layer 1 positioning inference (INFERRED/PROXY), Layer 2 trap detection, Layer 3 forced-exit footprint (T1 existence, T2 specificity, T3 dose-response on trapped volume, T4 localisation), Layer 4 outcome taxonomy (locked) |
| data_required | held CME 1m 2010-2021; held CME mbp-1 (20 full sessions + 587 E1 windows); paid trade-level data for scale (not requested) |
| data_status | HELD ($0) for Stages I-II; scale data NOT HELD |
| splits | 2010-2016 independent price-only; 2017-2021 DEV; 2022+ protected (date guard) |
| primary_metric | (design) footprint vs volatility-scaled placebo and accepted breaches |
| controls | C1 vol-scaled placebo, C2 accepted breaches, C3 path matching, C4 per-unit-move normalisation, C5 within-event baseline |
| gates | Stage I catalogue (outcome-blind) -> II footprint pilot -> III scale decision (paid) -> IV impact -> V monetisation |
| status | DESIGN |
| preregistered_utc | 2026-11-17 |
| result_summary | Coverage count (outcome-blind): 2,692 illustrative PD/ON/OR30 failed breaches 2017-21 (3,822 in 2010-16); only 105 (3.9%) inside held mbp-1 coverage + ~681 BV2-VA events; T1 MDE ~0.24 sd on 105 events |
| verdict | Recommend Stage I only (catalogue, $0, outcome-blind); awaiting authorisation |

## A105. TPI-STAGE-I  (TPI, model -)

| Field | Value |
|---|---|
| hypothesis | Outcome-blind trap-event catalogue: Layers 0-2 + Layer 1 PROXY/INFERRED fields per STAGE_I_DEFINITIONS.md (PD/ON/VA/OR30/SWING/SESSION failed breakouts, failed acceptance, reclaim, fatigue breaks, sweeps, repeated tests, displacement/rapid rejection) |
| data_required | held CME NQ 1m 2010-2016 + 2017-2021; LSE ES 1m 2017-2021; order-flow coverage metadata only |
| data_status | HELD ($0) |
| splits | 2010-06..2016-12 and 2017-04..2021-12; 2022+ refused |
| primary_metric | none (catalogue; no outcome) |
| controls | ACCEPTANCE_HELD / DISPLACEMENT_HELD rows; placebo levels NOT built (not in authorised scope) |
| gates | determinism (rebuild hash identical), real-data causal truncation (0/12,495 mismatches), 16 synthetic tests |
| status | COMPLETED |
| preregistered_utc | 2026-11-17 |
| result_summary | 173,910 rows (72,648 TRAP-role; ~27/session; 76% overlap); 0 duplicates; 681 E1 signals listed as outcome-exposed (8% match catalogue VA failures); 238 primary fixed-level failures with >=5 min order-flow coverage in 73 sessions, all previously exposed; displacement family near noise (67% reject) |
| verdict | Reliable as infrastructure; NOT yet ready for Stage II without (a) pre-declared event set, (b) vol-scaled placebo contamination gate, (c) acceptance that held-data Stage II is exploratory |

## A106. TPI-STAGE-I5  (TPI, model -)

| Field | Value |
|---|---|
| hypothesis | Event taxonomy and control validation: PRIMARY = failed breakouts / failed acceptance at PD/ON/VA/OR30; SECONDARY = reclaims, fatigue breaks; causal episode clustering; vol-scaled placebo levels; VA definition reconciliation |
| data_required | Stage I catalogue (read-only); held CME NQ 1m 2010-2021 |
| data_status | HELD ($0) |
| splits | 2010-06..2016-12 and 2017-04..2021-12; 2022+ refused |
| primary_metric | none (outcome-blind validation) |
| controls | placebo levels source +-{1.5,2.5}u30, >=1u30 from real fixed levels; accepted-breach controls |
| gates | contamination <10% (PASS 7.9%); /SMD/<0.1 (FAIL: pre-breach range, touch history after stratification); >=1000 primary episodes/segment (PASS) |
| status | COMPLETED |
| preregistered_utc | 2026-11-18 |
| result_summary | 17,756 primary rows -> 11,511 primary episodes (6,672/4,839), n_eff ~2,900-5,700/segment; placebo 4,097 rows, contamination 7.9%, imbalanced on approach path/touch history; BV2-VA reproduced 3,311/3,311, disagreement driven by profile (level diff ~0.3u30) and arming/episode logic -> separate families; order-flow-covered 175 primary episodes in 74 sessions (exploratory only) |
| verdict | CONDITIONAL GO for Stage II design only; NO-GO for execution until a frozen matching scheme demonstrates /SMD/<0.1 outcome-blind |

## A107. TPI-STAGE-II-DESIGN  (TPI, model -)

| Field | Value |
|---|---|
| hypothesis | Forced-exit footprint design: T1 existence beyond ordinary-movement model (primary), T2 specificity vs matched placebo/accepted breaks, T3 dose-response on trapped-volume proxy, T4 localisation at a-priori invalidation zones |
| data_required | CME mbp-1 (trades w/ aggressor + top of book) for never-examined full RTH sessions; held covered subset exploratory only |
| data_status | Held order-flow NOT read; confirmatory data NOT HELD (not requested) |
| splits | 2010-2021 price population; 2022+ refused |
| primary_metric | mean log excess exit-direction aggressive volume [t_cross, +60s] vs cross-fitted OMM (not computed) |
| controls | vol-scaled placebo (C-PLC), accepted breaks (C-ACC); frozen exact+caliper matching; Amendment A1 propensity score |
| gates | B1 /SMD/<0.1, B2 var ratio 0.5-2, B3 support>=80%, B4 representativeness, B5 contamination<10%; programme alpha 0.05/73 |
| status | DESIGNED (execution not authorised) |
| preregistered_utc | 2026-11-18 |
| result_summary | Frozen matching support 0.85% (98/11,511); A1 PS: placebo support 96% but pre-breach range SMD -0.27, Kish controls 483; accepted controls balanced but 72% contaminated; covered subset 130 real / 24 placebo / 15 accepted eligible; confirmatory T2a needs ~900-9,700 full sessions |
| verdict | NO-GO for Stage II execution; options: redesign controls (approach-anchored placebos), T1+T3 confirmatory design (~250-650 sessions), or instrument shakedown only |

## A108. AMEV-1-P0  (AMEV, model -)

| Field | Value |
|---|---|
| hypothesis | Phase 0 infrastructure and data audit for Ethereum MEV research |
| data_required | Ethereum RPC/archive, Mempool Dumpster, relay data, BigQuery crypto_ethereum |
| data_status | NONE reachable (allowlist); BigQuery reachable but no credentials |
| splits | - |
| primary_metric | - |
| controls | - |
| gates | - |
| status | COMPLETED (audit) |
| preregistered_utc | 2026-11-19 |
| result_summary | No Ethereum code/data/node; crypto outside Aurum V1 architecture; ~27GB disk precludes archive node; free sources exist but blocked |
| verdict | Owner decision needed to open a data path |

## A109. H-AMEV-A  (AMEV, model -)

| Field | Value |
|---|---|
| hypothesis | Atomic DEX-DEX arbitrage: daily sum of entrant outbid upper bound max(gross - (W_incumbent+eps) - gas,0) exceeds M=0.03 ETH/day |
| data_required | on-chain blocks/txs/logs/traces (V, O windows) |
| data_status | NOT HELD |
| splits | D 2025-06-02..06-15 (dev), V 2025-07-01..07-30, O 2025-09-01..09-30 |
| primary_metric | mean S_day (ETH) |
| controls | stress grid: base fee x1-3, incumbent bid x1-1.25, eps x1-2, latency drop |
| gates | NO-GO if upper bound < M in V; PROCEED if lower bound > M in V and O at alpha_prog=0.05/(K+1), robust to bid x1.10 |
| status | FROZEN (no data) |
| preregistered_utc | 2026-11-19 |
| result_summary | — |
| verdict | — |

## A110. H-AMEV-B  (AMEV, model -)

| Field | Value |
|---|---|
| hypothesis | Back-running of publicly visible (Mempool Dumpster) price-moving swaps: daily entrant outbid upper bound exceeds M=0.03 ETH/day |
| data_required | on-chain data + Mempool Dumpster first-seen times |
| data_status | NOT HELD |
| splits | as H-AMEV-A |
| primary_metric | mean S_day (ETH) |
| controls | as H-AMEV-A |
| gates | as H-AMEV-A; Holm with H-AMEV-A |
| status | FROZEN (no data) |
| preregistered_utc | 2026-11-19 |
| result_summary | — |
| verdict | — |

## A111. H-AMEV-C  (AMEV, model -)

| Field | Value |
|---|---|
| hypothesis | Sandwich economics, historical measurement only: realised incumbent net margin after gas and builder payments; victim shortfall |
| data_required | on-chain data |
| data_status | NOT HELD |
| splits | as H-AMEV-A |
| primary_metric | sum(gross-gas-W)/sum(gross); S_day (information) |
| controls | - |
| gates | descriptive; NO deployment in any circumstance |
| status | FROZEN (no data; measurement only) |
| preregistered_utc | 2026-11-19 |
| result_summary | — |
| verdict | NO-GO for any deployment regardless of result |

## A112. AMEV-1-REV1  (AMEV, model -)

| Field | Value |
|---|---|
| hypothesis | Amendment (pre-outcome) to H-AMEV-A/B: entrant expected daily net E_day = sum p_i*max((1-phi)*R_i - eps_i,0) - M_day vs operating-cost lines; H-AMEV-C dropped from screen |
| data_required | BigQuery crypto_ethereum Q2-Q4 (D, V, O); optional Mempool Dumpster subscription |
| data_status | ACCESS VERIFIED (sandbox, dry runs only; 0.39 TiB total, $0) |
| splits | D 2025-06-02..06-15, V 2025-07-01..07-30, O 2025-09-01..09-30 (post-Pectra, pre-Fusaka; 74/74 days present) |
| primary_metric | mean E_day (ETH and USD) |
| controls | stress: phi, pi_detect, pi_land, p_revert, base fee x1-3, cost line low/base/high |
| gates | NO-GO if upper bound < 0 at optimistic cell (V); PROCEED if lower bound > 0 at realistic cell in V and O at alpha_prog |
| status | FROZEN (no outcome query executed) |
| preregistered_utc | 2026-11-19 |
| result_summary | 0.03 ETH/day placeholder withdrawn; base operating cost ~$17/day (provisional); competition observable only through winners |
| verdict | Awaiting owner approval to execute Q2-Q4 on D |

## A113. AMEV-1-JUNE-D  (AMEV, model -)

| Field | Value |
|---|---|
| hypothesis | Development-window (2025-06-02..06-15) extraction for H-AMEV-A/B: captured arbitrage/back-run reconstruction, builder payments, gas, failed attempts, ETH/USD |
| data_required | BigQuery crypto_ethereum Q2-Q4 (D only) |
| data_status | EXECUTED in sandbox: Q2 517,560 rows; Q3 17,095; Q4 4,032; 66.8 GB notional; GBP 0 |
| splits | D only (V, O sealed) |
| primary_metric | (descriptive, development window) |
| controls | - |
| gates | cap policy per owner approvals |
| status | COMPLETED (development; defect found) |
| preregistered_utc | 2026-11-19 |
| result_summary | Frozen log-only classifier C4 invalid (implausible 391k ETH gross; native ETH/WETH-unwrap flows invisible); observed: 132 builder-paying contracts paid 358 ETH coinbase + 26 ETH priority + 40 ETH gas in 14 days (~25.6 ETH/day to builders); 717 landed reverts (0.34 ETH); top-3 builders 79% of coinbase |
| verdict | Data source complete; extraction insufficient for P&L; classifier v2 + Q2b + validation sample proposed (needs approval); V/O closed |

## A114. MBIL-1  (MBIL, model -)

| Field | Value |
|---|---|
| hypothesis | Market Behaviour Intelligence foundation architecture: seven components, ontology (OBSERVED/PROXY/INFERRED/INTERPRETED), learning loop, journal, governance; built on existing platform and lab components |
| data_required | none (design) |
| data_status | - |
| splits | - |
| primary_metric | - |
| controls | - |
| gates | - |
| status | DESIGN |
| preregistered_utc | 2026-11-19 |
| result_summary | Audit: governed platform (MarketView, dual clock, L0-L3, fingerprints, RegimeEngine with Transition state) and lab (TPI, mr1 PIT replay, 113-row ledger) are disconnected; findings map: 46 rejected specs, 3 dev-only positives, 3 significant-not-economic, 9 inconclusive, 15 blocked/untested |
| verdict | Proposal; MBIL-0 (governance foundations) and MTI-01 recommended first; awaiting authorisation |

## A115. MTI-01  (MBIL-MTI, model -)

| Field | Value |
|---|---|
| hypothesis | Market state transitions (compression->expansion, balanced->directional, stable->unstable, failed transitions) can be defined causally and detected in real time with acceptable delay/false-alarm on held NQ 1m data |
| data_required | held CME NQ 1m 2010-2016, 2017-2021 |
| data_status | HELD ($0) |
| splits | structure only; no outcomes |
| primary_metric | detection delay vs retrospective onset, false-alarm rate, flap rate, failed-transition share (no returns) |
| controls | synthetic regime-switch series with known change points |
| gates | 0 truncation mismatches; synthetic recovery within pre-declared bounds; static no-outcome check |
| status | PROPOSED (design only) |
| preregistered_utc | 2026-11-19 |
| result_summary | — |
| verdict | Awaiting authorisation (depends on MBIL-0 guards and MBIL-1a observation core) |

## A116. MBIL-1-COHERENCE  (MBIL, model -)

| Field | Value |
|---|---|
| hypothesis | Final architecture coherence review of MBIL-1 v1.1 (seven components, MSI vs MTI, canonical state ontology, TPI/BRE/Memory/HDE interfaces, leak barriers, roadmap, SUI-1) |
| data_required | none |
| data_status | - |
| splits | - |
| primary_metric | - |
| controls | - |
| gates | C1-C4 corrections before code |
| status | DESIGN (review) |
| preregistered_utc | 2026-11-19 |
| result_summary | Coherent if: factorised StateVector + projections replaces 3 regime notions; MTI layered on MSI raw/hysteresis signals (existing Transition label is bookkeeping only); single ownership of concepts/records; structural barriers for t0, t2 and outcomes; existing full-sample tercile strata (R1 S0, TPI I.5/II) must be relabelled RETROSPECTIVE before reuse |
| verdict | GO for SUI-1 (State & Transition Observatory) subject to authorisation and canonical-state ADR; NO-GO for full architecture now; MTI-01 not authorised |

## A117. SUI-1  (MBIL-MTI, model -)

| Field | Value |
|---|---|
| hypothesis | State & Transition Observatory incl. MTI-01: canonical vol_change/directionality 30-min state; C->E and B->D transitions (first signal, confirmation, failure, censoring) detectable causally with feasible delay/false-alarm/flap rates |
| data_required | held CME NQ 1m 2010-2016 (NQ.FUT calendar front) + 2017-2021 (NQ.c.0) |
| data_status | HELD ($0) |
| splits | segments A 2010-06..2016-12, B 2017-04..2021-12; no outcomes |
| primary_metric | detection metrics M1-M7 (no returns) |
| controls | synthetic gates SYN-1..SYN-10 |
| gates | SYN all pass; F1-F6 -> FEASIBLE / PARTIAL / NOT_FEASIBLE |
| status | PREREGISTERED (proposed; not implemented) |
| preregistered_utc | 2026-11-19 |
| result_summary | — |
| verdict | Awaiting owner approval of ADR-MBIL-001, preregistration and checklist A1-A4; then D1 (synthetic) and D2 (real data) |


# R1 Stage 1: Frozen Experiment Proposal (NOT RECOMMENDED; Stage 0 verdict NO-GO; 2026-11-17)

This is a record of exactly what Stage 1 would run if the owner authorized it despite the Stage 0 NO-GO
(`R1_STAGE0_REPORT.md`). Nothing here has been run. No forward return has been computed.

## Hypothesis (H-R1)

For NQ futures, at 100-point multiples of the futures price, compared with matched non-round placebo levels:
* crossings are followed by more continuation;
* rejections (touch without crossing) are followed by more reversal.

## Data

| | |
|---|---|
| Held, $0 | CME NQ.FUT 1m 2010-06 → 2016-12 (calendar front) and CME NQ.c.0 1m 2017-04 → 2021-12 |
| Hashes | In `FREEZE_RECORD_R1_STAGE0.json` |
| Protected | Nothing from 2022 onward |
| Purchases | None |
| Optional, NOT requested | Tick trades with aggressor flag or MBO for the mechanism (§10 of the report). Requires separate quote and approval |

## Events

`r1_events.py` exactly as frozen, applied to the sessions defined in `r1_stage0.py`:
* RTH;
* sessions with ≥ 380 bars;
* one contract per session;
* u = median 30-minute RTH range over the 20 prior sessions;
* A = 1.0u, D = 0.5u, T = 60 min, completion by 15:29.

The placebo is 5 offsets per session (seed = date) from {10–20, 30–40, 60–70, 80–90}.

Stage 0 counts (structural):
* real: 3,242 resolved (2,477 CROSS, 765 rejections);
* placebo: 16,519 resolved.

## Outcome

* y = 10⁴ · log(close at completion + 30 bars / completion close), all within RTH.
* Signed: +direction for CROSS, −direction for rejections.

## Primary

DiD = (C_real − C_plac) + (R_real − R_plac).
* Placebo means are re-weighted to the real events' strata (direction × completion hour × volatility tercile × regime × type).
* H₁: DiD > 0, one-sided.
* p = max(joint session-block bootstrap p with 10,000 resamples and seed 20261117, day-clustered t p).

## Secondary (Holm, m = 4)

* **S1** C_real − C_plac
* **S2** R_real − R_plac
* **S3** C_real − cost
* **S4** R_real − cost

The cost is 0.975 pt (base) at each event's reference price. Stress (1.55 pt) is reported.

## Descriptive

* Failed crossing vs pure touch.
* Penetration.
* Prior-day high/low coincidence.
* First-interaction only.
* Per segment and per year.
* **The clean-placebo subset** (placebo ≥ 1u from round and no real event within ±30 min), labelled as non-volatility-matched.

## Verdicts (unchanged from `R1_STAGE0_DESIGN.md` §4)

| Verdict | Condition |
|---|---|
| SUPPORTED_LEVEL_SPECIFIC | p < 0.05, both components > 0, same sign in 2010–16 and 2017–21 |
| ECONOMIC | Additionally a Holm-significant net S3 or S4 |
| NEGATIVE | DiD ≤ 0 |
| GENERIC_NOT_ROUND | Real ≈ placebo while the real effect alone is significant |
| INCONCLUSIVE | Otherwise |

## Known defect, disclosed in advance

In 2017–2021 the placebo is contaminated by the real grid (report §4). Any result there would be attenuated toward zero. The owner would have to choose before any outcome is seen:

* **(a) Run as frozen**, with the contamination disclosed. A NEGATIVE or INCONCLUSIVE result would then be uninformative about 2017–2021.
* **(b) 2010–2016 only** (clean placebo). This requires amending the verdict rule, because the two-segment replication would be dropped. MDE ≈ 5 bp against a 2.5 bp cost.

Neither option is recommended. Choosing either is an owner decision, and **any change to this proposal requires a new freeze before any outcome is computed.**

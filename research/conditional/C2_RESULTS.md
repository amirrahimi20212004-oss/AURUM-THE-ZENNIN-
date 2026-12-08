# Pilot C2: Model B Value-Area Family on the CME Tape, Results (2026-11-12)

**What was run**
* **Run:** once, completed at `0e4df81`. The analysis code is unchanged since the approved fix (`51f47fa`; see
  `C2_FIX_2026-11-12.md`). The specification is the frozen `C2_SPEC.md` (`fccb4f1`), run under `APPROVAL_C2.json`.
* **Data:** CME NQ DEV 2017–2021, plus the guarded LSE DEV slice for the R0 check. $0. No VAL or holdout.

**Provenance**

| Item | File |
|---|---|
| Results | `out/c2_results.json` (SHA-256 in `out/logs/c2_results.sha256`) |
| Run log, with commit header | `out/logs/c2_run.log` |
| First, defective attempt | `out/logs/c2_run_attempt1_defect.log` |
| Pre-run test log (32 passed) | `out/logs/c2_fix_tests.log` |
| Ledger | `conditions_ledger.csv` (rows of family `FB-CME`) |
| Mechanism registry | `mechanism_registry/CM-FB-C2-b-QUIET-ON.json` |

**Evidence status.** Development evidence only. VAL is **not** independent for Model B, because its LSE VAL outcomes
were viewed.

---

## 1. R0: implementation and transfer check

| Check | BV2-VA-4R | BV2-VA-VW |
|---|---|---|
| LSE reproduction (frozen V2 code, guarded DEV slice) | n 1,234, mean −0.0846 R: **exact** | n 1,234, mean −0.1063 R: **exact** |
| CME run (E1 session rules) | n **1,267**, mean **−0.083 R** (−1.04 points) | n 1,267, mean −0.109 R |
| Trades common to both feeds | 1,027 | 1,027 |
| Median \|ΔR\| on common trades | **0.00** | 0.00 |
| Same sign on common trades | 99.5% | 99.4% |
| CME mean inside the LSE 95% interval [−0.171, +0.006]? | Yes | Yes |

### What the feed differences do to the interpretation
* **Signal disagreement changes *which* trades occur.**
  * About 17% of LSE trades (207 of 1,234) have no CME counterpart, and the CME run has 240 trades with no LSE counterpart.
  * Sources (from `tape_comparison.json`):
    * about 1 signal in 4 differs, because the prior-day value-area levels differ by more than 1 point on about 1
      session in 6;
    * one-tick price differences at the trigger;
    * 22 CME-only and 21 LSE-only tradeable sessions.
* **Where the same trade occurs, the outcome is the same.** The 12.5-point stop and the 4R target are large relative
  to 1-tick price differences.
* **Contract selection and session exclusions matter at the margins:**
  * the vendors switch contracts on different days (36 of the 40 large-discrepancy sessions sit in roll weeks, which
    are excluded);
  * CME additionally drops 10 degraded sessions and 18 sessions whose prior day is on another contract.
* **Conclusion for this strategy.** The aggregate result happens to be the same on both feeds: about −0.08 R. That
  agreement is **measured here, not assumed**. It does not license transferring other LSE conclusions (for example,
  Model A or filter values) without the same check.

---

## 2. Prespecified conditions (A): BV2-VA-4R on CME
Net points per trade (1 R = 12.5 points). Holm is reported both across the pilot (m = 5) and across the family
(m = 19).

| ID | Condition | On / all trades | Condition mean | Not | Difference [95% CI] | p | p_shift | Stress | Excl. 2020 shock | Trimmed | Episodes (share +) | Holm 5 | Holm 19 | Level |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| C2-a | Open inside prior value | 494/1267 | +0.06 | −1.74 | +1.80 [−0.64, +4.41] | 0.078 | 0.104 | −0.51 | −0.33 | −3.41 | 188 (0.32) | 0.31 | 1.00 | NOT_SUPPORTED |
| **C2-b** | **Overnight range low** | 474/1172 | **+0.50** | −2.01 | **+2.51 [+0.21, +4.77]** | **0.018** | **0.030** | −0.08 | +0.43 | −3.01 | 114 (0.40) | 0.091 | 0.346 | **PLAUSIBLE_MECHANISM** |
| C2-c | Prior day rotational | 366/1177 | −0.62 | −1.21 | +0.59 [−1.80, +3.00] | 0.311 | 0.327 | −1.20 | −0.53 | −4.14 | 145 (0.32) | 0.93 | 1.00 | NOT_SUPPORTED |
| C2-d | No release day | 1144/1267 | −1.22 | +0.66 | −1.89 [−5.72, +1.70] | 0.841 | 0.826 | −1.80 | −1.35 | −4.58 | 108 (0.34) | 1.00 | 1.00 | NOT_SUPPORTED |
| C2-e | Small gap | 518/1172 | −1.40 | −0.68 | −0.72 [−3.14, +1.78] | 0.706 | 0.702 | −1.97 | −1.67 | −4.68 | 160 (0.31) | 1.00 | 1.00 | NOT_SUPPORTED |

### C2-b in detail
* **What passes.**
  * It is significant against the unconditional strategy (p 0.018) and against its matched-frequency control
    (p 0.030).
  * The conditional mean is positive in both halves (2017–19 +0.57, 2020–21 +0.46).
  * It is positive with each year left out (minimum +0.13).
* **What fails.**
  * Family Holm (0.346).
  * Stress costs (−0.08).
  * The trimmed mean (−3.0).
  * Episode majority: 40% positive.
* **How it is graded.**
  * The mechanism was specified in advance, so the frozen rules grade it `PLAUSIBLE_MECHANISM`.
  * It is **not** `SUPPORTED_MECHANISM_DEV`, and not economic.
* **What it means.** The "effect" is mostly that the strategy loses more on *active* overnight sessions (−2.0 points
  per trade) than on quiet ones (+0.5). It does not earn on quiet ones.

### Auction-theory falsification test (frozen in `C2_SPEC.md` §2)
* **The prediction:** the effect is larger when C2-a, C2-b and C2-e hold, and non-positive on their complements.
* **Partly consistent:**
  * C2-a and C2-b point the right way;
  * all three complements are negative (−1.74, −2.01, −0.68).
* **Not consistent:** C2-e (small gap) points the wrong way (−0.72).
* **Verdict:** the auction-theory reading is **not uniformly supported**. Quiet overnight sessions matter more than a
  small gap.

---

## 3. Exploratory discovery (B)
* **Search:** 45 candidates on 2017–2019 (features known by 09:45).
* **Result:** **none** reaches BH q < 0.10. The best is q 0.25 (fb5 low, ret20 low, ret5 low, all about +3.5 points).
* **Chronological check:** nothing was carried forward to 2020–2021.

---

## 4. Winner and loser investigation, and periods (descriptive)

| Measure | Value |
|---|---|
| Overall | 1,267 trades, **−1.04 points per trade** (−1,316 total); median −13.0 |
| By year | 2017 −1.57, 2018 +0.25, 2019 −1.70, 2020 −0.38, 2021 −1.97 |
| Concentration | Top 1% = +1,052. Without them, −2,368. Without the **bottom** 5%, still **−480**: the losses are structural, not tail-driven |
| Payoff shape | Losses are capped near −13.2 points (12.5-point stop plus costs). The largest winners (+75 to +100 points) are all `main+runner_time` exits. A capped-loss, rare-large-gain profile that, net of costs, does not pay |
| Profitable and losing periods | Best 60-session window +305 (chance band −634 to +543), worst −485; 20-session windows likewise. **No period lies outside its chance band** |
| Winners against losers, and against all eligible | No pre-entry feature differs after Holm. Smallest Holm p 0.198 (prev_eff). The directions resemble C2-b and C2-a: winners had lower open_vs_va (0.63 against 0.72) and lower on_range (0.74 against 0.77) |
| Drift attribution | Unavailable (the CME rows carry R only, by specification) |

---

## 5. Mechanism hypotheses and failed-condition explanations

### Quiet overnight session → value-area failed auctions lose less (C2-b; `PLAUSIBLE_MECHANISM`)
* **Information available before entry:** on_range, at the open.
* **Alternative explanations:**
  * volatility contraction, with on_range proxying low volatility;
  * inventory balance (auction theory);
  * statistical coincidence (1 of 19 family tests).
* **What would falsify it:**
  * no difference on data never used for Model B;
  * the effect vanishing within an rv20 tercile;
  * C2-a AND C2-b not beating C2-b alone.
* **Independent data:** only CME 2010–2016 1-minute data (about $9.05). VAL is excluded for this family.
* **Power** (one frozen test): MDE 3.0 points, power about 0.66 at the observed +2.5. This is optimistic, because
  the DEV effect is inflated by selection.

### Why the other conditions failed
* **The base strategy is negative in four of five years.** Losses are structural (capped stops hit more often than
  targets), so no session-level filter reverses its sign.
* **C2-d (no release day)** points the wrong way. Release days were if anything better (+0.66), consistent with
  larger moves helping the 4R target. The off-condition group has 123 trades, so this is weak.
* **C2-c (rotational prior day)** shows no relation.

---

## 6. Independent validation recommendation
* **Not recommended at present.** Even if C2-b replicated, the conditional strategy would be near zero before stress
  costs and negative after them.
* **The only scientifically clean test** would use CME 2010–2016 data, as one frozen test with power of about 0.66 at
  an optimistic effect size. It would test whether *avoiding* active-overnight days is a real effect. It would not
  show that Model B can be traded.

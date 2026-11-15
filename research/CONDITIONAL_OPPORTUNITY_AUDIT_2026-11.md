# Conditional Opportunity Research: Audit and Decision (2026-11-15)

**Authority.** Owner message "AURUM — STRATEGIC RESET: CONDITIONAL OPPORTUNITY RESEARCH". Audit and design only, $0.

**What was done.** No experiment was run and no data was read beyond existing reports, registries and ledgers. No
frozen record was modified.

**Sources:**
* `two_model/EXPERIMENT_REGISTRY.csv` (now 97 rows);
* `conditional/conditions_ledger.csv` (307 rows);
* the result reports of every family (paths below).

## 0. Important correction: interview material

* **No Linda Raschke transcript, interview or notes exist in the repository or in the supplied material.** The only
  trader interview ever supplied is the anonymous prop trader behind Models A and B
  (`two_model/ORIGINAL_INTERVIEW_RECONSTRUCTION_AUDIT.md`).
* Section 2 therefore maps Raschke's **publicly documented setups** (*Street Smarts*, Connors & Raschke 1995),
  labelled as literature, **not** transcript-derived.
* If a Raschke interview exists, it must be supplied before any claim about "her observations" can be audited.

## 1. Consolidated research inventory

**Verdict classes:**
* **NEG** proven negative (adequately powered, or decisively bounded);
* **INC** inconclusive;
* **UP** tested but insufficiently powered;
* **BLK** blocked by missing data;
* **NT** never tested;
* **POS** positive, but forecasting only.

| Family (IDs) | Hypothesis / economic rationale | Sample, instrument, costs | Validation | Result | Class |
|---|---|---|---|---|---|
| Model A sweep/reclaim/breakout (A1–A4, N1-A1–A4, AV2-S/SD) | Stop-runs at obvious intraday levels (prior day, overnight, 60-min consolidations) reverse; breakouts continue | NQ 1m (LSE) 2017–2023; n 344–1,126 per variant; 0.725 pt base + stress | Preregistered DEV/VAL, matched random entries, Holm | P(+1R before −1R) 0.46–0.51, equal to random; mean −0.10 to −0.003 R | **NEG** (detects 0.1–0.15 R) |
| Model A central component: QQQ options level (A5, A-INT, O3) | Dealer/OI levels attract or repel price | — | — | No point-in-time OI | **BLK** (OPRA OI exists from 2013; the owner has barred option purchases) |
| Model B fade of extremes / failed auctions (B-A, B, Bt, E, F; N1-B*; BV2-VA/PD; C2) | Value-area / 60-min extreme failures revert | n hundreds per variant; CME re-check | Preregistered, Holm; C2 conditions | Base −0.13 R (worse than random); filters no help; C2-b +2.5 pts conditional (Holm 0.35), not economic | **NEG** |
| Order-flow absorption (E1 Stage 1, OF-F1) | Passive replenishment at the level signals a real defence | 681 CME signals / 119 sessions, mbp-1 | Frozen sequential design, look 1 | Δ −0.04 R (A1), +0.02 R (A2); CI ±0.5 R; conditional power under the current trend about 1% | **UP**, base NEG |
| Aggressive OFI (MD-F1/F2, E-ECON-0) | 60-s imbalance predicts the next 60 s | 42,782 decisions, 20 sessions | Frozen economic gate | ρ −0.008, bound 0.0067 against a 0.104 break-even | **NEG** (decisive). F2 sweeps **NT** but closed (same cost hurdle) |
| Opening-range breakout, EX1 S1 | Opening information starts directional flow | 945 trades 2017–2021 CME; base costs | Walk-forward OOS 2019–21 | +0.55 pts net (CI includes 0); stress −0.03 | **INC**: economically nil |
| EX1 S2 intraday momentum (Gao et al.) | First half hour predicts the last | 967 trades | Same | −1.05 pts; significantly negative in R | **NEG** |
| EX1 S3 VWAP reversion | Liquidity provision around fair value | 1,411 trades | Same | −2.61 pts; significantly negative | **NEG** |
| EX1 S4 gap fade | Overnight gaps partly reverse | 599 trades | Same | +1.15 pts (CI includes 0); 2017–19 high-volatility edge failed out of sample (−6.7) | **INC** |
| EX1 regime selectors (P-CELL, P-RIDGE; H1–H4) | Regimes pick the strategy, **or abstain** | 313–534 trades OOS | Nested walk-forward, placebos | −3.01 / +0.35 pts per trade; inside placebo bands; not distinguishable from no-trade | **NEG** within MDE (§3) |
| Conditional edges (C1 prespecified 16 + ~200 exploratory, C2, S1-TAIL) | Point-in-time states improve EX1 / Model B | All 2017–2021 trades | Prespecified Holm, BH, chronological checks, matched neighbours | 16/16 NOT_SUPPORTED; scans none at q < 0.10; S1 winners not recognisable | **NEG** (DEV), **UP** for small effects |
| Zones (SDZ, ONZ P1–P3) | Displacement zones and overnight bases | SDZ n 7–10; ONZ adequately powered | Exploratory | No incremental edge; ONZ **owner-closed** | SDZ **UP**; ONZ **NEG** |
| Academic (AP-H02a, H04, H05, H08a/b, H09, H15a/b, H16a/b, H20, H23) | Published anomalies transfer to NQ | DEV 2017–21 | Pilot protocol, Holm | H15b, H20 NEG; H16a cost-limited; H02a, H09, H15a, H16b INC; H04 = buy-and-hold; H23 POS (forecast) | Mixed (table above) |
| **Pre-FOMC drift (H-FOMC-IND v1.1)** | Premium before a scheduled event | 53 meetings, NQ 2010–2016, base and stress costs | Frozen, independent, run once | Mean −8.4 bp net, p 0.81, upper bound +8.7 net (excludes 49 bp and ≥ 15 bp) | **NEG** (decisive) |
| Next-day direction (M-R2) | Layered models beat the base rate | 903 days 2013–16 | Frozen, independent | Every layer worse | **NEG** |
| Move-size forecasting (MMF) | Opening information forecasts the rest-of-day range | 875 days 2012–16 | Frozen, independent, audited | T2/T3 GO (+13% vs H23) | **POS** (forecasting only) |
| MMF economic use (U-MMF, VE-R1 Stage 0, VE-R3) | Better volatility forecasts give better sizing, options or gating | Synthetic power; 107 option dates | Frozen | Sizing power ≤ 12%; options z 0.53 (IV tracks MMF, corr 0.83); gating NO-GO | **NEG / UP** |
| Prop lifecycle (P1, P2), payoff ladder (L1) | Challenge EV | Simulated | — | Coin flip; EV ≤ zero-edge | **NEG** |
| Deferred / not run | VE-R2 cross-strategy (owner-deferred); LETF rebalancing dose-response (no AUM data); MD-F3 (optional) | — | — | — | **NT** / **BLK** |

## 2. Principles mapped to prior experiments

**A. The supplied interview (Models A and B):**

| Principle | Tested by | Status |
|---|---|---|
| Sweep of a liquidity level inside a directional swing range, short-only | AV2-S/SD | NEG |
| "Coin flip" with an asymmetric bracket | L1, P2 | Confirmed coin flip, zero gross EV |
| QQQ options-level confluence (central to A) | — | **BLK** |
| Failed auction at the value area with absorption (central to B) | BV2-VA, E1 | Skeleton NEG; absorption UP |

**B. Raschke's published setups (literature only):**

| Setup | Closest Aurum test | Status |
|---|---|---|
| Turtle Soup: failed breakout of a **20-day** extreme | Sweep/reclaim of **intraday** levels (A1–A4, AV2, B family) | Multi-day version **NT**. It is the same mechanism family (stop runs that fail), which is NEG at intraday levels |
| 80-20: prior close in the top/bottom 20% of range, next-session reversal | Prior-day `close_loc`, `ret_prev` and `prev_eff` as conditions; S4 gap fade | As a stand-alone setup **NT**. The related conditions were NOT_SUPPORTED, and C1-S1-d (trend-efficient prior day) went the wrong way |
| NR7 / ID-NR4 range compression → expansion (Crabel/Raschke) | EX1 H2 (S1 when OR narrow); S1-TAIL; MMF | **Contradicted intraday.** Narrow OR gave −0.71 pts; *wide* OR, high volume and volatility expansion predict *larger* moves (clustering, not compression → expansion). The daily NR7 version is **NT** |
| Holy Grail (ADX trend pullback to the 20-EMA) | Trend features as conditions only | **NT** (daily/hourly horizon) |
| Momentum pinball / 3-10 oscillator | — | **NT** |

## 3. Conditional ORB: did prior work answer the question?

**Question.** Does a small, predefined set of point-in-time states add predictive value over unconditional ORB?

**Every candidate variable has been examined on S1 ORB, 2017–2021** (`conditions_ledger.csv`, family EX1 / S1:
4 prespecified, 55 exploratory and 21 descriptive rows):

| Owner's candidate | Aurum feature(s) | How tested | Result |
|---|---|---|---|
| Pre-market / overnight range | `on_range` | Exploratory tercile scan + chronological check; descriptive | No survivor |
| Relative volatility | `rv20`, `rv20_pct` | Exploratory, descriptive; regime selectors | No survivor; rv20 percentile has no predictive value after scaling |
| Opening-range compression | `or_width` | **Prespecified EX1 H2** (−0.71 pts, Holm 1.0) + exploratory | NEG; the opposite (clustering) holds for magnitude |
| Previous-session range | `prev_range_rel` | Exploratory, descriptive | No survivor |
| Volatility expansion | `vol_exp` | Exploratory, descriptive; MMF gating | Predicts magnitude (ρ +0.31), not S1 payoff |
| Trend / rotation | `ret5/20/60/252`, `eff30`, `prev_eff`, `dd252` | C1-S1-d prespecified (prev_eff: −10.7 pts, reversed); exploratory | NEG / reversed |
| Session timing | Release days, opex, month-end, post-roll | Prespecified (release_0830) + exploratory | No survivor. Intraday breakout *time* was not a condition (hindsight only in S1-TAIL) |

**Adequacy of the closure:**
* **Large conditional effects are excluded.** S1's trade s.d. is about 65 pts. A state keeping about 1/3 of 945 trades
  has an MDE of about 9–10 pts per trade (80%, α = 0.05) for its difference from the rest. No prespecified or
  exploratory state came close, and three went the wrong way.
* **Small effects (≤ 5 pts per trade) are not excluded.** They are also barely above S1's cost structure (0.75 pts)
  and its stress sensitivity, so they would be economically marginal even if real.
* **DEV is exhausted for this question.** Every variable has been looked at, so DEV can no longer confirm anything.
* **The only independent $0 data is 2010–2016** (S1 never run there). But reviving conditional ORB there would test
  conditions *already found null*: a confirmation of nothing. Low prior.

**Conclusion: conditional ORB has been tested sufficiently and has failed** at economically relevant sizes. Per the
owner's rule, **do not revive it.**

## 4. Abstention: assessment

**Already tested in a stronger form.**
* EX1's **P-CELL** and **P-RIDGE** were nested walk-forward policies that each day chose S1, S2, S3, S4 **or no
  trade**, using point-in-time regimes. Costs were full, placebos re-timed, and the no-trade baseline explicit.
* P-CELL abstained on most days (2019: 107 no-trade; 2020: no 10:00 trades) and lost −3.01 pts per trade.
* P-RIDGE: +0.35 pts per trade, inside its action-shift placebo band, and **not distinguishable from no-trade**.

**The VE-R3 MMF gate** (abstain on low forecast information) was NO-GO: power 0.12 at an economically meaningful
0.05 R.

**On the owner's measures:**

| Measure | Assessment |
|---|---|
| Net expectancy | No selected subset was credibly positive |
| Frequency | Abstention cut trades by up to 2/3 without raising per-trade expectancy |
| Drawdown and tails | No improvement documented beyond lower exposure, which the owner correctly says is not an edge |
| Stability | Selected settings changed by fold (k = 0 → 1 → 0); the inner-validation best in 2020 was negative |
| Costs | Unchanged per trade; fewer trades only lowers total cost |
| Selection bias and out-of-sample degradation | The 2017–19 S4 high-volatility selection degraded from +11.9 to −6.7 out of sample, which is exactly the failure mode abstention research must guard against |

**Why abstention cannot work here, structurally.**
* For a base strategy with about 0 expectancy, abstention can only create value if some *observable* state carries
  a sign-consistent conditional edge.
* §3 shows Aurum's observable states do not, for S1–S4 and the Model A/B families.
* Without a positive conditional subset, **abstention is a frequency reduction, not an edge.**

## 5. Candidate proposals (at most three, genuinely distinct) and ranking

**Scoring:**
* **M** strength of economic mechanism;
* **Nv** novelty relative to Aurum;
* **D** data held;
* **$** a $0 test is possible;
* **P** power;
* **X** execution realism.

| Rank | Proposal | M | Nv | D | $ | P | X | Passes? |
|---|---|---|---|---|---|---|---|---|
| 1 | **LETF rebalancing dose-response (late-day continuation ∝ Σ L(L−1) · AUM · r_day / liquidity)** | **Strong**: mechanical, forced, pre-computable demand (Cheng & Madhavan 2009); participants are forced by daily-reset leverage | High: a measured exogenous demand variable, not a price pattern (not S2/H02a repackaging) | **No** (LETF AUM history not held; availability and licence unverified) | Unknown (data may be free; not reachable from this session) | **Low on unseen data**: 2010–16 AUM small, predicted effect below the MDE; the large-AUM years are DEV (seen) or protected | Moderate: MOC/last-30-min execution, high liquidity | **No**: blocked by data and power |
| 2 | Multi-day failed-breakout reversal (20-day extreme, "Turtle Soup") on NQ 2010–2016 (independent) + DEV | Moderate: stop and breakout orders cluster at widely watched N-day extremes (Osler 2003, 2005: stop-loss clustering → cascades) | **Low**: the same stop-run-reversal mechanism already NEG on intraday levels | Yes ($0) | Yes | **Low**: about 15–25 qualifying breaks per side per year, so about 100–150 failed-break events over 2010–2021; daily-horizon s.d. about 100–150 bp; MDE about 25–35 bp per trade | Good (daily, liquid) | **No**: repackages a rejected family; underpowered |
| 3 | Unconditional ORB / gap-fade replication on 2010–2016 (independent) | Weak: no specific mechanism beyond "opening information" | None (EX1) | Yes ($0) | Yes | Adequate for ≥ 5–6 pts/trade (about 1,500 trades) | Good | **No**: DEV means +0.55 / +1.15 pts are economically nil (S1 stress negative); a positive replication would still not be economic |

**No proposal passes all criteria.**
* The only strong mechanism (#1) has no data and no power on unseen periods.
* The testable ones (#2, #3) are repackaging, underpowered or economically nil.

## 6. Recommended next experiment

**None.**

## 7. Decision

**NO-GO.**
* **Stop further strategy experiments** until either (a) a genuinely new mechanism with a measured, exogenous driver
  is proposed, or (b) suitable new data becomes available and is approved.
* **Candidate data, all owner decisions, none requested now:**
  * LETF shares-outstanding history (for #1);
  * point-in-time options open interest (barred for now);
  * a supplied Raschke or other practitioner transcript with a mechanism not already covered by §1–§2.

**Preserved:**
* all prior results, frozen records and the registry;
* MMF's status (forecasting skill demonstrated, economic value unproven).

**Holdouts:** VAL 2022–2023 and the 2024–2026 holdout remain untouched.

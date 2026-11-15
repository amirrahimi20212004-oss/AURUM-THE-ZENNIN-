# Economic Edge Research Reset (2026-11-15)

**Authority.** Owner message "AURUM — ECONOMIC EDGE RESEARCH RESET". $0. Design and synthesis only.

**What was done.** No purchase, no protected data, no new outcome test, no P&L optimisation.

**Evidence used.** The registry (`two_model/EXPERIMENT_REGISTRY.csv`, 90 rows), the conditions ledger
(`conditional/conditions_ledger.csv`, 307 rows) and the result reports.

**Statistics computed here.** Only two power inputs were computed: the 2010–2016 close-to-close return s.d. (already
part of the MMF panel) and the count of FOMC dates in the existing M-R2 calendar.

**Accepted and preserved:**
* the QQQ options Stage 0 NO-GO (VE-R1 closed; no Stage 1, no further option purchases);
* MMF as a validated forecasting component with economic utility unproven;
* the S1/S3 cross-strategy test (VE-R2) not run.

## Bottom line

* **One hypothesis deserves a test now:** the **pre-FOMC announcement drift**. It has the largest per-event effect in
  Aurum's own data that costs cannot erase, an untouched independent sample already held ($0), adequate power for the
  published effect size, and clear falsification criteria.
* **One is economically plausible but not testable decisively now** (deferred): leveraged-ETF rebalancing demand.
* **Everything else is NO-GO.** Every intraday price-pattern, reversion, breakout, order-flow and
  volatility-conditioning family Aurum has run is closed by its own evidence. Re-running them under new names would
  be repackaging.

## Phase 1: evidence synthesis by family

**Failure-cause codes:**
* **S** no signal;
* **X** execution friction / costs;
* **P** statistical power;
* **D** data quality / availability;
* **M** model misspecification.

| Family (registry IDs) | Hypothesis tested | Supporting | Contradicting | Main failure cause | Genuinely unknown |
|---|---|---|---|---|---|
| Liquidity sweep / reclaim / breakout, Model A (A1–A4, N1-A*, AV2-S/SD) | Stop-runs at obvious liquidity reverse; consolidation breakouts continue | None | P(+1R before −1R) 0.46–0.51, equal to random entries; mean −0.10 to −0.003 R; L1 shows the bracket on random entries is a coin flip | **S** (well powered: ≈ 0.1–0.15 R detectable) | The trader's discretion (no transcript); options-level confluence (A5: no historical OI) |
| Fade of extremes / failed auctions, Model B (B-A…F, N1-B*, BV2-*, C2) | 60-min extremes and value-area failures revert | C2-b +2.5 pts conditional difference (Holm 0.35), not economic (+0.50 pts, stress −0.08) | Base signal −0.13 R (significantly worse than random); filters add nothing; B-F harmful | **S**, plus **X** at the margin | Nothing material within the price-only scope |
| Order-flow absorption at failed auctions (E1, OF-F1) | Passive replenishment at the level signals a real defence | None | Base CME signal −0.14 R; Stage 1 effect −0.04 R (A1), +0.02 R (A2), CIs ±0.5 R; conditional power under the current trend 0.2–1% | **P** (the effect is centred on 0) and **S** in the base | Large effects are not yet excluded. Stage 2 would be falsification, not discovery, and would need ≥ +0.14 R just to break even |
| Aggressive top-of-book OFI (MD-F1/F2, E-ECON-0) | 60-s order-flow imbalance predicts the next 60 s | None | Partial ρ −0.008, upper bound 0.0067 against a stress break-even of 0.104; forward net −0.28 pts per trade | **S** and **X** (decisive) | Passive / queue-based execution: not modellable with Aurum's data and latency |
| Intraday regime strategies (EX1 S1–S4, H1–H4, regime selector) | ORB, intraday momentum, VWAP reversion, gap fade; regime-conditional versions | S1 +1.61 pts (p 0.27); H1 and H4 in the hypothesised direction, Holm 1.0 | S2 −1.75 and S3 −2.68 pts (significantly negative in R); the selector had no survivor | **S**; **P** for small conditional effects | Nothing that does not repackage these |
| Conditional edges (C1, C1-EXPL, C2, S1-TAIL, mechanism registry) | Prespecified and scanned conditions improve EX1 and Model B | Move-size clustering (PLAUSIBLE_MECHANISM); opening-drive direction ρ +0.10 (B1 +5.0 pts per morning, t 1.8; post-hoc) | All 16 C1 conditions NOT_SUPPORTED; exploratory scans none at BH q < 0.10; winners not recognisable | **S**; **P** (S1-TAIL primary power 0.43) | Opening-drive continuation: same family as failed S2 and H02a, seen on DEV |
| Zones and sequences (SDZ, ONZ P1–P3) | Supply/demand and overnight-zone breaks/retests | None | No incremental edge; ONZ adequately powered; **owner-closed** | **S** | — |
| Academic anomalies (AP-H02a, H04, H05, H08a/b, H09, H15a/b, H16a/b, H20, H23) | Published intraday, overnight, event and trend effects transfer to NQ | **H08a pre-FOMC: 40.9 bp gross per window, near the published 49 bp, not cost-limited.** H23 forecasting supported | H15b and H20 negative; H16a cost-limited (gross ≈ cost); H02a same family as EX1; H04 = buy-and-hold | **P** for H08a (only 22 of 37 meetings testable; 15 lost to roll weeks); **X** for H16a; **S** for H15b and H20 | **Whether the pre-FOMC drift exists in NQ out of sample.** This is the one sizeable, cost-robust effect left unresolved purely for lack of sample |
| Next-day direction (M-R2, 2010–2016) | Layered models beat the base rate | None | Every layer worse than the base rate in every year; STOP robust to roll treatment | **S** | — |
| Volatility forecasting and its economic use (MMF, U-MMF, VE-R1 Stage 0, VE-R2/R3) | Opening information forecasts move size; that skill creates value | MMF T2/T3 GO, independent, audited | Sizing utility power ≤ 12%; S1 gating NO-GO; options Stage 0: favourable-scenario z 0.53, corr(IV, MMF) 0.83, costs 25% of credit | **S** for economic value (the market already prices it); **P** for sizing | Nothing worth a test now (VE-R2 deferred by the owner) |
| Options positioning (A5, B-C, O1–O3) | GEX, pinning and OI levels guide intraday flows | — | — | **D** (no point-in-time OI) | **OPRA `statistics` (OI) exists from 2013**, but the owner has barred further option purchases, so this stays blocked |
| Prop-firm economics (P1, P2) | Lifecycle EV of the strategies | — | EV ≤ the zero-edge baseline; reported pass rates ≈ coin flip | Follows from no edge | Rules unverified |

**Pattern across the program.**
* Every **pure intraday price-path rule** has failed, with adequate power. Under a martingale, stops, targets,
  breakouts and fades have zero expected gross value, and costs make them negative. Aurum's data show no deviation
  from that large enough to pay.
* The failures are **not** mainly execution or data artefacts. X1 robustness, E-ECON-0 and CME re-checks confirm this.
* What survives is **not a pattern but a calendar-timed premium**: the pre-FOMC drift. Its mechanism (risk
  compensation or liquidity before a known information event) does not rely on predicting intraday paths.

## Phase 2: economic mechanisms (as stated in the owner's brief)

| Mechanism | Credible research | Aurum's evidence | Assessment |
|---|---|---|---|
| Order-flow imbalance and absorption | Cont, Kukanov & Stoikov (2014): OFI explains *contemporaneous* price changes; predictive power decays within seconds | E-ECON-0 decisive STOP at 60 s; E1 centred on 0 | **Closed** for aggressive retail-latency execution |
| Market-maker inventory / liquidity provision | Inventory models (Ho & Stoll; Hendershott & Menkveld 2014). Returns to providing liquidity accrue to queue-priority, low-latency providers | Reversion families all negative (S3, Model B, A2) | **Not accessible**: earning the spread needs queue position and latency Aurum cannot model or obtain |
| Institutional execution constraints / predictable liquidity demand | Pre-scheduled demand (rebalancing, LETF hedging: Cheng & Madhavan 2009; Baltussen et al. 2021; month-end cash needs: Etula et al. 2020) | H02a +1.67 pts gross, inconclusive, concentrated in high volatility; S2 negative | **Plausible, deferred** (Hypothesis 2): only a dose-response version with a measured demand variable is not repackaging, and it needs data Aurum does not hold |
| Intraday momentum and reversal | Gao, Han, Li & Zhou (2018); Baltussen et al. (2021); reversal after liquidity shocks (Nagel 2012) | S2, H02a, S3, Model B: no net edge | **Closed** as price patterns. Any further test must name an exogenous demand variable (see Hypothesis 2) |
| Event-related market structure | Pre-FOMC drift (Lucca & Moench 2015); announcement premium (Savor & Wilson 2013); post-sample decay reported in later studies (e.g. Kurov, Wolfe & Gilbert 2021, to verify) | **H08a 40.9 bp gross; not cost-limited; n = 22.** H09 inconclusive; H08b control null as predicted | **Survives**: Hypothesis 1 |
| Volatility-dependent behaviour | Volatility clustering; variance risk premium | MMF skill real; no economic route (options NO-GO; sizing unpowered) | **Closed** for now |

## Phase 3: shortlist

### Hypothesis 1 (rank 1, recommended): pre-FOMC announcement drift in NQ, independent test on 2010–2016

**1. Mechanism.**
* Before a scheduled FOMC statement, investors demand compensation for holding equity risk into a known, large
  information event, and/or liquidity providers reduce inventory risk. Prices drift up in the hours before the
  announcement (Lucca & Moench 2015: about 49 bp in SPX in the 24 hours before, 1994–2011).
* The causal channel is **event timing, not path prediction**. Neither volatility forecasting nor direction models
  are involved.

**2. Point-in-time data, held, $0.**
* NQ.FUT 1-minute, all outrights, 2010-06-06 → 2016-12-31 (the joint purchase).
* FOMC statement dates from `market_intelligence/mr2/calendar_2010_2016.json`: 56 dates in 2010–2016, **53** inside
  the data window.
* Scheduled statement dates are public in advance, so the timing is point in time.
* **Contract:** the non-expiring, previous-day volume-leading outright. This brings back the roll-week meetings that
  DEV lost (15 of 37). Because the minute file has every contract, no roll gap occurs.

**3. Execution cost.** One round trip per event: base 0.725 pts = **2.3 bp**, stress 1.3 pts = **4.1 bp** at the
2010–2016 median price (3,190). The published gross effect is 10–20 × cost.

**4. Sample and independent episodes.** 53 meetings, one trade each, about 6 weeks apart: **53 independent episodes**.
Sub-periods: 2010-06 → 2011 (12, inside the paper's sample) and 2012–2016 (41, after its sample).

**5. Power** (s.d. of 24-hour NQ returns = 108 bp; one-sided α = 0.05).

| True effect | 49 bp (published) | 35 bp | 25 bp | 15 bp |
|---|---|---|---|---|
| Power, n = 53 | **0.95** | 0.76 | 0.51 | 0.26 |

MDE (80%) = **37 bp**. The test is decisive against the published size, and weak against a decayed half-size effect.
Pre-FOMC windows are often quieter than average, which would raise power.

**6. Minimum economically meaningful effect.** **≥ 15 bp net per event.** That is about $100 per NQ contract per
meeting at 2010–2016 prices, or about 1.2% per year of notional for one-contract exposure on 8 meetings, with about
10 trading days per year at risk.

**7. Prior exploration and overfitting risk.**
* **DEV 2017–2021 is spent:** H08a was seen there (+40.9 bp gross; window variants 13:45 and 13:30).
* **2010–2016 has never been used for this hypothesis.** Its only prior use touching FOMC was M-R2's next-session
  direction flag, a different target.
* The window (13:45 prior trading day → 13:45 on the statement day) is **frozen from AP-H08a**, not re-chosen. It ends
  before both the 14:00 and 14:15 statement times used in 2010–2016.
* **Publication decay is the main scientific risk.** The paper's working version circulated in 2011, and later
  studies report weakening after about 2015.

**8. Cost of testing.** **$0**: held data, about 1 day of implementation reusing `jdata` and the AP-H08a code paths.

**9. Independent validation.**
* 2010–2016 is the *first* independent test.
* A positive result would still be historical. Current relevance needs VAL 2022–2023 (about 16 meetings) plus, at the
  very end, the 2024–2026 holdout (about 24). Together, about 40 meetings give power about 0.89 at 49 bp and about
  0.42 at 25 bp.
* Each step needs separate owner unlocks. **No deployment claim is possible from 2010–2016 alone.**

**10. Falsification criteria (to be frozen).**

| Outcome | Criteria |
|---|---|
| **Primary** | Mean net log return (base costs) over the 53 windows > 0, one-sided session-bootstrap p < 0.05 |
| **SUPPORTED_INDEPENDENT** | Primary p < 0.05 **and** point estimate ≥ 25 bp **and** ≥ 4 of 7 years positive **and** still > 0 with the two largest meetings removed **and** positive under stress costs |
| **NEGATIVE** | Point estimate ≤ 0 |
| **NOT_ECONOMIC** | One-sided 95% upper bound < 15 bp |
| **INCONCLUSIVE** | Everything else |

**Controls:**
* the same window on all non-FOMC days, as the excess-over-normal-drift contrast;
* placebo windows before NFP/CPI (the H08b analogue, predicted null);
* a matched-frequency random-day distribution.

**Secondary (Holm, m = 2):**
* the excess over non-FOMC days;
* an **intraday-only** window, 09:30 → 13:45 on the statement day. No overnight hold, so it is prop-firm compatible.

**Disclosed limits.**
* The 24-hour primary window holds overnight, so it is not strictly intraday.
* Unscheduled meetings are excluded.
* The 14:00 time is assumed in the calendar; the 13:45 cut is safe either way.
* SPX → NQ transfer.

**Why it deserves a test despite Aurum's failures.**
* It is the **only** Aurum result whose point estimate matches its published size while being far above costs. Its
  inconclusiveness came from **sample size** (n = 22), not from a null estimate or cost friction.
* The mechanism is a risk/liquidity premium tied to a scheduled event, unrelated to the price-path rules that failed.
* An untouched, adequately powered sample is already held at $0.

### Hypothesis 2 (rank 2, deferred; not testable decisively now): leveraged-ETF / hedging-demand rebalancing, as a dose-response

**Mechanism.**
* Leveraged and inverse Nasdaq-100 ETFs (TQQQ, SQQQ, QLD, QID) must buy after up days and sell after down days near
  the close. The amount ≈ Σ L(L−1) · AUM · r_day, which is **mechanically known by about 15:30** (Cheng & Madhavan
  2009).
* Prediction: last-30-minute continuation **proportional to that dollar demand relative to NQ liquidity**, not to the
  return alone.

**Why it is not plain repackaging.** S2 and H02a tested the *return* signal. This tests a **measured exogenous demand
variable** whose size varies about tenfold across time (AUM growth), with a falsifiable dose-response slope.

**Why it is deferred.**
1. **Data:** daily LETF shares-outstanding/AUM history is not held, and its free availability and licensing are
   unverified. This session cannot reach most issuer sites.
2. **Power where data is unseen:** in 2010–2016, LETF AUM was small, so the predicted demand is about 0.1–0.3% of NQ
   daily volume even on 2% days. The predicted effect is below Aurum's detectable range. The large-AUM years are DEV
   (seen: H02a/S2) and VAL/holdout (protected).
3. **Prior:** the same broad family has failed twice on DEV.

**Status.** Kept as a mechanism note. It would be worth designing only if the owner later decides to spend VAL on a
mechanism with a measured dose variable.

### Rank 3: none

**No third hypothesis meets the bar.** Each of these is NO-GO:
* **month-end liquidity needs (Etula et al.):** daily-horizon, about 79 months, weak power, overnight exposure;
* **European-open hour (H16a):** cost-limited;
* **E1 absorption Stage 2:** falsification only; base −0.14 R; conditional power under the current trend about 1%;
* **options positioning (O1–O3):** the owner has barred option purchases;
* **any intraday price pattern:** closed by evidence.

## Phase 4: discipline record

* Nothing was purchased, unlocked, run or optimised. All negative findings and the registry are preserved; only the
  rows below are appended.
* **Not reopened:**
  * ONZ (owner-closed);
  * VE-R1 options (closed);
  * VE-R2/R3 (deferred / NO-GO);
  * E-ECON-0 / F1–F2 (closed);
  * the EX1 families.
* **MMF is not used.** It is irrelevant to Hypothesis 1, and that is not assumed to be a weakness.

## Recommendation

**Approve the design (not yet the run) of one experiment:** H-FOMC-IND, an independent test of the pre-FOMC drift on
the held 2010–2016 NQ data, $0. Next steps would be:
1. freeze the spec (windows inherited from AP-H08a, contract rule, controls, gates above), with code, synthetic tests
   and hashes;
2. stop for approval;
3. run once;
4. report.

**A positive result would not justify trading.** It would justify asking whether to spend VAL 2022–2023 on
confirmation.

**If the owner prefers not to pursue it: a program-level NO-GO.** Aurum then has no other intraday hypothesis with
enough evidence and power to justify another experiment.

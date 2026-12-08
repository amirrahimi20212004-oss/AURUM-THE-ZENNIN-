# Original Interview — Reconstruction Audit

Date 2026-11-08. Input: the trader-interview addendum supplied by the owner (treated as source evidence, **not** as
evidence of profitability). Question: did Aurum test the mechanisms the trader actually describes, or simplified
substitutes?

**Short answer: substitutes.** The v1 experiments tested real, well-defined hypotheses, and their failures stand. But
for **both** models the component the trader calls central — the QQQ options level (A) and order-flow absorption
(B) — was absent, and Model B's exit structure was implemented differently from the interview. The v1 results show
that the **price-structure skeletons** have no edge. They do not show that the trader's strategies have none.

Status legend: **EXACT** = matches the interview · **INFERRED** = the interview is silent or vague; the rule is ours ·
**DIFFERENT** = contradicts the interview · **OMITTED** = stated but not implemented · **BLOCKED** = stated but
untestable with available data.

## 1. Model A traceability matrix

| # | Interview statement (S = stated) | v1 implementation (`src/`) | Status | Material? | v2 response |
|---|---|---|---|---|---|
| A-1 | S: a swing high and swing low define a directional range | 15m pivots k=3; bias UP = HH+HL, DOWN = LH+LL (`engine._bias15`, `bias_grid`) | INFERRED (timeframe and pivot rule are ours) | Possibly — selection depends on the timeframe | Kept (no new information to choose another); AV2-SD keeps the bias, AV2-S drops it |
| A-2 | S: inside that range, a consolidation or a sweepable high/low | Levels = prior-day RTH H/L, overnight H/L (A1/A4), 60-min consolidation (A2/A3) (`signals.model_a_candidates`) | INFERRED (level types are ours) | Yes | Same level set, now constrained to the range |
| A-2b | S: the level lies **within** the swing range | Not required | **OMITTED** | Yes — changes which sweeps qualify | **AV2-S/SD** require SL2 ≤ level ≤ SH2 |
| A-3 | S: short = sweepable high **with a QQQ options-related level above it** (central) | Not implemented; A5 registered BLOCKED | **BLOCKED** | **Decisive** — the trader's central condition | Still BLOCKED (§4). Not invented. |
| A-3b | S: the long setup was **not** described; do not assume symmetry | A1–A4 traded long and short; 45–56% of tested trades were **longs** | **DIFFERENT** | Yes — about half of the v1 trades belong to an undescribed setup | **AV2: short-only** |
| A-4 | S: fixed 25-pt stop ≈ $500 | 25.00 pts; R computed per NQ contract at $20/pt; base costs $4.50 RT + 1 tick in/out (+1 spike tick) | EXACT (stop); costs INFERRED | No | Unchanged. Check: 25 × $20 = $500 → one NQ (or 10 MNQ at $2/pt). Net modelled loss per stop ≈ $514.50 (25.5 pts + $4.50) |
| A-5 | S: after +25 pts, stop to break-even | +25 touch triggers BE at entry, effective next bar (`_sim_a`) | EXACT (trigger); next-bar latency INFERRED | No | Unchanged |
| A-6/7 | S: ~15 more points → +40 pts ≈ $800 = +1.6R | 40-pt limit, through-fill by 1 tick | EXACT (level); fill rule INFERRED (conservative) | Small (≤1 tick) | Unchanged. Net winner ≈ $790.50 (39.75 pts − $4.50) → realised ≈ +1.54R per $514.50 risk |
| A-8 | S: "coin-flip principle" (his assumption) | Measured P(+1R before −1R) = 0.46–0.51 (v1), vs ≈0.49 for random entries | Measured | — | **L1**: payoff ladder vs driftless theory (P(+1.6R \| +1R) = 0.625, gross EV = 0) |
| A-9 | S: designed for prop evaluations, not long-run expectancy | Separate lifecycle analysis (P1) | EXACT (separation) | — | **P2** with his sizing |
| A-10 | S: passes ~4/10 challenges; lower with aggressive sizing | P1 used 4/6/10 **MNQ**, a 60-day evaluation cap, Model A trade streams | **DIFFERENT** (sizing, horizon) | Yes for lifecycle numbers | **P2**: 1/2/5 NQ, no 60-day cap, vs a zero-edge coin flip |
| A-11 | S: sometimes 2 or 5 contracts | Not tested | OMITTED | Yes (lifecycle) | **P2** |
| A-12 | S: 40–50% ROI on challenge spend (unverified) | Not testable without verified fees and accounts | BLOCKED (no fees, no records) | — | ROI = (P(pass)·E[cash \| pass] − fee)/fee, reported as a function of fee |
| A-13 | S: inconsistent profits; not his payout model | Consistent with v1 | — | — | — |
| — | Not stated: sweep depth (1 tick), reclaim within 10 bars, next-bar market entry, entry window 09:35–15:00, flat 15:55, ≤2 trades/session, 60-min consolidation with range ≤0.35×20-day median, roll-window exclusion | v1 parameters | INFERRED | Unknown; the v1 sensitivity table shows no parameter rescue | Kept identical in v2 (changing them now would be post-hoc) |

## 2. Model B traceability matrix

| # | Interview statement | v1 implementation | Status | Material? | v2 response |
|---|---|---|---|---|---|
| B-1 | S: prior-day RTH volume profile + daily TPO | 1m-approximated volume profile (verified vs tick: median error <1 pt) and TPO (`engine.volume_profile`, `tpo_profile`) | EXACT concept; construction INFERRED | No (accuracy verified, F1) | Reused |
| B-2 | S: VAH, VAL, "other relevant auction-market levels" | VAH/VAL/POC | VAH/VAL EXACT; POC INFERRED; "other levels" OMITTED (unspecified) | Unknown | Not invented |
| B-3 | S: confluence with options gamma or other contextual levels | B-C registered BLOCKED | BLOCKED | Likely material | Still BLOCKED |
| B-4 | S: wait for price to reach the level | Level within 5 pts of the signal-bar extreme | INFERRED | Moderate | v2: bar trades through the level |
| B-5..7 | S: order-flow heatmap, trade bubbles, who is winning, **absorption** (central) | Replaced by a **5m 60-minute-extreme rejection candle** (close in the top/bottom 40%) | **DIFFERENT** — a substitute trigger the trader never described | **Decisive** | Order flow BLOCKED. v2 drops the invented candle trigger, so failed-auction entries are tested on their own |
| B-8 | S: fixed 12.5-pt stop | 12.50 pts | EXACT | No | Unchanged |
| B-9 | S: quick favourable impulse, then BE | BE after the 50% partial at +1R | INFERRED/DIFFERENT (BE tied to a partial the trader does not take) | Yes | v2: BE on +1R touch, independent of the partial |
| B-10 | S: **~80% off at 4R** unless another target is more appropriate | **50% at +1R**; runner to VWAP (if ≥1R) else 2R | **DIFFERENT** | **Yes** — the payoff distribution is completely different (v1 caps most winners near +1R; the interview's needs +4R moves) | **X-4R** and **X-VW** exits |
| B-11 | S: VWAP and structure targets (discretionary) | VWAP for the runner | Partly EXACT; "structure targets" OMITTED (unspecified) | Moderate | X-VW uses VWAP for the main 80%; the runner is held to BE or the close |
| B-12 | S: buy failed-auction lows, sell failed-auction highs | B-E: beyond prior VA and close back inside, **plus** the 60-min-extreme candle conditions | INFERRED definition; extra conditions DIFFERENT | Yes | **BV2-VA** (VA definition without the extra conditions) and **BV2-PD** (prior-day extreme) |
| B-13 | S: auction-market theory | Framework only | — | — | — |
| B-14 | S: discretionary, not fully formalised | Mechanical rules | DIFFERENT by necessity | **Decisive** — no mechanical test can be the trader's Model B | Stated in every v2 result |
| B-15 | S: Topstep payouts attributed to Model B | Unverified | — | — | Payout records would be needed |
| — | Not stated: 5m timeframe, 09:45–15:00, ≤3 trades/session, VWAP rule | v1 parameters | INFERRED | Unknown | Kept |

## 3. Materiality verdict per v1 result

| v1 result | Tested mechanism | Is it the interview's mechanism? | Status of the v1 result |
|---|---|---|---|
| A1–A4, N1-A* | Two-sided sweep/breakout skeleton without the options level | No (missing central condition; half the trades are undescribed longs; no range constraint) | **Valid for the substitute; not evidence about the trader's Model A** |
| B-A…B-F, N1-B* | Profile levels + invented candle trigger + 50%@1R exits | No (missing order flow; wrong exits; extra trigger) | **Valid for the substitute; not evidence about the trader's Model B** |
| X1, F1, F2 | Execution/measurement checks | Mechanism-independent | Valid |
| P1 | Lifecycle with MNQ sizing and Model A substitute streams | Partly (wrong sizing/horizon) | Valid for its inputs; superseded for the interview's sizing by P2 |

## 4. What remains untestable, and exactly why

| Interview component | Required data | Available? | Why not | What would unblock it |
|---|---|---|---|---|
| QQQ options level (A, central) | Point-in-time QQQ open interest by strike/expiry, daily, before 09:30 ET; plus the trader's **selection rule** | No | No historical OI in any accessible LSE tier. OPRA trades/Greeks exist only from 2025-10 — **entirely inside the holdout**. The selection rule is unstated, and a "strike above the high" with $1 strikes is almost always true. | (1) The trader's exact level definition; (2) an OI history vendor; (3) a deliberate owner decision to spend the holdout |
| Options gamma confluence (B) | Same, plus a GEX computation rule | No | Same | Same |
| Heatmap / bubbles / absorption (B, central) | CME NQ L3 orders + trades with aggressor side, synchronised, per event | No (free plan) | CME Group Lite required; L3 history only from 2026-02 (inside the holdout window) | Paid feed, **and** a mechanical absorption definition from the trader |
| "Who is winning" | Same as above | No | Same | Same |
| ROI 40–50% / 4-in-10 pass rate | Account statements, fees paid, payouts received | No | Unverified claims | Statements from the firm |

**Holdout note.** Every dataset that could test the central components (OPRA from 2025-10, CME L3 from 2026-02)
starts inside the 2024-01 → 2026-11 holdout. They cannot be used without consuming it, and that is an owner decision.
It was **not** made here.

## 5. New preregistered tests (this addendum)

Frozen in MODEL_A_SPECIFICATION_v2.md, MODEL_B_SPECIFICATION_v2.md and EXPERIMENT_REGISTRY.csv (family V2, P2, L1)
**before** being run:

* **AV2-S, AV2-SD** — short-only, range-contained sweep skeleton (the necessary-condition test for Model A).
* **BV2-VA/PD × 4R/VW** — failed-auction entries with the interview's exit geometry (80% at 4R or VWAP; BE on impulse).
* **L1** — payoff ladder of both brackets on random entries vs driftless-random-walk theory (checks the coin-flip premise).
* **P2** — is a ~40% pass rate distinguishable from a zero-edge coin flip with the trader's bracket and 1/2/5 NQ sizing?

Results: §6 (added after the runs).

## 6. Results of the addendum tests (DEV/VAL only; holdout still unopened)

Preregistered in commit `8af3d3c` before these runs. Tables are rendered from `results/v2_results.json` and
`results/p2_results.json`.

### 6.1 V2 skeletons — DEV

| ID | n | sessions | mean net R [95% CI] | P(+1R first) [95% CI] | C-rand mean | C-time mean | p vs C-rand | p vs C-time |
|---|---|---|---|---|---|---|---|---|
| AV2-S | 592 | 547 | -0.103 [-0.180, -0.020] | 0.472 [0.427, 0.517] | -0.113 | -0.069 | 0.371 | 0.769 |
| AV2-SD | 136 | 135 | -0.168 [-0.324, -0.011] | 0.453 [0.361, 0.548] | -0.091 | -0.073 | 0.856 | 0.860 |
| BV2-VA-4R | 1234 | 588 | -0.085 [-0.171, 0.006] | 0.475 [0.447, 0.503] | -0.068 | -0.055 | 0.657 | 0.754 |
| BV2-VA-VW | 1234 | 588 | -0.106 [-0.187, -0.020] | 0.475 [0.447, 0.503] | -0.072 | -0.057 | 0.801 | 0.880 |
| BV2-PD-4R | 1228 | 598 | -0.061 [-0.147, 0.024] | 0.500 [0.471, 0.528] | -0.048 | -0.048 | 0.624 | 0.622 |
| BV2-PD-VW | 1228 | 598 | -0.050 [-0.132, 0.036] | 0.500 [0.471, 0.528] | -0.052 | -0.048 | 0.480 | 0.516 |

### 6.2 V2 skeletons — VAL

| ID | n | sessions | mean net R [95% CI] | P(+1R first) [95% CI] | C-rand mean | C-time mean | p vs C-rand | p vs C-time |
|---|---|---|---|---|---|---|---|---|
| AV2-S | 295 | 260 | -0.118 [-0.241, 0.011] | 0.485 [0.428, 0.542] | -0.099 | -0.062 | 0.613 | 0.814 |
| AV2-SD | 88 | 87 | -0.176 [-0.393, 0.051] | 0.477 [0.376, 0.580] | -0.027 | -0.084 | 0.904 | 0.788 |
| BV2-VA-4R | 671 | 276 | -0.013 [-0.133, 0.109] | 0.472 [0.435, 0.510] | -0.053 | -0.061 | 0.266 | 0.224 |
| BV2-VA-VW | 671 | 276 | -0.023 [-0.138, 0.097] | 0.472 [0.435, 0.510] | -0.057 | -0.064 | 0.294 | 0.258 |
| BV2-PD-4R | 666 | 277 | -0.129 [-0.259, 0.015] | 0.441 [0.404, 0.479] | -0.057 | -0.050 | 0.863 | 0.871 |
| BV2-PD-VW | 666 | 277 | -0.157 [-0.281, -0.027] | 0.441 [0.404, 0.479] | -0.053 | -0.054 | 0.940 | 0.935 |

### 6.3 Gates (Holm over the 6 V2 tests; Holm over all 24 tests is 1.000 for every V2 hypothesis)

| ID | G1 DEV mean>0 | G2 supported | G3 robust OOS | Holm p DEV | Holm p VAL |
|---|---|---|---|---|---|
| AV2-S | FAIL | FAIL | FAIL | 1.000 | 1.000 |
| AV2-SD | FAIL | FAIL | FAIL | 1.000 | 1.000 |
| BV2-VA-4R | FAIL | FAIL | FAIL | 1.000 | 1.000 |
| BV2-VA-VW | FAIL | FAIL | FAIL | 1.000 | 1.000 |
| BV2-PD-4R | FAIL | FAIL | FAIL | 1.000 | 1.000 |
| BV2-PD-VW | FAIL | FAIL | FAIL | 1.000 | 1.000 |

### 6.4 Model B v2 exit anatomy (share of trades)

| Split | ID | stop | break-even | 80% target hit (any) | time |
|---|---|---|---|---|---|
| DEV | BV2-VA-4R | 0.515 | 0.326 | 0.094 | 0.066 |
| DEV | BV2-VA-VW | 0.515 | 0.314 | 0.109 | 0.062 |
| DEV | BV2-PD-4R | 0.490 | 0.344 | 0.099 | 0.066 |
| DEV | BV2-PD-VW | 0.490 | 0.310 | 0.138 | 0.062 |
| VAL | BV2-VA-4R | 0.528 | 0.340 | 0.133 | 0.000 |
| VAL | BV2-VA-VW | 0.528 | 0.325 | 0.148 | 0.000 |
| VAL | BV2-PD-4R | 0.559 | 0.330 | 0.110 | 0.002 |
| VAL | BV2-PD-VW | 0.559 | 0.311 | 0.129 | 0.002 |

Under the interview's exits only **9–15%** of failed-auction entries ever reach the 80% target, about half are
stopped for −1R, and about a third scratch at break-even. A 4R target can pay only if the entry selects moves that a
random entry would not. These level-only entries don't (they are not better than C-rand/C-time in either split).

### 6.5 L1 — is the "coin-flip principle" right?

| Bracket (random entries, zero cost, DEV+VAL, n = 28380) | Measured | Driftless theory |
|---|---|---|
| A: P(+1R before -1R) | 0.4995 | 0.5000 |
| A: P(+1.6R before BE, given +1R; resolved trades) | 0.6343 | 0.6250 |
| A: gross mean R per trade | -0.0005 | 0.0000 |
| A: share ending at the 15:55 time exit | 0.219 | — |
| B v2: P(+1R before -1R) | 0.4981 | 0.5000 |
| B v2: P(+4R before BE, given +1R) | 0.2409 | 0.2500 |
| B v2: gross mean R per trade | +0.0234 | 0.0000 |

The measured ladder matches a driftless random walk closely. Two conclusions:

1. The trader's premise is **descriptively correct for random entries**: with his bracket, +1R comes first about half
   the time.
2. That premise implies **zero gross expectancy**, not a positive one. By optional stopping, BE-at-+1R plus a 1.6R
   target gives 0.5 × 0.625 × 1.6R − 0.5 × 1R ≈ 0. A 50/50 entry plus this bracket is a fair game before costs and a
   losing one after them (≈ −0.02 to −0.04R per trade at base costs; v1 C-rand). Any Model A edge has to come from entry selection —
   the options level, which is BLOCKED.

### 6.6 P2 — is a ~4/10 pass rate evidence of skill?

Zero-edge coin-flip entries with the trader's exact bracket, real NQ paths (DEV+VAL), 1/2/5 NQ, on **generic,
UNVERIFIED** templates (EOD-trailing max loss locking at the start balance, 50% consistency, 250-day evaluation cap):

| Costs | Trades/session | Size | Template | P(pass) | Gambler's-ruin P (driftless, no trailing) | P(≥1 payout) | E[cash to trader]/attempt | median eval days |
|---|---|---|---|---|---|---|---|---|
| zero_cost | 1/session | 1 NQ | G50 | 0.294 | 0.400 | 0.164 | $301 | 15 |
| zero_cost | 1/session | 1 NQ | G100 | 0.240 | 0.333 | 0.177 | $380 | 38 |
| zero_cost | 1/session | 1 NQ | G150 | 0.235 | 0.333 | 0.194 | $650 | 81 |
| zero_cost | 1/session | 2 NQ | G50 | 0.302 | 0.400 | 0.086 | $357 | 5 |
| zero_cost | 1/session | 2 NQ | G100 | 0.234 | 0.333 | 0.105 | $358 | 11 |
| zero_cost | 1/session | 2 NQ | G150 | 0.249 | 0.333 | 0.154 | $569 | 24 |
| zero_cost | 1/session | 5 NQ | G50 | infeasible: one stop (~$2,500) >= max loss or > contract limit | | | | |
| zero_cost | 1/session | 5 NQ | G100 | 0.274 | 0.333 | 0.069 | $695 | 4 |
| zero_cost | 1/session | 5 NQ | G150 | 0.259 | 0.333 | 0.075 | $763 | 5 |
| zero_cost | 2/session | 1 NQ | G50 | 0.282 | 0.400 | 0.128 | $249 | 9 |
| zero_cost | 2/session | 1 NQ | G100 | 0.212 | 0.333 | 0.138 | $311 | 19 |
| zero_cost | 2/session | 1 NQ | G150 | 0.190 | 0.333 | 0.149 | $444 | 37 |
| zero_cost | 2/session | 2 NQ | G50 | 0.211 | 0.400 | 0.048 | $219 | 3 |
| zero_cost | 2/session | 2 NQ | G100 | 0.224 | 0.333 | 0.079 | $310 | 6 |
| zero_cost | 2/session | 2 NQ | G150 | 0.225 | 0.333 | 0.122 | $475 | 12 |
| zero_cost | 2/session | 5 NQ | G50 | infeasible: one stop (~$2,500) >= max loss or > contract limit | | | | |
| zero_cost | 2/session | 5 NQ | G100 | 0.200 | 0.333 | 0.045 | $424 | 3 |
| zero_cost | 2/session | 5 NQ | G150 | 0.197 | 0.333 | 0.046 | $440 | 3 |
| base_costs | 1/session | 1 NQ | G50 | 0.258 | 0.400 | 0.128 | $212 | 15 |
| base_costs | 1/session | 1 NQ | G100 | 0.183 | 0.333 | 0.131 | $245 | 35 |
| base_costs | 1/session | 1 NQ | G150 | 0.154 | 0.333 | 0.120 | $319 | 72 |
| base_costs | 1/session | 2 NQ | G50 | 0.276 | 0.400 | 0.073 | $287 | 5 |
| base_costs | 1/session | 2 NQ | G100 | 0.206 | 0.333 | 0.083 | $266 | 11 |
| base_costs | 1/session | 2 NQ | G150 | 0.194 | 0.333 | 0.112 | $380 | 22 |
| base_costs | 1/session | 5 NQ | G50 | infeasible: one stop (~$2,573) >= max loss or > contract limit | | | | |
| base_costs | 1/session | 5 NQ | G100 | 0.251 | 0.333 | 0.060 | $584 | 4 |
| base_costs | 1/session | 5 NQ | G150 | 0.235 | 0.333 | 0.066 | $634 | 5 |
| base_costs | 2/session | 1 NQ | G50 | 0.229 | 0.400 | 0.097 | $170 | 8 |
| base_costs | 2/session | 1 NQ | G100 | 0.146 | 0.333 | 0.084 | $158 | 17 |
| base_costs | 2/session | 1 NQ | G150 | 0.115 | 0.333 | 0.084 | $208 | 33 |
| base_costs | 2/session | 2 NQ | G50 | 0.178 | 0.400 | 0.042 | $161 | 3 |
| base_costs | 2/session | 2 NQ | G100 | 0.183 | 0.333 | 0.066 | $246 | 6 |
| base_costs | 2/session | 2 NQ | G150 | 0.170 | 0.333 | 0.083 | $272 | 11 |
| base_costs | 2/session | 5 NQ | G50 | infeasible: one stop (~$2,573) >= max loss or > contract limit | | | | |
| base_costs | 2/session | 5 NQ | G100 | 0.167 | 0.333 | 0.037 | $322 | 3 |
| base_costs | 2/session | 5 NQ | G150 | 0.160 | 0.333 | 0.038 | $316 | 3 |

* A coin flip with this bracket passes **12–30%** of these evaluations (25.8% at 1 NQ, 1 trade/session, G50, base costs). The trailing max loss and break-even
  scratches push it below the classical gambler's-ruin bound MLL/(MLL+target) (33–40%).
* The trader reports ~40%. If that comes from ~10 challenges, P(≥4 passes of 10 | p = 0.26) ≈ **0.24**: **not
  distinguishable from zero edge.** His real account rules (which may be friendlier than these templates) would move
  the benchmark further toward 40%. Distinguishing p = 0.40 from p = 0.26 (one-sided α = 0.05, 80% power) needs ≈ 65–70
  challenges with complete records.
* "Pass rate declines with aggressive sizing": in the benchmark, larger size sharply cuts the **payout** probability
  (G50 at 1/session: 12.8% at 1 NQ vs 7.3% at 2 NQ), but P(pass) is flat or **rises** with size (G100: 18.3% / 20.6% /
  25.1% at 1/2/5 NQ — bold play in a sub-fair game). More trades per session lowers P(pass) under costs. So zero edge
  reproduces the payout decline but **not** a declining pass rate. The trader's reported decline is unexplained by this
  benchmark; it could come from rules not in these templates (e.g., consistency targets, daily limits) or from chance
  in a small sample.
* "40–50% ROI on challenge spend": under template T-G50 at 1 NQ, a coin flip returns ≈ $212 of cash per attempt.
  That equals a 40–50% ROI if total spend per attempt is ≈ $141–$151. **The claimed ROI is therefore achievable with
  zero edge** for plausible fee levels under these templates. It is not evidence of skill (and the real payout rules
  are unverified).

## 7. Conclusions of the audit

1. **The v1 tests did not test the described mechanisms.** For both models the trader's central condition (options
   level; order-flow absorption) was absent; Model A traded an undescribed long side and lacked the range
   constraint; Model B used an invented candle trigger and the wrong exits (50% at 1R instead of 80% at 4R).
2. **The v1 failures remain valid** for the substitutes tested, and are preserved unchanged.
3. **Interview-conforming skeletons (V2) also fail.** Short-only range-contained sweeps (AV2-S/SD) and failed
   auctions with the interview's 80%-at-4R/VWAP exits (BV2) show no edge over random entries in DEV or VAL. So the
   price-structure and exit components **do not carry an edge by themselves**. If the trader has an edge, it lives in
   the components we cannot observe: the options-level selection (A) and the order-flow read (B).
4. **The trader's own Model A statistics are consistent with no edge.** The coin-flip premise is accurate, and that
   is precisely why the bracket has ≈ zero expectancy. A ~40% pass rate on ~10 challenges and a 40–50% challenge ROI
   are both reachable by a zero-edge strategy under plausible rules.
5. **The central mechanisms remain BLOCKED, not refuted.** They need (a) the trader's exact options-level and
   absorption definitions, (b) historical OI and CME L3/aggressor-side data, and (c) an owner decision, because every
   such dataset lies inside the untouched holdout window.

## 8. What would actually test the trader's claims (in order of information per cost)

1. **His records:** challenge purchases, passes, resets and payouts with dates (statements from Topstep). This
   directly tests claims A-10/A-12 and B-15; separating p ≈ 0.40 from a 0.26 zero-edge baseline needs ≈ 65–70 attempts.
2. **Forward, timestamped paper log** of every Model A and Model B setup *as he sees it* (level, options level, reason
   for entry, screenshot of the heatmap). This captures the discretionary mechanism without needing historical L3
   data, and it is untouched out-of-sample evidence by construction.
3. **His mechanical definitions** of the options level and of absorption. Then CME Group Lite (paid; owner decision)
   for an exploratory, clearly holdout-consuming test on 2026-02 → 2026-11.

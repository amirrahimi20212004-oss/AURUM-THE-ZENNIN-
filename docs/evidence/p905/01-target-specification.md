# P905 — Target Specification (RD3, RD4, deliverables 5, 6 and 10)

This document specifies what a trade stream *must look like* to maximise capital acquisition on each account type. It does not say that such a stream exists: P834 and P904 found none validated.

**Sources.** All numbers come from `sweep.json`: the ECAV-optimal and P90-optimal cells per account, confirmed at N = 10,000, plus the near-optimal set (cells within 2 se of the best on N = 1,500).

**Notation:**
- **k** = drawdown / risk per trade;
- **daily σ / DD** = √n / k, evaluated at w = 0.5 (per-trade sd 1 R; it is 0.66 R at w 0.7 or 0.3);
- **n** = trades a day;
- **w** = win rate;
- **b** = winner in R. At zero edge b = (1−w)/w: w 0.3 → 2.33 R, 0.5 → 1 R, 0.7 → 0.43 R.

Per-trade skew and excess kurtosis by win rate:

| w | skew | excess kurtosis |
|---|---|---|
| 0.3 | +0.87 | −1.24 |
| 0.5 | 0 | −2.0 |
| 0.7 | −0.87 | −1.24 |

## 1. Challenge-specific target profiles (RD3)

| account | stage | k | n / day | daily σ / DD | win rate | winner | consistency profile | holding | robust? |
|---|---|---|---|---|---|---|---|---|---|
| **FTMO 1-Step 100K** | eval | 4 (k 4–8 near-optimal) | 1 | 0.25 | 0.5–0.7 | 1.0–0.43 R | best day ≤ 50% of profit: needs ≥ 3 positive days; low-skew | intraday or swing (overnight allowed) | a 3% hard daily limit forbids k ≤ 3 |
| | funded | 12 (8–12) | 1 | 0.08 | 0.5 | 1 R | none | either | yes |
| **FTMO 2-Step 100K** | eval | flat (3–12 all within 2 se); P90-optimal k 4 | 1 | 0.25 | any | any | none | either | ECAV flat in profile at zero edge |
| | funded | 4–12; P90-optimal 12 | 1 | 0.08–0.25 | any | any | none | either | – |
| | at +0.02 R | k 8 / 8 | 3 | 0.22 | 0.7 | 0.46 R | – | – | edge makes it shape-sensitive |
| **FundedNext Rapid 50K** | eval | 3 | 1–3 | 0.33–0.58 | any (0.3–0.7) | – | none in eval | intraday (futures) | yes |
| | funded | 8–12 | 3 | 0.14–0.22 | 0.5–0.7 | 1.0–0.43 R | 40% (ASSUMED): many small winning days | intraday | yes |
| **FundedNext Flex 50K** | eval | 3–4 | 1–3 | 0.25–0.58 | any; P90 favours 0.3 at n 1 | – | 40% in eval: lumpy days fail it, so n 3 with w 0.7 or n 1 | intraday | yes |
| | funded | 8–12 | 3 | 0.14–0.22 | 0.5–0.7 | – | none | intraday | yes |
| **Topstep 50K** | eval | 4 (3 for P90) | 3 | 0.43 | 0.5 (0.7 at +0.02 R) | 1 R | 50% in eval; ≥ 5 winning days of ≥ $150 per payout | intraday, flat by 15:10 CT | tight: only w 0.5, k 4, kf 12, n 3 is within 2 se |
| | funded | 12 | 3 | 0.14 | 0.5 | 1 R | 5 win days ≥ $150: favours n 3, w ≥ 0.5 | intraday | – |
| **Apex 50K (EOD / intraday)** | eval | 3 | 1–3 | 0.33–0.58 | 0.3 (0.7 at +0.02 R) | 2.33 R | none in eval; 30-day limit (aggregator) | intraday | dominated; do not target |
| | funded | 4–8 | 1–3 | 0.13–0.43 | 0.3 | 2.33 R | 50% at claim; safety-net buffer | intraday | – |
| **Instant futures (archetype)** | funded only | 4 (all k within 2 se) | 1 | 0.25 | 0.5–0.7 | 1.0–0.43 R | 40% (ASSUMED) | intraday | yes |
| **FN Stellar Instant (CFD)** | funded only | 4 | 3 | 0.43 | 0.3 | 2.33 R | none; trail never locks: sprint to the 5% gate | either | yes |
| **Static archetype** (any static-DD account) | eval | zero edge: 3–8 flat; +0.05 R: 4–6 | 1 | 0.13–0.33 | zero edge: any; edge: 0.7–0.8 | 0.43–0.31 R | none | – | – |
| **Trailing archetype** (EOD or intraday, lock or not) | eval | zero edge: 3–8 flat; +0.05 R: 6–8 | 1 | 0.13–0.17 | edge: 0.7–0.8 | – | with a 30% cap: w ≥ 0.5 required | – | – |

**Robust patterns across the table:**
1. **Daily σ / drawdown** is the controlling variable:
   - ≈ 0.25–0.58 in the evaluation;
   - ≈ 0.08–0.22 on a funded account that pays from small gates;
   - ≈ 0.25–0.43 on a funded account behind a buffer.
2. **Win rate** is nearly neutral at zero edge. It becomes decisive with edge, where w 0.7 at n 3 wins at every account at +0.02 R, and under consistency or win-day rules, where w ≥ 0.5 is required.
3. **Holding period** enters through rules only:
   - Futures firms require flat by the close.
   - FTMO and CFD instant allow swing.
   - A mean overnight gap of 0.15–0.40 R on losers changed P(pass) by ≤ 0.035.

## 2. Optimal challenge profile (deliverable 5)

**Target:** FN Rapid / Topstep 50K / FN Flex class (one-step, EOD trail locking at start, $50–110 entry).

| field | specification |
|---|---|
| evaluation risk | 1/4–1/3 of drawdown per trade, 1–3 trades a day |
| funded risk | 1/12–1/8 of drawdown per trade, 3 trades a day |
| trade shape | win rate 0.5–0.7, winner 1.0–0.43 R, loser −1 R hard stop, winner MAE ≤ 0.6 R |
| skew | ≤ 0 (negative skew preferred under consistency and win-day rules) |
| daily outcome | ≥ 5 positive days per 10 at funded stage; best day ≤ 40% of cycle profit |
| holding | intraday, flat before the firm's cutoff |
| time to resolve the evaluation | 5–30 trading days |
| edge required for ECAV > 0 | > −0.035 R per trade net of friction (FN Rapid) |
| edge at which ranking flips to FTMO | ≤ +0.02 R (FN Rapid first at 0, FTMO 2-Step first at +0.02 R) |

## 3. Optimal instant-funded profile (deliverable 6)

| field | specification |
|---|---|
| geometry | EOD lock at start, gate ≤ 1% of size, claims every ≤ 5 days, cap ≥ $1,500 |
| risk | 1/4 of drawdown per trade, 1 trade a day (instant futures), or 3 a day where the trail never locks (Stellar) |
| shape | win rate 0.5–0.7, winner ≤ 1 R |
| objective served | speed: P(pay ≤ 90d) 0.71–0.91, median first payout 3–10 days at zero edge |
| cost | lowest ECAV per fee dollar (1.5–3.0×), so it is the *speed* leg of a stack, not the value leg |
| pairing | evaluation + instant: P90 0.86 at $2,907 of fees, failure correlation 0.18 (stacking.json) |

## 4. Synthetic strategy design (RD4) — which families could produce the profile

This section is a shape match only. P902 inventoried 48 families. P903 and P904 tested the forced-flow subset, and none survived.

| target shape | families whose *payoff shape* matches (not whose edge is known) | account fit | blocked by |
|---|---|---|---|
| w 0.6–0.75, winner 0.4–0.7 R, intraday, 1–3 a day | intraday mean reversion to a reference (VWAP, prior close, opening range midpoint); fade of opening extension; fixed-target scalps around liquidity levels | FN Rapid/Flex funded, Topstep funded, instant futures | friction: three small winners a day pay the round-trip three times (P908 must measure it). P833 measured a 0.03–0.05 R ORB burden. |
| w 0.3–0.4, winner 1.5–2.5 R, intraday | opening-range breakout, intraday momentum / trend day continuation | evaluation sprint at static or no-consistency accounts (FN Rapid eval, FTMO 2-Step) | P834: no defensible ORB edge (verdict A) |
| w ~0.5, 1 R, swing, overnight | time-series trend, carry, month-end rebalancing (P904 H1) | FTMO 1-Step / 2-Step only (overnight allowed) | futures firms forbid overnight; H1 not validated |
| uncorrelated multi-stream, ρ ≤ 0.3 | combination of the above across instruments and sessions | stacks (section 7 of 00) | needs each stream validated separately; diversification adds only √K/√(1+(K−1)ρ) |

The highest-value shape, high win rate with small winners intraday, is also the most friction-sensitive. That is why the profile itself does not motivate a search. A friction measurement (P908) comes first.

## 5. Synthetic payout-engine specification (deliverable 10)

A production engine needs six components. Each is specified so it can be implemented and audited independently.

1. **Geometry registry.**
   - Content: `p905/registry.py`, promoted to `aurum_core.capital`.
   - Versioning: versioned, with a per-field grade and source.
   - Gate: an account is deployable only when every barrier, gate and fee field is OFFICIAL. Today no account qualifies. FN Flex is closest: only its funded trail lock is ASSUMED.
2. **Policy engine, two-stage.** Inputs are the geometry, the posterior edge estimate and the stage. Outputs:
   - risk per trade = drawdown / k(stage, edge). Zero or unknown edge: k_eval 3–4, k_funded 8–12 (4 behind a buffer). Validated edge ≥ +0.02 R: k 8–12 in both stages.
   - daily stop at min(daily limit − 1 trade's risk, consistency headroom), where consistency headroom = c × projected profit − today's profit. *Untested; P906+.*
   - claim rule: claim the maximum allowed at every eligible cycle (cushion 0 was the simulated policy).
3. **Rule guard.** Rejects any order that could:
   - breach the floor on its stop plus the measured adverse slippage;
   - exceed the firm's position limit;
   - violate the firm's conduct clause on risk per trade (P907).
4. **Stream interface.** Any signal source declares (w, b, n, MAE, gap, ρ to the other streams), estimated live with a posterior. The engine prices the stream by `engine.run` before it trades a slot.
5. **Stack allocator.**
   - Slots across ≥ 2 firms and ≥ 3 accounts.
   - Cross-slot trade correlation ≤ 0.5. Copy-trading the same stream counts as ρ = 1 and adds no probability.
   - Rebuy while the per-slot ECAV posterior is > 0.
   - Reinvest payouts into new slots only after 30 slot-weeks of measured ECAV > 0.
6. **Ledger and kill switch.**
   - Logs every fill, rule touch, claim, fee and reset.
   - Kill a slot class when the measured edge posterior sits below −0.035 R (FN Rapid breakeven) with 80% probability.
   - Kill the programme when realised income / fees < 1 over 12 months.

**Expected output at zero edge, if the registry holds and friction ≤ 0.02 R.** The FN Rapid figures below are the confirmed ECAV-optimal policy, N = 10,000 per cell.

| programme | P(pay ≤ 90d) | ECAV / 12 months | P(net loss) |
|---|---|---|---|
| single FN Rapid slot, $1,000 | 0.53 | $2,319 | 0.22 |
| 3 slots at ρ 0.5, $3,000 | 0.85 | $7,447 | 0.07 |
| at −0.02 R (friction-only scenario) | 0.39 | $865 | 0.44 |

These are model outputs on a partly assumed registry, not forecasts.

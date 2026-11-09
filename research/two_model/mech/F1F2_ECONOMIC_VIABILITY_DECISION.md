# F1/F2 Economic Viability Decision (2026-11-09)

## Recommendation: **REDESIGN A NEW ECONOMICALLY MOTIVATED EXPERIMENT**

**Do not spend $22 completing F1/F2 now.**

The first and only next step should be a **$0 economic-necessity gate (E-ECON-0)** on the 20 sessions already held.
It uses the frozen F1 predictor and features, the Amendment 2 causal execution, and an endpoint defined by the
economic break-even derived below. **If that gate excludes the break-even predictive strength, STOP the
aggressive order-flow line.** No other mechanism examined here is more economically viable for Aurum (§4).

Nothing in this assessment computes a real future-return relationship, a P&L, or touches protected data. Every
predictive strength ρ below is an **assumed input**. The only measured inputs are Stage A's volatility scale and
decision-time spreads. **A profitable simulated configuration is a statement about what would be required, not a
discovered edge.**

---

## 1. Preserved and corrected (requirements 1, 2)

* **Preserved unchanged:**
  * the frozen hypotheses F1-P, F2a and F2b-P;
  * the 80-session manifest;
  * the results lock (no `FINAL_UNLOCK.json`);
  * Amendment 1.
* **Corrected prospectively** (`F1F2_AMENDMENT_2.md`, `f1f2_amend2.py`, 29 / 29 tests): the primary trading
  evaluation now uses
  * forward-only training;
  * causal entry eligibility (no future-gap conditioning);
  * a stale-quote rule (decision state ≤ 5 s old);
  * an unfilled order if the book is invalid at arrival;
  * an exit at the first valid quote after a gap.
* A test caught a stale-exit-inside-gap bug in the first draft of this code; it is fixed.

## 2. Measured inputs and synthetic assumptions

| | 2019-like | 2021-like | Source |
|---|---|---|---|
| Median 60-s mid-change scale s₆₀ | 2.43 pts | 4.22 pts | **Measured** (Stage A ŝ₆₀) |
| Mean decision-time spread | 1.26 ticks | 1.77 ticks | **Measured** (Stage A) |
| Aggressive round-trip cost, base (spread + $4.50) | 0.54 pt | 0.67 pt | Derived |
| Aggressive round-trip cost, stress (+1 tick per fill, $5.50, L = 1 s) | 1.09 pt | 1.22 pt | Derived |

**Assumptions** (not evidence):
* σ_h = s₆₀·√(h/60);
* a Gaussian linear forecast with correlation ρ;
* trading iff |forecast| > cost, which is optimal for that model;
* non-overlapping decisions;
* Brownian 1-s paths for passive fills;
* exponential information decay for latency.

**"Meaningful profit"** = stress net ≥ 5 pts/session (≈ $100/day/contract) **and** ≥ 0.25 pt/trade.

**Confirmation sample** = sessions needed to show stress net/trade > 0 at one-sided α = 0.05/39 with 80% power,
taking trade P&L SD = σ_h. All results are in `econ_viability.json` (from `econ_viability.py`).

## 3. Alternatives compared (requirements 3, 5)

### 3.1 Aggressive execution by horizon (oracle forecast, ≥ 5 trades/session, 2021-like regime)

| Horizon | σ_h (pts) | ρ break-even, base | **ρ break-even, stress** | **ρ meaningful profit** | Trades/session at MP | Sessions to confirm MP | `mbp-1` cost of that sample |
|---|---|---|---|---|---|---|---|
| 10 s | 1.72 | 0.117 | 0.214 | 0.376 | 122 | 6 | $2 |
| 30 s | 2.98 | 0.075 | 0.136 | 0.217 | 42 | 51 | $18 |
| **60 s (frozen F1)** | 4.21 | 0.057 | **0.104** | **0.153** | 21 | **200** | **$70** |
| 5 min | 9.43 | 0.032 | 0.059 | 0.095 | 12 | 647 | $226 |
| 15 min | 16.3 | 0.024 | 0.043 | 0.076 | 8 | 1,220 | $426 |
| 30 min | 23.1 | 0.021 | 0.038 | 0.070 | 5 | 1,702 | $594 |

In the 2019-like regime (lower volatility, tighter spreads), every threshold is higher: at 60 s, stress BE 0.161 and
MP 0.256.

**Key points:**
1. **At the frozen 60-s horizon, aggressive trading needs ρ ≥ 0.10 just to survive stress costs, and about 0.15 for a
   meaningful profit.** F1's detection target is ρ = 0.03.
2. **Longer horizons need smaller correlations but vastly more data to confirm.** Each trade's P&L variance grows
   with σ_h while the edge per trade stays near cost, so the sample needed rises roughly with h.
3. **Under fast-decaying, OFI-like information, a longer horizon doesn't help.** If the predictable move m is
   realised within τ seconds, ρ_h ≈ m(1 − e^{−h/τ})/σ_h, which falls with h. The cost per trade is fixed, so
   profitability depends only on whether **m ≳ 1.2 pts (stress) / 0.7 pt (base) per selected trade, after
   latency.** For τ = 2–10 s, each point of predictable move is worth ρ ≈ 0.24 at 60 s but only ≈ 0.11 at 5 min.
4. **Latency sensitivity:** the required zero-latency ρ grows by a factor e^{L/τ}.

   | Decay τ | L = 0.05 s | L = 0.25 s | L = 1 s |
   |---|---|---|---|
   | 1 s | × 1.05 | × 1.28 | **× 2.72** |
   | 5 s | × 1.01 | × 1.05 | × 1.22 |
   | ≥ 30 s | ≈ 1.00 | ≈ 1.00 | ≈ 1.03 |

   If OFI information decays within about 1 s, as the literature suggests, a 1-s latency nearly triples the
   required signal.
5. **Sensitivity to spread and fees:** each extra tick of round-trip cost (0.25 pt) raises the 60-s stress BE by
   about 0.021 in ρ. Going from the 2021 to the 2019 regime raises BE from 0.104 to 0.161.

### 3.2 Passive limit-order entry (2021-like; Brownian paths; resting at the touch for h; hold h after fill; aggressive exit)

Shown as net pts/session at the best of thresholds 0.5–2.0, with a 1-tick trade-through fill rule (the only rule
`mbp-1` can support without queue position) and extra adverse selection A after fill:

| Horizon | A | ρ = 0.03 | ρ = 0.06 | ρ = 0.10 | ρ = 0.15 | Fill rate | Aggressive, base, same ρ (0.03 / 0.06 / 0.10 / 0.15) |
|---|---|---|---|---|---|---|---|
| 10 s | 0 | −26.1 | −22.0 | −14.9 | −13.3 | 0.54–0.64 | −0.5 / −0.3 / −0.0 / +1.6 |
| 60 s | 0 | −18.3 | −2.2 | −0.2 | +2.5 | ≈ 0.8 | −0.3 / +0.2 / +7.2 / +33.5 |
| 60 s | 0.25 pt | −7.9 | −3.9 | −1.8 | +0.9 | ≈ 0.8 | — |
| 5 min | 0 | +0.2 | +0.9 | +2.4 | +3.4 | ≈ 0.92 | +0.1 / +4.7 / +19.0 / +41.7 |

* A trade-through fill means the market has already moved through the order. Through-fills are therefore
  adversely selected, and passive entry comes out **worse** than aggressive entry at every ρ in this model.
* Touch fills (an optimistic bound, ignoring the queue) improve this only modestly.
* A realistic passive test needs queue position, i.e. **`mbo`** (full-order book): $37.69 for the 80 sessions,
  against $26.83 for `mbp-1`.
* It would also have to model Aurum being behind colocated market makers in the queue. Without that, passive
  results would be uninformative. **Passive execution is not a credible rescue at Aurum's latency.**

### 3.3 Lower frequency / stronger thresholds

Capping trades at 1, 5 or 20 per session barely changes the break-even ρ: the optimal rule already trades only when
|forecast| > cost. Fewer trades raise the sample needed to confirm an edge, e.g. 5-min MP: 647 sessions at ≥ 5
trades, 1,057 at ≥ 20. **Stronger thresholds cannot lower the required predictive strength; they only trade
frequency against confirmability.**

### 3.4 Abstention on predicted net value and uncertainty

Trade only if |z|·σ·(|β̂| − κ·SE) > cost, at 60 s, under stress, in the 2021-like regime.

| True ρ | n_eff = 2,000, κ = 0 | n_eff = 2,000, κ = 2 | n_eff = 43,000 (≈ 80 sessions), κ = 1 |
|---|---|---|---|
| 0.03 | ≈ 0 pts/session; P(net < 0) 0.55 | ≈ 0; 0.02 | ≈ 0; 0.14 |
| 0.06 | −0.08; 0.46 | ≈ 0; 0.02 | ≈ 0; 0.06 |
| 0.10 | −0.28; 0.28 | +0.02; 0.003 | +0.14; 0.00 |
| 0.15 | +3.6; 0.02 | +1.8; 0.00 | +4.5; 0.00 |

Abstention removes losses from estimation error, and it should be part of any future trading rule. **But it cannot
create value below break-even:** expected net stays about 0 for ρ ≤ 0.06 and is negligible at 0.10.

### 3.5 Can Databento schemas support a realistic test?

Free official quotes for the 80-session sample (`schema_quotes_80.json`):

| Test | Schema | 80-session quote | Adequate? |
|---|---|---|---|
| Aggressive 1-lot at the touch, ≤ 5 min (F1) | `mbp-1` | $26.83 (A $5.90 held + B $20.93) | **Yes** (the median touch depth of 2.4–21 contracts covers 1 lot) |
| Passive entries with queue position | `mbo` | $37.69 | Data yes, but realism also needs a queue-priority model versus colocated traders. Weak |
| Executable quotes for 5–30 min horizons | `bbo-1s` | $2.55 | Yes for fills; 1-s staleness ≤ the stress latency |
| Bar features for long horizons | `ohlcv-1s` (or the held `ohlcv-1m`) | $6.02 | Yes, but DEV bars are already heavily mined (EX1) |

## 4. Information value: $22 for F1/F2 versus alternatives (requirement 7)

* **What the extra $22 buys:**
  * a precise F1-P estimate (power 0.985 at ρ = 0.03; SE(ρ) ≈ 0.006);
  * F2b at 0.75 power.

  Both concern ρ in the 0.02–0.05 range, **which is economically irrelevant**: everything below about 0.10 cannot
  survive stress costs at 60 s.
* **What decides economic viability:** whether ρ₆₀ reaches the break-even of 0.10. The 20 sessions already held
  answer that with high precision: SE(ρ) ≈ √(4.30/(20 × 2,148)) ≈ 0.010, plus heterogeneity, so a 95% upper bound
  ≈ ρ̂ + 0.025. The extra 60 sessions would only matter if the 20-session estimate landed in about 0.08–0.13. Given
  the literature's fast OFI decay, I put that probability at well under 10% (a subjective judgement).
* **Expected value:** the probability that completing F1/F2 yields an aggressively tradeable strategy is very low
  (stress pass needs ρ ≈ 0.155). The economic question can be settled at $0 first. Spending $22 now has low expected
  value for the stated objective.
* **No alternative examined is more economically viable:**
  * longer horizons need 650–1,700 sessions to confirm a meaningful edge, and their candidate mechanisms
    (continuation, reversal, volatility) already failed in EX1 on DEV bars;
  * passive execution is dominated by adverse selection at Aurum's latency;
  * horizons of 10–30 s need ρ ≥ 0.14–0.21.

## 5. The redesigned experiment, E-ECON-0 (to be frozen only with owner approval)

* **Data:** the 20 held Stage A sessions. **$0, no download.**
* **Frozen elements reused:**
  * F1 predictor OFĨ₆₀;
  * features and baseline B1;
  * the 60-s horizon;
  * Amendment 2 causal execution.

  Nothing is redefined from outcomes; none have been seen.
* **Endpoint 1 (economic necessity):** the one-sided 95% session-clustered upper bound on the partial ρ₆₀.
  * If it is **< 0.104** (the stress break-even), the aggressive 60-s top-of-book OFI line is **closed** as
    economically non-viable.
  * Otherwise, completing F1/F2 (or a dedicated confirmation) becomes justified and is brought back for approval.
* **Endpoint 2 (reported):** forward-only stress net per trade with abstention κ = 2, plus its CI. It is
  descriptive only, since 20 sessions cannot confirm a small positive net (§3.1).
* **Cost to F1/F2:** using Stage A outcomes un-blinds those 20 sessions. F1/F2 as frozen (80 sessions) would be
  **suspended**, not altered. Any later completion would be documented as a deviation, using B1–B3 only
  (60 sessions, F1-P power 0.935).
* **Multiplicity:** E-ECON-0 is a futility/exclusion gate, so a wrongly closed line is the error that matters. It
  adds one entry to the research ledger, and any "not excluded" result requires confirmation on unseen sessions.

## 6. Decision

**REDESIGN — run the $0 E-ECON-0 economic-necessity gate (after the owner approves its freeze), and do not purchase
the remaining 60 sessions.**

* If the gate excludes ρ₆₀ ≥ 0.104: **STOP** the aggressive order-flow research line.
* If it does not: reassess completing F1/F2 at $22 with a concrete economic rationale.

Nothing was downloaded, no outcome was unlocked, and protected 2022–2026 data was untouched. Spend remains Stage A's
$5.90; Aurum's cumulative worst case is about $25.00.

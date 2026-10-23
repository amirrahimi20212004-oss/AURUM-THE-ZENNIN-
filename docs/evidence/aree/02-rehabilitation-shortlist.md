# AREE Deliverable 3 — Research Rehabilitation Shortlist

Five historical hypotheses with the strongest case for more work. Each
was chosen because its failure is **not** cleanly "no predictability":

- **Diagnosis A, sound test:** stays archived. That covers Trend
  Pullback, ORB, the forced flows, OHLC state features, H2-as-reversion,
  H3, and the session fair-price reversion.
- **Diagnosis L, K, G or E:** may outlive its implementation.

**Selection criteria** (brief, Phase 10):
- mechanism strength;
- evidence quality;
- data;
- information gain;
- independence from the others;
- cost of the next test.

**What was weighed and not shortlisted:**
- **SESSION_NY_DRIFT (S07).** Never failed statistically, and its cost
  was configured, not measured. But it is most plausibly long-only
  intraday beta. Runner-up.
- **TSMOM (S11).** Underpowered (0.155), but killed on FTMO by financing,
  and futures firms forbid overnight holding.
- **The M105 census families (S10).** Re-enter one at a time through the
  paper pipeline (03), not as a census.

---

## 1. AUR-S14 OPEN_DRIFT — the pilot (Deliverable 5)

| | |
|---|---|
| What failed | Fails Holm (repaired P912: 0.11 / 0.72). 55% of summed R from 2018. Ex-top-1% mean −0.003 R. GER40 transfer weak (t 1.21). The FTMO cost is unmeasured against a 3.29 bp break-even. |
| Why still worth it | Positive in every period, gross and base. It beats random direction (p 0.009). Both timing controls are negative (yesterday's direction, the midday clock), which is the mechanism's predicted shape. The failure is **power (K) and cost uncertainty (E)**, not absence (A). And it has **never had its own conditional research**: the burger-shop question has not been asked of it. |
| Data | LSE SPY/QQQ 1-minute, 2005–2026, real volume. Readable: 2008–2022. Consumed: 2023-01 → 2026-09. Reserved and never read by this family: 2005–2007. |
| Conditional variables | Volatility regime (the 2018 concentration suggests it). Opening volume (information-flow intensity). Gap alignment (an ORB-sibling prior). Signal strength and path consistency. Turn of month, opex. SPY/QQQ agreement. |
| Smallest useful next experiment | **S01** (frozen, `04`): 31 pre-entry cells, explore 2008–16 → check 2017–22, Holm, matched random abstention, conservative-cost total-return gate. |

## 2. AUR-S20 MONTH_END_REBAL — balanced-fund rebalancing

| | |
|---|---|
| What failed | FAIL under P903's registration. **The registration failed, not the market:** a 100-cluster-per-split guard made monthly out-of-sample cells unreadable by construction, and the control (GLD−TLT) shared the TLT leg with the treatment. |
| Why still worth it | It is the strongest sign-consistent signal in P904: discovery t 3.95; SPY−TLT 3.08 beat the global 48-cell ceiling of 2.87; validation +1.90; holdout +3.56 (read after the verdict). It now has an **independent published mechanism**: Harvey, Mazzoleni & Melone (2025), *The Unintended Consequences of Rebalancing* (NBER w33554, SSRN 5122748). It has a named payer: pension, target-date and sovereign funds. |
| Data | LSE SPY, QQQ, TLT, IEF from 2005. No futures before 2016. |
| Conditional variables | Size of the month-to-date equity−bond gap (dose response; the paper's threshold rule). Quarter-end vs month-end (the paper predicts stronger at quarter-end). Volatility regime. |
| Smallest useful next experiment | **Preregister a monthly-appropriate test** on 2008–2022: an event-level t over months with Newey–West SE, and a dose-response slope. Controls that share **no leg**: a mid-month placebo window, and a gold−cash pair. Then confirm on **2005–2007 (reserved, needs an ADR-0016 human unlock)** and on forward months. **Prop caveat (N):** about 12 events a year, held overnight. That is FTMO-style only, a slow overlay rather than a payout engine. |

## 3. "Extreme morning moves continue" — the mirror of AUR-S15

| | |
|---|---|
| What failed | H2 bet on reversion after a ≥1.5×M20 90-minute move and lost: −0.103 R (t −2.59). It was worse than random direction (p 0.998) and negative in 9/9 cells and both instruments. |
| Why still worth it | The failure is informative. **Continuation, not reversion, is the consistent fact.** It agrees with OPEN_DRIFT and with Gao, Han, Li & Zhou (2018). P911 and P912 both parked it (E2) as a new hypothesis that needs data not used in P911. |
| Data | LSE SPY/QQQ 1m. The P911 calendar on CFDs is seen. SPY/QQQ 2008–2022 is a **different instrument** for this rule. 2005–2007 is reserved. |
| Conditional variables | Size of the displacement. Whether the morning move agrees with the 09:35 direction (overlap with S14 must be measured, not assumed). Volatility regime. |
| Smallest useful next experiment | Preregister the inverted rule unchanged (k = 90, θ = 1.5, enter with the move, stop 0.5×D20, exit 15:55) on SPY/QQQ 2008–2022. Report its **correlation with S14's daily P&L**: if > 0.5 it is the same bet, not a second edge. |

## 4. AUR-S17 GAP_FADE on exchange-traded ETFs

| | |
|---|---|
| What failed | Never run. P911 scored it 19/27 and dropped it because a CFD quote stream has no real exchange gap (a 23-hour session). |
| Why still worth it | **That objection does not apply to ETFs**, which have a true close-to-open auction gap. The mechanism (overnight over-reaction, liquidity provision at the open) is distinct from continuation. The H2/S14 continuation evidence gives a **directional prediction**: fading should fail. A clean test is informative either way. |
| Data | LSE SPY/QQQ 1m. The exchange close and open are in the bars. |
| Conditional variables | Gap size relative to D20. Overnight news proxies (gap vs ES overnight range, futures 2016+). Day of week (weekend gaps). |
| Smallest useful next experiment | One preregistered rule: fade gaps ≥ 0.5×D20 at 09:31; target the prior close; stop 0.5×D20; exit 10:30. Explore 2008–16, check 2017–22, base and conservative costs. It shares the S01 harness, so the cost is about a day. |

## 5. AUR-S03 FAILED_BREAKOUT on gold (DOC-24) — deferred behind PEI-Q1

| | |
|---|---|
| What failed | Never tested on its own market. The only relative, P911 H3 on US indices, was rejected (gross ≈ 0). |
| Why still worth it | Of Aurum's founding strategy specs, it is the one never confronted with data. Gold is a dealer market where M83 showed quote-process effects, so stop-run mechanics could differ from exchange-traded indices. It is the cheapest way to close the founding-spec chapter honestly. |
| Data | LSE XAU/USD candles from 2006; GC.F futures 2016+. |
| Conditional variables | Session (Asia/London/NY). Distance of the sweep beyond the level, in ATR. Time since the level formed. Volatility regime. |
| Smallest useful next experiment | **Blocked by isolation, on purpose.** Gold intraday overlaps PEI-Q1's London-fix window, so testing it now risks contaminating PEI-Q1. Proceed only after PEI-Q1 publishes its boundary. Then exclude the fix windows (10:30 and 15:00 London) structurally, the way `lse.guard` excludes reserved data. |

---

## Shortlist ranking

| rank | candidate | mechanism | evidence | data | info gain | independence | next-test cost |
|---|---|---|---|---|---|---|---|
| 1 | S14 OPEN_DRIFT conditional | medium | INCONCLUSIVE, positive everywhere | yes | high | — | built (S01) |
| 2 | S20 MONTH_END_REBAL | **strong (named payer, published)** | strong sign, defective registration | yes | high | high (calendar, cross-asset) | low |
| 3 | Morning-move continuation | medium | strong negative of its mirror | yes | medium | **low vs S14** | low |
| 4 | Gap fade on ETFs | weak–medium | none (untested) | yes | medium (predicted to fail) | medium | low |
| 5 | Failed breakout, gold | weak | none on gold | yes | low–medium | high | blocked (PEI-Q1) |

**Review flag (RE-15, 2026-10-22).** Candidates #2–#4 have unfrozen
preregistrations, and each is flagged for review against the suspected
P910-X defect. Its power section must not let a higher cost make it look
adequate (ledger §D N-001). #2 is the most exposed (~12 events a year).
#1 was audited on its completed S01 run: no violation.

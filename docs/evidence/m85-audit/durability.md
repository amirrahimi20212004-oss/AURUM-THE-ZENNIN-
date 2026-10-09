# M85 PHASE 3 — EVIDENCE DURABILITY

Every surviving claim, classified by **kind** and ranked by **durability**:
**1 = likely permanent**, **5 = likely to change with new data**.

The classification matters because the five kinds fail for different reasons.
An arithmetic fact fails only if the arithmetic is wrong. A data fact fails if
the data is re-ingested differently. A statistical fact fails if the sample was
unrepresentative. An economic fact fails if costs change. An interpretation
fails if someone thinks harder.

## Durability 1 — Arithmetic facts (would require a mathematical error to overturn)

| Claim | Kind | Why permanent |
|---|---|---|
| A label carrying −C_t and a feature carrying +C_t as a difference must correlate negatively | Arithmetic | A property of subtraction. No market data can contradict it. |
| 10 of 10 feature IC signs predicted from source formulas alone | Arithmetic | The prediction was made **before** results were consulted and is re-derivable from `intelligence/features.py` without any data |
| Break-even win rate = 1.193/(1.750+1.193) = 40.54% | Arithmetic | Given the two measured payoffs, this is division |
| Required IC = friction / (sd(y) × E[z\|decile] × ATR) | Arithmetic | A definition, not a finding |
| Break-even needs 18×–357× more explained variance | Arithmetic | Follows from the above and the measured IC |
| More states shrink SE as 1/√n, moving the gap from 17.4σ to 39.4σ | Arithmetic | Sampling theory |
| The affordable horizons need 20–244 years | Arithmetic | Ceiling ∝ 1/√n, inverted |

**Seven claims at durability 1.** These survive a doubled corpus, a new vendor,
a different instrument, and a hostile reviewer with unlimited budget. They are
the programme's bedrock, and notably **none of them is about gold**.

## Durability 2 — Data facts (would require the data itself to be wrong)

| Claim | Kind | Durability | Note |
|---|---|---|---|
| Volume is populated on all 247,737 XAU/USD 5m candles; used in zero analyses | Data | **1** | Direct query; re-runnable in one second |
| `volume_semantics = 'unknown'`, `metadata_version = 'v1-unverified'` | Data | **1** | Direct query |
| Daily candles cannot be built: 538 windows considered, 0 built | Data | **2** | Would change only if the vendor's hourly coverage or the 17:00 NY boundary convention changed |
| `bid`/`ask` are absent from `HistoricalBar`, L1 and L2 | Data | **1** | Source audit |
| No economic calendar module exists in the source tree | Data | **1** | Source audit |
| Regime reconstruction: 97.1% coverage, 0 definite-vs-definite conflicts, byte-identical on re-run | Data | **2** | Deterministic given the same engine and inputs |
| 6 of 13 features are rearrangements of C_t | Data | **1** | Source audit |

## Durability 3 — Statistical facts (would change if the sample were unrepresentative)

| Claim | Kind | Durability | If the corpus doubled tomorrow |
|---|---|---|---|
| **Unconditional drift is positive at every horizon** | Statistical | **3** | Point estimate would move; sign is well-determined over 2021–2024 but is a property of *this period*, not of gold. A bear half-decade flips it. |
| **Relabelling destroyed 78% of the effect while the baseline moved <0.3%** | Statistical | **1** | This is a *delta between two measurements on the same corpus*. Doubling the corpus re-runs both sides and the ratio holds. |
| **0 of ~1,020 (then 0 of 130) conditional cells beat the pre-registered bar** | Statistical | **2** | More cells would be tested; the bar is size-matched, so the null scales with them |
| **EUR/USD reproduces XAU/USD to 3 d.p. at h=3** | Statistical | **2** | Two independent instruments, 500k+ states, four years. Would need both to move together to break. |
| **Non-monotone decile profile, 4 of 9 descending steps** | Statistical | **2** | A shape, measured on 243,676 states across three instruments |
| **Sign reversal in `london_ny_overlap`, n=38,404** | Statistical | **3** | n is large but the effect is near zero; a doubled corpus could move it either side of zero |
| **Market-type sign reversal (OTC vs exchange)** | Statistical | **4** | Rests on **one** exchange-traded instrument, n=67,056, two sessions. A second index could overturn it. |
| **NAS100's sign flips under ATR normalisation** | Statistical | **2** | Same rows, same feature, two normalisations — a property of that series |
| **Seven of seven crossing cells below their noise ceiling** | Statistical | **2** | The ceiling falls as 1/√n; doubling moves it by only √2 |
| **5m h=72 control at 1.05× its ceiling** | Statistical | **4** | It sits *at* the floor. A doubled corpus resolves it either way — this is the single most sample-sensitive surviving claim |
| **~46% of stops overshoot by ≥0.15R** | Statistical | **2** | Replicated on two independent samples (45.7%, 46.5%) at 193 losses |
| **Stop overshoot = 41.1% / 96.1% of net loss** | Statistical | **3** | The *fact* of overshoot is durable; the *share of loss* depends on the loss population |
| **Trend Pullback expectancy −0.335R; win rate 29.2%** | Statistical | **4** | 130 trades. Small. Survives because the conclusion drawn from it (below break-even even with perfect execution) has a 4.1pp margin |
| **The effect tracks lag-1 return autocorrelation; NAS100 is positive and reverses** | Statistical | **3** | The categorical cross-market-type prediction is durable; the k=5 session correlations are not |

## Durability 4 — Economic facts (change when costs change)

| Claim | Kind | Durability | Note |
|---|---|---|---|
| Nothing is within 2× of measured friction at any measurable horizon | Economic | **3** | Fails only if friction falls dramatically — and Phase 7 of M84 showed that even zero spread leaves 1.66× at h=12 |
| Friction is 0.25 price units | Economic | **5** | **0.15 of it has never been measured.** The most fragile surviving number in the programme |
| The feature contributes 15% of the NY bottom-decile drift; the session 85% | Economic | **2** | A decomposition of measured quantities |

## Durability 5 — Interpretations (change when someone thinks harder)

| Claim | Kind | Durability | Note |
|---|---|---|---|
| The surviving effect is a property of the **quote process**, not the market | Interpretation | **3** | Best-supported interpretation in the programme — a prediction stated in advance and confirmed categorically — but still an interpretation. Direct proof needs quotes. |
| Aurum measures itself reliably and the market unreliably | Interpretation | **2** | The trust scoreboard partitions perfectly; hard to see how it reverses |
| 7 of 15 failures were Measurement | Interpretation | **4** | Attribution requires judgement; a different auditor could move two or three |
| Decision: stop market-edge discovery | Interpretation | **3** | Follows from the arithmetic, but it is a decision, not a fact |

## Which surviving findings would still hold if the corpus doubled tomorrow?

**Hold with near-certainty (durability 1–2): 24 of 43.**
Every arithmetic fact, every data fact, the relabelling delta, the
cross-instrument replication, the non-monotonicity, and the execution
measurements.

**At risk (durability 4–5): 6.**
The market-type reversal (one instrument), the 5m h=72 control at 1.05× (sitting
*on* the floor), Trend Pullback's 130-trade statistics, the Measurement
attribution count, and — most of all — **the 0.15 assumed spread**.

**The asymmetry that matters:** doubling the corpus would *strengthen* the
programme's conclusion, not weaken it. The findings at risk are individual
observations. The conclusion rests on the durability-1 arithmetic, and the
arithmetic moves the wrong way for anyone hoping for an edge: more data narrows
the error bar around an effect already 18×–357× too small.

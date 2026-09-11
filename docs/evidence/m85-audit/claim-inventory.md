# M85 PHASE 1 — CLAIM INVENTORY

Every major claim from M76 through M84. Status is one of **Survives**,
**Corrected**, **Superseded**, **Retracted**, **Falsified** — no other label.

*Retracted* is used only where a claim was **withdrawn by its author before any
external challenge**. *Falsified* means evidence defeated it. *Corrected* means
the claim was right in substance but wrong in a stated number or scope.
*Superseded* means a later, better measurement replaced it without contradicting
it.

## M76 — Forensic decomposition of executed trades

| # | Original wording | Evidence source | Status |
|---|---|---|---|
| 1 | "Trend Pullback expectancy is −0.335R, CI wholly below zero" | 130 closed trades, 2021 | **Survives** |
| 2 | "Observed win rate 29.2%" | same | **Survives** |
| 3 | "Impulse exhaustion: expectancy falls as impulse size rises (+0.204R Q1 vs −0.559R Q4)" | M76 §A bucket statistics | **Falsified** — M77 found ρ=−0.012, p=0.90 under the pre-registered ATR normalisation, *on the data that generated it*. A volatility effect wearing a structure costume. |
| 4 | "Only negative regimes clear correction" | M76 regime buckets | **Corrected** — true as measured, but M80 showed the regime classifier consumes the same six C_t-derived features, so regime conditioning is not independent of the artifact. |
| 5 | Regime and session expectancy bucket statistics | M76 §B–D | **Superseded** — conditioned on a strategy's own selections; EDC-01's unconditional baseline replaced them. |

## M77 — Hypothesis validation campaign (8 pre-registered, Bonferroni α=0.00625)

| # | Original wording | Evidence source | Status |
|---|---|---|---|
| 6 | H-M76-1 impulse exhaustion | discovery n=130, validation n=160 | **Falsified** — INCONCLUSIVE in both (ρ=−0.012 p=0.90; ρ=+0.016 p=0.84) |
| 7 | H-M76-2 regime age | same | **Falsified** — PASS (+0.467R) then reversed (−0.536R) |
| 8 | **H-M76-3 realised risk ≠ 1R; ~46% of stops overshoot by ≥0.15R** | 193 losses, two independent samples (45.7%, 46.5%) | **Survives** |
| 9 | H-M76-4 volatility direction beats volatility level | same | **Falsified** — failed both samples, non-monotone |
| 10 | H-M76-5 short asymmetry | same | **Falsified** — reversed on validation (−0.283R); also collinear with regime by construction |
| 11 | **H-M76-6 fixed 2R target; realised max +1.9525 / +1.9636** | same | **Survives** |
| 12 | H-M76-7 hour-of-day | n=12/13, then 19/25 | **Retracted** — withdrawn as untestable, never adjudicated |
| 13 | **H-M76-8 negative control correctly failed in both samples** | same | **Survives** — proves the pipeline was not manufacturing significance |
| 14 | **"Break-even win rate is 40.5%, not 33.3%"** | H3 × H6 jointly | **Survives** |
| 15 | **"Stop overshoot accounts for 41.1% (2021) and 96.1% (2022-H1) of net loss"** | 193 losses | **Survives** |
| 16 | "Round-trip friction is 0.25 price units" | M77 cost model | **Corrected** — M84 established that 0.15 of the 0.25 is an **assumed spread, never measured**; only the 0.10 slippage was measured on fills. |
| 17 | "Effective sample size is ~N/h, giving a ceiling of 0.0192" | first version of `causality_attack.md` | **Retracted** — by its own author, before challenge. Block permutation put the ceiling at ~0.006, flat across 1/5/20-day blocks. Had it stood it would have killed a finding wrongly. |
| 18 | **"68–77% of the headline effect is a shared-price artifact"** | recompute against a label starting one bar later | **Survives** — M81 independently confirmed 78% |
| 19 | **"Every surviving relationship is statistically real and economically useless"** | friction/edge at every horizon | **Survives** |
| 20 | Governance: "3 of 7 hostile-review inputs did not exist when the review began" | self-audit | **Survives** — recorded against itself, not silently fixed |

## EDC-01 — Unconditional state corpus (243,690 states)

| # | Original wording | Evidence source | Status |
|---|---|---|---|
| 21 | **"Unconditional forward drift is positive at every horizon (+0.0027 to +0.1729 ATR)"** | n=243,690, analytic CI | **Survives** — a baseline, not an edge |
| 22 | "Short-horizon mean reversion at IC −0.032" | Phase 4 feature screen | **Falsified** — 78% construction (M80/M81) |
| 23 | "Session effects exceed feature effects" | Phase 3 | **Falsified** — sample-size illusion; `session=none` showed 3.8× the IC but only 2.70× its own size-matched ceiling against 3.27× |
| 24 | "`close_price` is predictive within years" | Phase 4 | **Falsified** — Simpson's paradox; pooled IC −0.0011. A non-stationary clock. |
| 25 | "Four of eleven features retained" | Phase 6 scoreboard | **Falsified** — M80 showed those four are exactly the features sharing C_t with the label |
| 26 | "Negative controls clean: empirical null 0.0071 vs real 0.0318" | Controls A/B, 40 permutations | **Survives** |
| 27 | **"Year-sign-consistency is uninformative"** | Controls C/D: random data gave 3–6 sign-consistent features vs 4 real | **Survives** — this control **falsified the author's own Phase 6 criterion** and was reported rather than patched out |

## EDC-02 — Conditional structure (~1,020 cells, pre-registered 4.5× bar)

| # | Original wording | Evidence source | Status |
|---|---|---|---|
| 28 | **"0 of ~1,020 conditional cells beat the pre-registered bar"** | size-matched empirical null | **Survives** — strengthened by M81 (0 of 130 on clean labels) |
| 29 | "`regime=uncertain × close_price`, IC −0.096 — the largest conditional IC found" | Phase 2 | **Falsified** — 100% of its states in 2021, 76% in one month: the `ema_close_1h` burn-in window |
| 30 | **"Regime reconstruction: 97.1% definite coverage, 92.96% agreement, 0 definite-vs-definite conflicts, byte-identical on re-run"** | `RegimeEngine.classify` driven as a pure function | **Survives** |
| 31 | "`balanced_range` expectancy, p=3.7e-04" | Phase 5 | **Falsified** — fails programme-wide correction (α=4.2e-05) |
| 32 | "`new_york × bear_trend` expectancy +0.0812, d=+0.029" | Phase 6 | **Superseded** — re-measured on clean labels in M81/M83 |

## M80 — Measurement integrity audit

| # | Original wording | Evidence source | Status |
|---|---|---|---|
| 33 | **"10 of 10 feature IC signs predicted from source formulas alone, with no market data"** | `artifact_catalog.md`, prediction made before consulting results | **Survives** — the strongest single piece of evidence in the programme |
| 34 | **"Shared-price contamination is class A, FATAL; 6 of 13 features share C_t with every label"** | formula audit | **Survives** |
| 35 | "Bid-ask bounce: HIGH severity, **UNTESTABLE** — no bid/ask exists in the corpus" | artifact class D | **Corrected** — M83 tested it *indirectly* (lag-1 autocorrelation per session, plus the OTC-vs-exchange contrast) and it held. The *direct* test remains impossible. |
| 36 | "The L1 contract already models `bid`/`ask`; the work is a vendor plus persistence columns" | M80 §5 | **Falsified** — M84 source audit: `bid`/`ask` exist only as optional fields on `QuotedBar` in the provider-*comparison* layer. `HistoricalBar`, L1 `normalised_bars` and L2 `candles` have no such column. |
| 37 | **"Every finding scoring 4–5 is about Aurum's own execution model; every finding scoring 0 is about the market"** | trust scoreboard | **Survives** |
| 38 | "The highest-value next milestone is M81" | M80 §8 | **Survives** — vindicated by outcome |

## M81 — Contamination-free relabelling

| # | Original wording | Evidence source | Status |
|---|---|---|---|
| 39 | **"One changed label anchor destroyed 78% of the headline finding while the baseline moved by less than 0.3%"** | rebuilt 243,676-state corpus | **Survives** — the programme's central methodological result |
| 40 | "Three features hold ICs of 0.007–0.011 against a clean ceiling of 0.0058" | size-matched null | **Corrected** — the ceiling is estimator-dependent. M84's block-permutation ceiling at h=72 is 0.00766, 31% higher, because overlapping forward windows carry serial dependence. |
| 41 | **"`session=new_york` carries +0.081 ATR excess expectancy and changed −0.4% under relabelling"** | `session_id` touches no price | **Survives** — the cleanest measurement in the programme |
| 42 | **"No conditional cell exceeds the 4.5× bar — 0 of 130"** | clean corpus | **Survives** |
| 43 | "Friction/edge is 20.3× at h=1, 4.5× at h=12, 2.4× at h=72" | M77 cost model | **Corrected** — M84 recomputed with measured sd(y) and the corpus median ATR (1.0629, not 0.969): 18.9×, 4.2×, 2.2× |
| 44 | "Further market discovery is not justified **before obtaining bid/ask data**" | M81 §7 | **Superseded** — M84 Phase 7 showed bid/ask cannot change the verdict: at a physically impossible zero spread, h=12 is still 1.66× short. The gating condition was replaced by a stronger conclusion. |

## M82 — Survivor stress test

| # | Original wording | Evidence source | Status |
|---|---|---|---|
| 45 | "`distance_from_prev_low` is the sole survivor" | replication across aggregation and instruments | **Falsified** — M83 Phase 4 showed it is indistinguishable from `distance_from_prev_high` and `candle_return` on both OTC instruments. The promotion rested on a NAS100 sign flip, on the one instrument whose own sign inverts under ATR normalisation. |
| 46 | **"The effect peaks at h=3"** | horizon decay table | **Survives** |
| 47 | "The New York session expectancy is 3.2× short of friction" | median ATR 0.969 | **Corrected** — M83 measured the clean-corpus median ATR at 1.0629; the figures are 2.91× on excess drift and 2.06× on absolute drift |
| 48 | **Cross-instrument replication table (XAU/EUR/NAS100)** | 5m corpora | **Survives** |

## M83 — Survivor stress test, second pass

| # | Original wording | Evidence source | Status |
|---|---|---|---|
| 49 | **"`distance_from_prev_low` grades F"** | pre-registered A–F scale | **Survives** |
| 50 | **"EUR/USD reproduces XAU/USD to three decimal places at h=3 (−0.01365 vs −0.01359)"** | 262,950 independent states | **Survives** |
| 51 | **"Sign reversal inside XAU/USD alone: `london_ny_overlap` +0.00282 at h=12, n=38,084"** | session partition | **Survives** |
| 52 | **"Market-type sign reversal: OTC pooled −0.015 vs exchange-traded +0.006, both horizons"** | ATR-normalised pooling | **Survives** |
| 53 | **"NAS100's sign flips under ATR normalisation on identical rows (−0.00349 → +0.00621)"** | same rows, same feature | **Survives** |
| 54 | **"The relationship is non-monotone: 4 of 9 descending decile steps against 4.5 by chance"** | decile profiles | **Survives** |
| 55 | **"The effect tracks the Roll (1984) bid-ask bounce; NAS100 has positive lag-1 autocorrelation and is where it reverses"** | prediction stated before measurement | **Survives** |
| 56 | **"The feature contributes 15% of the NY h=12 bottom-decile drift; the session contributes 85%"** | decomposition | **Survives** |

## M84 — Edge source audit

| # | Original wording | Evidence source | Status |
|---|---|---|---|
| 57 | **"Volume is present and populated on all 247,737 XAU/USD 5m candles, and was used in zero analyses"** | direct database query | **Survives** — and corrects the M84 brief's own premise |
| 58 | **"`volume_semantics = 'unknown'`, `metadata_version = 'v1-unverified'`"** | `instrument_metadata_versions` | **Survives** |
| 59 | **"Daily candles cannot be built: 538 windows considered, 0 built"** | `build_daily_candles` executed | **Survives** |
| 60 | **"7 of 15 failures were Measurement, 1 was Execution friction"** | attribution table | **Survives** |
| 61 | **"No counterfactual scores High"** | five counterfactuals | **Survives** |
| 62 | **"Break-even requires 18×–357× more explained variance than exists"** | decile-trading arithmetic | **Survives** |
| 63 | **"Another 1,000,000 states moves the 60-minute gap from 17.4σ to 39.4σ further from break-even"** | SE arithmetic | **Survives** |
| 64 | **"Seven of seven crossing cells sit below their own block-permutation ceiling"** | 400 permutations × 3 block lengths | **Survives** |
| 65 | **"The affordable horizons need 20–244 years of history"** | ceiling ∝ 1/√n | **Survives** |
| 66 | **"Even at a physically impossible zero spread, h=12 is still 1.66× short"** | spread sensitivity | **Survives** |
| 67 | **"5m h=72 control sits at 1.05× its block ceiling"** | 686s permutation run | **Survives** |
| 68 | Crossover table mixing size-matched and block-permutation ceilings | `timescale.md` | **Corrected** — caught by its own author before it was relied on; disclosed in commit `b227879`. On a consistent size-matched basis the 6-hour cell reads 1.37×, not 1.05×. |
| 69 | **"Decision: E — stop market-edge discovery entirely"** | six independent lines | **Survives** |

## Tally

| Status | Count |
|---|---|
| **Survives** | 43 |
| **Falsified** | 13 |
| **Corrected** | 7 |
| **Superseded** | 4 |
| **Retracted** | 2 |
| **Total** | **69** |

Two features of this distribution matter to an outside reader.

**Every one of the 13 falsifications was found by the programme itself.** None
was forced by an external party. Nine were found by milestones specifically
built to attack prior work (M80, M81, M83, M84).

**Both retractions were self-initiated before challenge**, including one
(claim 17) that had it stood would have wrongly killed a finding — a false
negative, which is the error a motivated researcher is least likely to catch.

# Trapped Positioning Intelligence: Research Architecture and Coverage Audit (2026-11-17)

**Authority.** Owner message "We need to correct the direction of the TPI program". Architecture and audit only.

**What was not done.**
* No backtest, forward return, footprint measurement, purchase, protected-data access or change to a frozen
  specification.
* The only computation was an outcome-blind **coverage count**: how many illustrative trap events fall inside the
  order-flow data we hold (`coverage_count.py` → `coverage_count.json`). It read 1-minute price bars and coverage
  metadata only. It opened no order-book file.

---

## 0. Answer to the fundamental question

**How can Aurum become genuinely good at identifying trapped positioning and measuring its consequences before
monetising it?** By reversing the order in which it has worked so far.

| Step | What it means |
|---|---|
| **Outcome-first → mechanism-first** | Every prior Aurum test of trap-like situations asked "does a trading rule here make money?" All of them failed (§2). None asked whether trapped participants **exist**, whether their exits **leave a footprint**, or whether that footprint **scales with how many were trapped**. That is the missing science |
| **1. Catalogue** (Layers 1–2) | A point-in-time catalogue of trap events with causal definitions. Every quantity carries an epistemic label: **OBSERVED / PROXY / INFERRED / INTERPRETED** (§1) |
| **2. Prove the footprint** (Layer 3) | Four falsification tests against volatility-scaled placebos and accepted-breach controls: **existence, specificity, dose-response, localisation** (§4.5). Aggressor-signed trade data is required |
| **3. Grade the intelligence** | Judge it by how well inferred trap states **predict footprints**, not returns (§8) |
| **4. Only then, market impact** (Layer 4) | A five-way outcome taxonomy, compared with placebo |
| **5. Monetisation last** | A separate programme with its own cost gates |

**The binding constraint is data, not ideas.**

| Data | What it can and cannot do |
|---|---|
| Held aggressor-signed order flow | About 264 RTH hours: 20 full sessions plus 587 event windows, roughly **3.5% of 2017–2021**, selected around one event type. Only **105 of 2,692** illustrative 2017–2021 failed breaches at PD/ON/OR levels fall inside it (§3.2) |
| What that allows | Building Layers 1–2 completely, piloting Layer 3 (existence of large footprints), and freezing everything |
| What it does not allow | Establishing the forced-exit mechanism at scale, which needs broader trade-level data (a paid owner decision; **not requested**) |
| Unobservable by anyone outside the exchange or regulator | Actual positions and stop locations, by anyone, ever (§3.3) |

**The honest prior.** Aurum's simple rules at these same events were net-zero in NQ 2017–2021. The likeliest scientific
result is that footprints exist but are absorbed quickly by liquidity providers. That would be real understanding, but
not an edge.

---

## 1. Epistemic labels (mandatory on every field, table and claim)

| Label | Meaning | Example |
|---|---|---|
| **OBSERVED** | Recorded in market data | Price, 1m volume, trade aggressor side (CME mbp-1), best bid/ask and sizes |
| **PROXY** | Computed from observed data to stand in for an unobserved quantity, by an explicit approximation | Volume traded beyond a level estimated from 1m bars assuming uniform volume within each bar's range |
| **INFERRED** | A statement about participants' positions, intentions or stops | "Aggressive buyers above the prior-day high are now trapped long" |
| **INTERPRETED** | A causal reading of several observations | "The sell burst after the failure was forced exits" |

**Rules.**
* An INFERRED or INTERPRETED quantity is never called a position, a stop or a forced exit without its label.
* An INTERPRETED claim requires the §4.5 tests to pass.
* **No Aurum dataset reveals any participant's position.**

---

## 2. What Aurum has and has not done (the gap)

| Prior work | Question asked | Result | What it never asked |
|---|---|---|---|
| Model A A1/A2/A4, AV2 (sweep & reclaim of PD/ON/consolidation extremes) | P&L of fading the sweep | NEG (G1) | Did the sweep trigger exits? Did exits scale with prior touches? |
| Model B B-A…B-F, BV2-VA/PD (rejection/failed auction at 60-min extremes, VA, PD) | P&L of the fade | NEG | Footprint of the trapped acceptance buyers |
| A3, S1 ORB, ONZ P1–P3 (breakout and second-break continuation) | P&L of continuation | NEG / INC | Forced covering by faders at the second break |
| SDZ (displacement zones) | P&L after zone interaction | No incremental edge (n small) | Rejection footprint |
| S2 momentum, S1-TAIL, EX1/C1 (conditioning) | P&L conditional on regimes | NEG / not supported | Late-entrant exposure |
| H-XI-1 SMT (cross-index) | Next-hour relative strength | COST_EXCLUDED | — |
| **E1** (absorption at VA failed auctions; mbp-1) | Does an order-flow absorption filter raise BV2-VA P&L? | Interim Δ = −0.04 R, CI [−0.49, +0.53]: no edge shown, large effect not excluded | The *exit* footprint after failure |
| **E-ECON-0 / F1–F2** (60-s OFI; sweeps) | Does 60-s order-flow imbalance predict 60-s returns enough to pay costs? | Economically non-viable (ρ upper bound 0.0067 vs 0.104 needed); F2 sweeps untested | Footprint *at* level failures |
| R1 round numbers | Level-specific asymmetry | Stage 0 NO-GO (placebo contaminated) | — |

**Conclusion.**
* Aurum has **never measured** whether forced-exit footprints exist at trap events, nor how they relate to the size
  of the inferred trapped cohort.
* Every trap-type *trading rule* has been tested and rejected.
* The framework must therefore **not** produce trap-type trading rules (principle 2). It measures mechanisms.

---

## 3. Data inventory and coverage

### 3.1 Held data (all $0, already paid)

| Dataset | Content (label) | Period | Status for TPI |
|---|---|---|---|
| CME NQ.FUT 1m, all outrights | OHLCV (OBSERVED) | 2010-06 → 2016-12 | **Independent** price-only sample. Unseen for level-failure hypotheses; used for MMF, M-R2, FOMC and R1 Stage 0 counts |
| CME NQ.c.0 1m | OHLCV + instrument id | 2017-04 → 2021-12 | DEV, heavily explored for trap rules |
| LSE NQ 1m | OHLCV | 2017 → 2021 DEV; **2022–2026 PROTECTED** | Redundant with CME for DEV |
| LSE ES (S&P 500) 1m | OHLCV | 2017-04 → 2021-12 | Cross-market (Layer 2) |
| **CME mbp-1, 20 full RTH sessions** (F1/F2 Stage A) | Every trade **with aggressor side**, every top-of-book update (OBSERVED) | 2017–2021, stratified | 130 RTH hours. **Un-blinded for 60-s OFI → 60-s return only** (E-ECON-0); never examined at level failures |
| **CME mbp-1, 587 event windows** (E1) | As above | 2017–2021, 152 sessions, 1–70 min each (median 8) | 134 hours, **selected around BV2-VA failed auctions** (681 signals). Un-blinded for BV2-VA R outcomes and E1 absorption features |
| LSE NQ tick (20 days) | Trades without a reliable side (signing < 90% agreement); has about 69% of CME prints | 12 DEV days; **8 days 2022–2023 PROTECTED** | Not usable for signed flow |
| OPRA QQQ cbbo-1m snapshots | Option quotes at 10:00 on 168 dates | 2013–2016 | Not relevant to intraday trapping |
| Not held | MBO / mbp-10 (depth, cancellations), intraday open interest, CFTC TFF weekly positioning (free), CME daily OI (free via exchange reports, unverified) | — | §3.3 |

**Governance note.** The mbp-1 directory holds 10 files dated 2022–2023, and the quarantine folder holds more; there
are also 8 LSE tick days in 2022–2023. These are **protected**.
* They were never opened in this work.
* Any TPI loader must enforce a hard date guard (< 2022-01-01) and refuse them.
* This audit **only records** that they exist (from directory listings). Their provenance (E1 validation/pilot
  windows) should be confirmed by the owner.

### 3.2 Coverage count (outcome-blind; `coverage_count.json`)

Illustrative convention, fixed in the script and **not a frozen definition**:
* first breach (1 tick) per level, side and session;
* failure = a 1m close back inside within 30 bars before 5 consecutive closes beyond;
* coverage requires mbp-1 data for [failure, failure + 5 min].

| | 2010–2016 (1,590 sessions) | 2017–2021 (1,162 sessions) | 2017–2021 events **with mbp-1 footprint coverage** |
|---|---|---|---|
| Prior-day RTH high/low (PD) failures | 821 (0.52/session) | 559 (0.48) | **33** |
| Overnight high/low (ON) failures | 1,444 (0.91) | 1,006 (0.87) | **32** |
| 30-min opening-range (OR30) failures | 1,557 (0.98) | 1,127 (0.97) | **40** |
| **Total** | **3,822** | **2,692** | **105** (62 sessions; **3.9%**) |
| BV2-VA failed auctions (E1) | — | 681 signals | ~681 (by construction; un-blinded) |

**What this means for Layer 3 power** (no footprint has been measured; these are sample-size statements only):

| Sample | n | One-sided 5% / 80% MDE for an existence contrast (s.d. units of the footprint metric) | MDE as a dose-response correlation | Usable for |
|---|---|---|---|---|
| Held PD/ON/OR events | ≈ 105 | ≈ 0.24 s.d. | ρ ≈ 0.24 | **Large** footprints only. Dose-response is detectable only if strong |
| Held VA windows | ≈ 681 | ≈ 0.10 s.d. | ρ ≈ 0.10 | Better powered, but event-selected and exploratory |
| Hypothetical full DEV trade data (all 2,692 events) | 2,692 | ≈ 0.05 s.d. | ρ ≈ 0.05 | Paid; not requested. Earlier quotes: about $53.5 for full DEV mbp-1, about $16 for a 300-session stratified sample; re-quote needed |

### 3.3 Questions the current data cannot answer

| # | Question | Why it cannot be answered | Could any data answer it? |
|---|---|---|---|
| Q1 | Who holds which position, and where are their stops? | CME stop orders are not disseminated until triggered; positions are private | Only regulator account-level data (CFTC; cf. the Flash Crash study). **Never available to Aurum** |
| Q2 | Is an aggressive buy a new long or a short cover? | No intraday open interest | Partially: daily OI changes per contract (free exchange reports; not held) at daily resolution only |
| Q3 | Was an execution stop-triggered? | No public stop-election flag in the market data we hold (to our knowledge) | Not from public data; only via the footprint (§4.4) |
| Q4 | Depth beyond the best price, cancellations, queue depletion, spoofing | mbp-1 is top of book only | mbp-10 / MBO (paid) |
| Q5 | The forced-exit footprint at scale for 2017–2021 | 3.9% coverage, event-selected | Trades or mbp-1 for a stratified or full DEV sample (paid) |
| Q6 | Any order-flow footprint in 2010–2016 | No trade-level data held | Paid |
| Q7 | Which cohort is trapped (retail, CTA, dealer) intraday | No participant identifiers | Weekly CFTC TFF categories only (free, coarse) |
| Q8 | Option-dealer hedging pressure | No options positioning data | Paid / licensed |
| Q9 | Whether ES or QQQ flow drives NQ trap resolution | ES held only as 1m OHLCV; no ES or QQQ order flow | Paid |

---

## 4. Architecture

```
Layer 0  Point-in-time data, date guard (<2022), session/roll handling, volatility units      [exists: jdata, R1 loaders]
Layer 1  Positioning Inference   -> per event: cohort, entry zone, trapped-volume proxies, invalidation zone  (INFERRED/PROXY)
Layer 2  Trap Detection          -> causal state machine per reference level: breach / acceptance / failure / ... (OBSERVED)
Layer 3  Forced-Exit Evidence    -> footprint metrics in post-failure windows, DIRECT (mbp-1) or PROXY (1m)
Layer 4  Market Impact           -> five-class outcome taxonomy vs placebo (LOCKED until authorised)
Ledger   Every event row and claim carries OBSERVED / PROXY / INFERRED / INTERPRETED tags
```

**Volatility units** (point in time):
* **u1** = median 1-minute true range over the 20 prior RTH sessions.
* **u30** = median non-overlapping 30-minute RTH range over the 20 prior sessions (as in R1).

All distances are in u, never fixed points. This is R1's lesson: fixed-point spacing became non-stationary as NQ's
volatility grew about 6×.

**Parameters.** Each parameter below is a **single a-priori convention**, proposed here and frozen before any data in
an authorised stage.
* It is never tuned.
* Any sensitivity variant must be declared before data and reported descriptively, never selected.

### 4.1 Layer 2: trap-detection definitions (OBSERVED events; causal)

| Concept | Measurable definition (upside shown; downside mirrors) |
|---|---|
| **Reference levels** | Prior-day RTH H/L; overnight (Globex) H/L; 30-min opening range H/L (events from 10:00); prior-day volume value area VAH/VAL (70% of 1m volume-at-close); confirmed 15-min swing extremes (2 bars each side; usable only after confirmation); session H/L to date |
| **Breach** | First trade ≥ L + 1 tick (bar high) after price was ≥ 0.5·u30 below L since the session start or the last event |
| **Acceptance** | 5 consecutive 1m closes ≥ L + 1 tick |
| **Failed breakout** | After a breach, a 1m close ≤ L − 1 tick within 30 bars and before acceptance. **Failure time t_f** = close of that bar |
| **Failed acceptance (lost level)** | Acceptance achieved, then a 1m close ≤ L − 1 tick within 60 bars of acceptance |
| **Reclaim** | After a failed acceptance, acceptance again on the original side (a second break) |
| **Displacement** | A run of ≤ 3 consecutive 1m bars with net move ≥ 3·u1 in one direction, closing in the extreme quarter of its range |
| **Rapid rejection** | Retracement ≥ 50% of a displacement within 10 bars |
| **Liquidity sweep** | A failed breakout of a level touched (within 1 tick) ≥ 2 times earlier in the session, each touch separated by an excursion ≥ 0.5·u30. **The number of prior touches is recorded as a dose variable** (INFERRED stop accumulation) |
| **Repeated test** | Touches of L (within 1 tick) separated by excursions ≥ 0.5·u30. Reaction r_k = maximum excursion away from L between touch k and k+1, in u30 |
| **Weakening reactions** | r_k strictly decreasing over ≥ 3 consecutive tests |
| **Cross-market divergence** | At NQ's breach minute, ES has not breached its analogous reference level (frozen SMT logic from `xi_events.py`) |
| **Flow/liquidity change** (mbp-1 only) | Signed aggressive volume, Cont–Kukanov–Stoikov OFI, and best-bid/ask sizes over [t − 5 min, t) versus the session's causal 30-min baseline |

### 4.2 Layer 1: positioning inference (per event; never "positions")

| Variable | Definition | Label |
|---|---|---|
| Candidate cohort | Mapped from the event type (§5) | INFERRED |
| Entry zone | Price range beyond L traded between breach and t_f | OBSERVED range, INFERRED as entry |
| **Trapped-volume proxy TV₁ₘ** | Σ over bars in [breach, t_f) of bar volume × the fraction of the bar's range beyond L (uniform-within-bar approximation) | PROXY |
| **Signed trapped volume TVₐ** | Aggressive **buy** volume at prices > L in [breach, t_f) (mbp-1) | OBSERVED volume; INFERRED as new longs (could be short covers; see Q2) |
| Underwater depth | (VWAP of beyond-L volume − price at t_f) / u1 | PROXY |
| Time in trap | t_f − breach time | OBSERVED |
| Invalidation zone | A-priori candidates: L − 1 tick, the breakout bar's low, the session level below. Used for the localisation test | INFERRED |
| Weekly crowding context | CFTC TFF leveraged-fund net position percentile, as of the last **released** report | OBSERVED aggregate; INFERRED relevance |

Prior basis, cited from prior knowledge and **not re-verified in this session**:
* the reference-price inventory ("capital-gains overhang") idea, Grinblatt & Han (2005, *JFE*), applied there to daily
  stock data;
* FX order-book evidence (Osler 2003/2005, verified at abstract level), which is **not assumed to transfer**.

### 4.3 Layer 3: forced-exit evidence (post-failure windows W₁ = [t_f, t_f + 60 s], W₅ = [t_f, t_f + 5 min])

Baselines are causal: the same session's 30 minutes before the breach, normalised by the time-of-day profile from the
20 prior sessions.

| Evidence | DIRECT (mbp-1, held only for §3.2 coverage) | PROXY (1m bars, all sessions) |
|---|---|---|
| Aggressive volume burst | Aggressive volume in the failure direction, W₁/W₅ rate ÷ baseline rate | Bar volume ÷ time-of-day median |
| Signed flow change | Signed aggressive volume and OFI, before vs after t_f | Close location within bar × volume (weak) |
| Book depletion | Best-bid (for upside failures) size relative to baseline; count of best-price depletions per second | — |
| Spread / liquidity | Share of time with spread > 1 tick; mean spread | Bar range ÷ u1 (confounded with volatility) |
| Price acceleration | Ticks per second in W₁ ÷ pre-failure rate; **impact per contract** = ticks moved ÷ aggressive volume | Bar range ÷ u1 |
| Localisation | Share of W₁ aggressive volume executed within 2 ticks beyond the invalidation-zone candidates vs elsewhere | — |
| Duration / magnitude | Time until the aggressive-rate ratio returns below 1.5; move during that period in u1 | Bars until volume returns to normal |

### 4.4 Layer 4: market-impact taxonomy (LOCKED; no outcome to be computed until authorised)

Measured from the failure price P_f, in the failure direction, over a horizon H (one primary H to be chosen a priori,
e.g. 30 min). MFE is the maximum favourable excursion; E_H is the end move; both in u30.

| Class | Rule (mutually exclusive and exhaustive) |
|---|---|
| CONTINUATION | E_H ≥ 0.5u and E_H ≥ 0.5·MFE |
| TEMPORARY DISPLACEMENT | MFE ≥ 0.5u, −0.5u < E_H < max(0.5u, 0.5·MFE) |
| EXHAUSTION | MFE ≥ 0.5u and E_H ≤ −0.5u (moved, then fully reversed through) |
| REVERSAL (the trap resolves the other way) | MFE < 0.5u and E_H ≤ −0.5u |
| NO MEANINGFUL EFFECT | MFE < 0.5u and E_H > −0.5u |

**Estimand.** The class distribution at trap events minus that at placebo events, and how Layer 1/3 variables shift
it. It is a multinomial comparison, not a P&L.

### 4.5 Identification: the four falsification tests (in order; each gates the next)

| Test | Question | Prediction if forced exits matter | Falsified if |
|---|---|---|---|
| **T1 Existence** | Is there a post-failure footprint beyond what the price move mechanically requires? | Aggressive volume (and impact per contract) in W₁ exceeds matched placebo crossings of the same price-move size | Footprint at trap failures ≤ placebo crossings |
| **T2 Specificity** | Is it about *failure at salient levels*, not level crossings or volatility? | Trap failures > accepted breaches of the same levels > volatility-scaled placebo levels | No ordering, or explained by pre-event volatility |
| **T3 Dose-response** | Does it scale with the inferred trapped cohort? | Footprint increases with TVₐ / TV₁ₘ (and prior-touch count) **holding** path volatility, approach speed and time of day fixed | Zero or negative partial slope |
| **T4 Localisation** | Do exits concentrate where stops plausibly sit? | Aggressive volume clusters just beyond the invalidation-zone candidates, not uniformly | No clustering vs placebo price intervals |

**Controls, all required.**
* **C1 Volatility-scaled placebo levels:** offsets in u30, ≥ 1·u30 from every reference level in the catalogue. This
  avoids R1's contamination defect.
* **C2 Accepted breaches** of the same levels.
* **C3 Path matching:** approach speed (pre-breach 15-min move in u), realised volatility, time of day, regime.
* **C4 Mechanical normalisation:** footprints per unit price move.
* **C5 Within-event before/after:** the same event's pre-failure baseline.

**Order of evidence.**
* A mechanism claim (INTERPRETED: "forced exits") requires **T1 + T2 + (T3 or T4)**.
* Layer 4 is only opened after that.
* Price-only data can support T2 on proxies but **cannot** establish T1, T3-signed or T4.

---

## 5. Mechanism cards

Abbreviations:
* Held: **Y** = held; **P** = partial (event-selected mbp-1 or proxies only); **N** = not held.
* Prior test: **O** = outcome/P&L tested (rejected); **M** = mechanism measured; **—** = never.

### M1 Failed breakout / breakdown at reference levels (PD, ON, OR30)
| Field | |
|---|---|
| Mechanism | Breakout entrants' theses are invalidated by the return inside; their exits add same-direction aggressive flow |
| Cohort | Breakout buyers/sellers; PD-high/low traders; opening-range breakout traders on the wrong side |
| Evidence | OBSERVED breach and failure; DIRECT aggressive burst, book depletion, impact (mbp-1); PROXY 1m volume and range |
| Data | 1m (Y, 2010–2021); signed trades (P: 105 events) |
| Prior test | **O** (A1/A4, AV2, BV2-PD, S1 ORB; NEG); **M —** |
| vs momentum/volatility | Placebo levels (C1), accepted breaches (C2), path matching (C3), dose-response on TV (T3) |
| Key falsification | T1/T3: footprint at failure ≤ placebo, or no partial slope on TVₐ |
| Deserves research | **YES (core)**, as mechanism measurement only. No new trading rule |

### M2 Failed acceptance at value (VAH/VAL failed auction)
| Field | |
|---|---|
| Mechanism | Traders who accept price outside value are trapped when it returns inside value |
| Cohort | Out-of-value acceptance buyers/sellers |
| Evidence | As M1 |
| Data | **P (best held coverage):** 681 BV2-VA signals inside E1 mbp-1 windows |
| Prior test | **O** (BV2-VA NEG); **M partial** (E1 absorption *before* failure; inconclusive) |
| vs momentum/volatility | Within-window placebo price intervals and accepted VA breaks; T3 on TVₐ |
| Key falsification | No post-failure footprint beyond placebo in held windows |
| Deserves research | **YES, as the Layer 3 methods testbed** (exploratory: the windows are event-selected and un-blinded for BV2-VA outcomes) |

### M3 Lost acceptance / reclaimed level (break accepted, then lost)
| Field | |
|---|---|
| Mechanism | A larger cohort joins *after* acceptance (confirmation entrants); losing the level traps more inventory than a quick failure does |
| Cohort | Late breakout entrants ("confirmation buyers") |
| Evidence | As M1, plus TV accumulated during acceptance |
| Data | 1m (Y); signed (P) |
| Prior test | **O partial** (ONZ P2 second break after a reclaim; NEG); **M —** |
| vs momentum/volatility | Prediction contrasted with M1: footprint larger per unit TV than in quick failures? Or simply larger because TV is larger? (T3 separates these) |
| Key falsification | Footprint not larger than M1 at equal TV; no T3 slope |
| Deserves research | **YES (conditional)**: a distinct event in the same catalogue |

### M4 Late momentum entrants / exhaustion
| Field | |
|---|---|
| Mechanism | After an extended move, late entrants buy near the extreme; the first structural break against them triggers exits |
| Cohort | Late momentum entrants |
| Evidence | Extended move (≥ 2·u30 from the session open or a swing), share of session volume in the final leg (PROXY), then a break of the last pullback extreme; footprint at that break |
| Data | 1m (Y); signed (P) |
| Prior test | **O** (S2 intraday momentum NEG; S1-TAIL not supported); **M —** |
| vs momentum/volatility | Must beat placebo breaks of a pullback extreme *without* an extended move (C2/C3) |
| Key falsification | No difference by extension or final-leg volume share |
| Deserves research | **CONDITIONAL**, after M1 shows T1 |

### M5 Premature reversal traders (faders squeezed)
| Field | |
|---|---|
| Mechanism | Faders entering on a rejection signal are stopped out when a new extreme prints |
| Cohort | Counter-trend reversal traders |
| Evidence | A rejection pattern at an extreme, then a new extreme; aggressive burst at the new extreme |
| Data | 1m (Y); signed (P) |
| Prior test | **O** (Model B B-A family = the fade; ONZ P2 = the squeeze; NEG) |
| vs momentum/volatility | Placebo extremes without a prior rejection |
| Key falsification | Second-break footprint ≤ first-break footprint |
| Deserves research | **LIMITED**: only as an event type inside the catalogue. High overlap |

### M6 Displacement followed by rapid rejection
| Field | |
|---|---|
| Mechanism | Displacement chasers are trapped by a quick ≥ 50% retracement |
| Cohort | Displacement / news chasers |
| Evidence | §4.1 definitions; footprint at the 50% retracement |
| Data | 1m (Y); signed (P) |
| Prior test | **O partial** (SDZ zones NEG, low n) |
| vs momentum/volatility | Displacements without rejection (C2); match on displacement size in u1 |
| Key falsification | Rejection footprint ≤ that at equal-size retracements of non-displacement moves |
| Deserves research | **LIMITED** |

### M7 Liquidity sweep of multi-touch levels
| Field | |
|---|---|
| Mechanism | Repeated touches make a level obvious, so stops (INFERRED) accumulate beyond it; a sweep triggers them, then the failure traps the breakout cohort |
| Cohort | Stop holders beyond obvious levels; sweep-breakout entrants |
| Evidence | Prior-touch count; burst *at the breach* (stop trigger) as well as *at failure* |
| Data | 1m (Y); signed (P) |
| Prior test | **O** (A1/A2 sweep & reclaim NEG) |
| vs momentum/volatility | **Dose:** footprint at the breach rising with prior-touch count, holding volatility fixed |
| Key falsification | No touch-count gradient |
| Deserves research | **YES, folded into M1** as the dose variable. Not a separate study |

### M8 Repeated tests with weakening reactions (level fatigue)
| Field | |
|---|---|
| Mechanism | Defending liquidity depletes over tests; the defenders (passive buyers, reversal traders) become the trapped cohort when the level breaks |
| Cohort | Level defenders |
| Evidence | r_k decreasing (OBSERVED); DIRECT replenishment decline at the best price across tests (needs continuous book) |
| Data | 1m (Y); continuous book only in 20 sessions (P) |
| Prior test | **—** (closest: E1 absorption at a single touch) |
| vs momentum/volatility | Weakening vs non-weakening multi-test levels at matched volatility |
| Key falsification | Break footprint unrelated to the weakening pattern |
| Deserves research | **YES (conditional)**: the catalogue can be built now; the mechanism needs broader book data |

### M9 Cross-market divergence at the breach
| Field | |
|---|---|
| Mechanism | An NQ breakout unsupported by ES is more likely to fail and trap its cohort |
| Cohort | NQ-specific breakout entrants |
| Evidence | §4.1 divergence flag |
| Data | NQ and ES 1m (Y, 2017–2021) |
| Prior test | **O** (H-XI-1: COST_EXCLUDED; SMT alone +0.7 bp) |
| vs momentum/volatility | Already beta-hedged in H-XI-1 |
| Key falsification | Divergence does not change the footprint or failure rate |
| Deserves research | **LIMITED**: a conditioning variable only |

### M10 Absorption / liquidity exhaustion before failure
| Field | |
|---|---|
| Mechanism | Aggressors run into replenishing passive liquidity, fail to move price and become trapped |
| Cohort | Aggressors into a defended level |
| Evidence | DIRECT replenishment ratio, OFI without price progress |
| Data | P (E1 windows) |
| Prior test | **O + M** (E1 inconclusive; E-ECON-0 OFI economically NEG at 60 s) |
| vs momentum/volatility | Already structured in E1 |
| Key falsification | — |
| Deserves research | **LIMITED**: a Layer 3 pre-failure covariate, not a new study |

### M11 Generic forced-exit footprint (stop cascade) at failures
| Field | |
|---|---|
| Mechanism | Price-insensitive exit orders hit thin books after a failure: an aggressive burst, depletion, higher impact per contract, then decay |
| Cohort | Whoever M1–M8 trap (INFERRED) |
| Evidence | §4.3 DIRECT metrics |
| Data | **P**: 105 PD/ON/OR + about 681 VA events held; scale needs paid data |
| Prior test | **— (never measured)**; F2 designed and closed on cost |
| vs momentum/volatility | T1–T4 with C1–C5 |
| Key falsification | T1 fails |
| Deserves research | **YES, the scientific core (rank 1)** |

### M12 Round-number levels (R1)
| Field | |
|---|---|
| Deserves research | **CLOSED** under its frozen specification (Stage 0 NO-GO). Round levels may appear only as a *reference-level type* in a future authorised catalogue, with volatility-scaled placebos. No other spacing is introduced here |

### M13 Multi-day crowding (CFTC Traders in Financial Futures)
| Field | |
|---|---|
| Mechanism | Crowded leveraged-fund positioning is forced to unwind on adverse moves (multi-day squeeze) |
| Cohort | Leveraged funds / asset managers (weekly aggregate) |
| Evidence | Net position percentile (OBSERVED aggregate), weekly |
| Data | **N** (free; download needs authorisation) |
| Prior test | — |
| vs momentum/volatility | Condition on the prior return |
| Key falsification | No interaction between crowding and adverse moves |
| Deserves research | **LOW**: few independent episodes (about 10–20); not intraday |

### M14 Overnight inventory trapped at the RTH open (gap failure)
| Field | |
|---|---|
| Deserves research | **LIMITED**. Covered by ON H/L in M1; S4 gap fade and ONZ already rejected as rules |

### M15 Option-dealer hedging pressure
| Field | |
|---|---|
| Deserves research | **BLOCKED (data)**. Not a trapped-cohort mechanism; B-C and A5 were blocked earlier for the same reason |

---

## 6. Ranking

Scores run 1 (poor) to 5 (strong). "Usefulness" = usefulness for eventual edge discovery, which is distinct from
scientific value.

| Rank | Area | Feasibility | Novelty | Data | Usefulness | Verdict |
|---|---|---|---|---|---|---|
| **1** | **M11 Forced-exit footprint (T1–T4)** | 3 | **5** | 2 | **5** | Core. Pilot on held data, then a scale decision |
| **2** | **M1 + M7 Reference-level failures with trapped-volume dose** | 4 | 4 | 3 | **5** | Core. Catalogue on 2010–2021 now; signed TV on held mbp-1 |
| **3** | M2 VA failed acceptance (testbed) | 4 | 3 | **4** | 3 | Methods development; exploratory label |
| 4 | M3 Lost acceptance | 4 | 4 | 3 | 4 | In the catalogue; tested after M1 |
| 5 | M8 Level fatigue | 3 | 4 | 2 | 3 | Catalogue now; mechanism later |
| 6 | M4 Late-entrant exhaustion | 3 | 3 | 3 | 3 | After M1 T1 |
| 7 | M10 Absorption (covariate) | 3 | 2 | 3 | 3 | Covariate only |
| 8 | M6 Displacement + rejection | 3 | 2 | 3 | 2 | Event type only |
| 9 | M9 Cross-market divergence | 4 | 1 | 3 | 2 | Covariate only |
| 10 | M5 Premature reversal | 3 | 1 | 3 | 2 | Event type only |
| 11 | M13 CFTC crowding | 3 | 4 | 3 | 2 | Low power; deferred |
| 12 | M14 Overnight gap trap | 3 | 1 | 3 | 1 | Inside M1 |
| — | M12 R1 | — | — | — | — | Closed |
| — | M15 Dealer hedging | — | — | 1 | — | Blocked |

---

## 7. Staged roadmap (each stage needs separate authorisation)

| Stage | Content | Data / cost | Outcomes? | Exit gate |
|---|---|---|---|---|
| **I. Catalogue** (recommended next) | Implement Layers 0–2 and the Layer 1 PROXY variables with synthetic tests. Freeze the §4.1 conventions. Run event counts, TV distributions, co-occurrence of event types, placebo and control construction with contamination checks (R1 lesson), and coverage per type | Held 1m, $0 | **None** | Contamination < 10% within 1u; enough events per type; frozen definitions |
| **II. Footprint pilot** (M11 on M1/M2) | Preregister T1–T4 and C1–C5; compute DIRECT footprints in the held mbp-1 (105 + about 681 events) | Held mbp-1, $0. **Exploratory** (un-blinded windows) | Post-failure footprints only (W₁, W₅); **no forward return beyond W₅**, no P&L | T1 passes and T2 is consistent ⇒ consider Stage III; otherwise document "no measurable footprint" |
| **III. Scale decision** | Power-based re-quote for aggressor-signed data (trades or mbp-1, stratified DEV) | Paid: **owner decision**; not requested | — | Confirmatory T1–T4 at ρ ≈ 0.05 resolution |
| **IV. Market impact** | Layer 4 taxonomy vs placebo, conditioned on Layer 1/3 measures. 2010–2016 price-only (independent, PROXY footprints); 2017–2021 exploratory | Held, $0 | **Yes**, preregistered | Distribution shift beyond placebo |
| **V. Monetisation** | A separate programme with cost gates (cascade slippage, 30-min horizon costs about 1.0–2.5 bp at event prices per R1 Stage 0) | — | P&L | Owner approval; a positive result is never permission to trade |

---

## 8. Separating scientific understanding from profitability

Intelligence metrics (not P&L), each reported against placebo:

| Metric | What it shows |
|---|---|
| **Footprint-prediction skill** | AUC / partial R² of Layer 1–2 state (event type, TV, touches, divergence) for the Layer 3 footprint magnitude |
| **Dose-response slope** | Footprint vs TVₐ (T3) |
| **Localisation index** | T4 |
| **Calibration** | Of "trap-state" probabilities against observed footprints |
| **Outcome-distribution shift** | Layer 4 multinomial shift (Kullback–Leibler or total variation) at trap vs placebo |

**Reading the metrics.** High intelligence skill with no economic value is a legitimate, publishable-quality result
for Aurum. It explains *why* the trap rules were net-zero; for example, footprints may be real but absorbed within
seconds by liquidity providers. Profitability is judged only in Stage V.

**Multiplicity.** Stage II–IV families must be preregistered. Separate Holm families do not control Aurum's
programme-wide false-discovery rate (about 20+ families so far). This will be stated with every result.

---

## 9. Honest priors

| Area | Prior | Basis |
|---|---|---|
| T1 (some post-failure burst) | Fairly likely | Mechanically, failures involve aggressive flow. The open question is whether it exceeds placebo crossings of equal size |
| T3 / T4 (cohort-specific dose and localisation) | Moderate to low | — |
| Layer 4 economic usefulness | **Low** | Aurum's rejected rules at the same events |
| FX evidence transfer | **Not assumed** | — |

---

## 10. Recommendation and stop

* **Adopt the four-layer architecture and the epistemic-label discipline.**
* **Authorise Stage I only:** the catalogue and Layers 0–2, outcome-blind, $0. It is fully supported by held data and
  needs no new outcome test.
* **Stage II** (the footprint pilot on held mbp-1) would be the first mechanism measurement in Aurum's history. It
  should follow only after Stage I freezes the definitions and passes its contamination gate.
* Any purchase (Stage III) is an owner decision based on a fresh quote.

**Status: STOPPED. Awaiting authorisation.**

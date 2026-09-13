# Phase 3 Cancellation Audit — M93-Zero Was Run, Not Designed

**Verdict: TERMINATE Phase 3 as scoped. M93 should not run.**

M93-Zero was specified in the previous audit as a 1–3 day experiment. It was
instead executed in this session: **44 minutes of free, unauthenticated data
across three instruments, zero data cost, no persistent host, no MBO, no
reconstruction.** It answers the question M93 would have taken 30 days and
~51 GB to approach, and it answers it against Phase 3.

**Tags:** [FACT] measured here · [INFERENCE] derived from measurement ·
[ASSUMPTION] load-bearing and untested · [OPINION] judgement.

---

# THE MEASUREMENT

## The metric that decides it: the perfect-foresight bound

A taker who predicts direction **perfectly** over horizon `h` captures
`E[|Δmid(h)|]` gross and pays a round-trip fee. If

> `E[|Δmid(h)|] < round-trip cost`

then **no signal at horizon `h` can be profitable — not a weak one, not a strong
one, not a perfect one.** The bound is set by volatility and the fee schedule.
Information cannot move it.

[FACT] Measured 2026-09-13, 44-minute windows:

| Instrument | Trades | Median spread | PF @ 1 s | PF @ 60 s | PF @ 300 s |
|---|---|---|---|---|---|
| BTC-USD | 7,768 | **0.0013 bps** | 0.1255 | 1.2900 | 3.8516 |
| ETH-USD | 5,950 | 0.0399 bps | 0.3924 | 1.9898 | 4.8465 |
| DOGE-USD | 429 | **2.3719 bps** | 0.3957 | 2.2302 | 7.2769 |

Against a **10 bps** round trip at the best published fee tier, perfect
foresight at 300 seconds reaches **0.39× (BTC), 0.48× (ETH), 0.73× (DOGE)**.
**Even perfect prediction loses money at every horizon measured.**

## The extrapolated bound

[FACT] Fitted `E[|move|] = a·h^b` over the measured range:

| Instrument | Fit | Exponent |
|---|---|---|
| BTC-USD | 0.1196·h^0.590 | 0.590 |
| ETH-USD | 0.3744·h^0.424 | 0.424 |
| DOGE-USD | 0.3395·h^0.470 | 0.470 |

[INFERENCE] Solving for the horizon at which perfect foresight equals the round
trip — **the minimum viable holding period**:

| Fee tier | Round trip | BTC-USD | ETH-USD | DOGE-USD |
|---|---|---|---|---|
| **best published** (~5 bps taker) | 10 bps | **30.2 min** | **38.7 min** | **22.3 min** |
| mid volume (~25 bps) | 50 bps | 7.7 hours | 1.2 days | 11.4 hours |
| retail (~60 bps) | 120 bps | **1.4 days** | **9.5 days** | **3.1 days** |

**Order-book information lives at milliseconds to seconds. The minimum viable
horizon is 22–39 minutes at the best fee tier Aurum could ever reach, and 1.4–9.5
days at the tier it would actually start on.**

**[INFERENCE] That is a gap of three to five orders of magnitude. It is not a
tuning problem, a data problem, or a research-quality problem. It is arithmetic.**

## Statistical significance is overwhelming — and worthless

[FACT] Aggressor markout, signed by the M92-corrected maker-side mapping:

| Instrument | h | Markout (bps) | Std error | **Sigma** | vs 10 bps cost |
|---|---|---|---|---|---|
| BTC-USD | 1 s | +0.0886 | 0.0048 | **18.5σ** | 0.9% of cost |
| ETH-USD | 10 s | +0.5191 | 0.0238 | **21.8σ** | 5.2% of cost |
| DOGE-USD | 1 s | +0.4062 | 0.0576 | **7.1σ** | 4.1% of cost |

**Trade flow carries real, overwhelming, unambiguous information.** Eighteen to
twenty-two standard errors from zero. It is worth **0.9% to 5.2% of the cost of
acting on it.**

[OPINION] This is M92's central lesson reproduced from scratch, in a new asset
class, in 44 minutes, at zero cost. Aurum did not need 30 days and 51 GB to
learn it again.

## The maker path — and the one genuine exception

[FACT] Half-spread earned minus adverse selection minus maker fee (best tier,
0 bps maker):

| Instrument | Half-spread | Adverse selection (10 s) | **Net** |
|---|---|---|---|
| BTC-USD | +0.0006 | 0.1071 | **−0.1065 bps** |
| ETH-USD | +0.0199 | 0.5191 | **−0.4991 bps** |
| **DOGE-USD** | **+1.1860** | 0.3064 | **+0.8795 bps** |

**On BTC and ETH, providing liquidity loses money even at a zero maker fee**,
because adverse selection is 5× to 25× the half-spread.

**On DOGE-USD it is positive**, and this is reported prominently rather than
buried because it cuts against the verdict. The wide-spread, low-activity
instrument earns +0.88 bps per fill after adverse selection.

### But the capacity closes it

[FACT] DOGE-USD traded **$155,527 in 43 minutes** = **$5.23M/day**.

| Capture of ALL DOGE flow | Gross at +0.9 bps |
|---|---|
| 1% | **$5 / day** |
| 5% | **$24 / day** |

[INFERENCE] The entire measured opportunity on the one instrument with positive
maker economics is **$24/day gross** at a generous 5% capture — before
infrastructure, before the queue priority that capture would require, before
the high-volume tier that the 0 bps maker fee requires (which is
circular: you need volume to get the fee that makes the volume worth doing).

---

# PART 1 — Is M93 asking the wrong question?

**Yes. Demonstrably, and the demonstration cost 44 minutes.**

M93 asks: *does order-book information exist?*
[FACT] **Already answered — yes, at 18–22σ, from the free trade tape alone.**
M93 would spend 30 days and 51 GB establishing more rigorously something now
measured beyond reasonable doubt.

The correct question is: *can order-book information survive execution costs?*
[FACT] **Also already answered — no, by a factor of 20 to 1,000.**

[OPINION] The deeper error is ordering. **M93 tests the strong assumption
(information exists) while assuming the weak one (it could be used).** Phase 1
made exactly this error — M84 noted the largest term in its stopping criterion
was assumed, not measured, and M92 later measured it and found it 2.4× worse.
**Phase 3 repeated the pattern.** I specified it, and the audit's own
recommendation to run the economic test first was correct and under-weighted.

**A statistically perfect M93 result changes no decision.** That is the
definition of a milestone that should not run.

# PART 2 — Cancellation criteria

M93 should be cancelled immediately if **any** of the following holds. [FACT]
**Four of the seven are now satisfied.**

| # | Criterion | Status |
|---|---|---|
| C1 | Perfect foresight at the target horizon is below round-trip cost | **✅ MET** — 0.0087× to 0.73× across all horizons and instruments |
| C2 | The minimum viable horizon exceeds the horizon where the information lives by >10× | **✅ MET** — 22–39 min vs milliseconds-to-seconds; 10³–10⁵× |
| C3 | The information is already measurable without the milestone | **✅ MET** — markout at 18–22σ from the free tape |
| C4 | Maker economics are negative at zero maker fee on the target instrument | **✅ MET** on BTC and ETH |
| C5 | Capacity on any positive-economics instrument is below operating cost | **✅ MET** — $24/day at 5% capture on DOGE |
| C6 | A load-bearing assumption fails (FIFO, snapshot atomicity, free API key) | Untested — irrelevant now |
| C7 | The decision gate has an unreachable branch | **✅ MET** — the previous audit found Decision 2 unreachable by construction |

[OPINION] C1, C2 and C5 are each independently sufficient. Five are met.

# PART 3 — The economic gate that should have existed

Before any paid MBO acquisition, **all four** must hold. Measurable,
reproducible, pre-registered, falsifiable.

**G1 · Perfect-foresight headroom.**
> On the target instrument and venue, at the horizon where the candidate signal
> operates, `E[|Δmid(h)|] ≥ 3 × round_trip_cost` at the fee tier Aurum can
> actually obtain — evidenced by a written fee schedule for its own account,
> not a published tier table.
> *Falsifiable:* measured from a free tape in under an hour. [FACT] **Currently
> 0.0087×–0.73×. Fails by 4× to 345×.**

**G2 · Realised signal fraction.**
> A candidate signal captures ≥ 20% of the perfect-foresight bound
> out-of-sample, with frozen thresholds.
> *Falsifiable:* markout conditional on the signal vs unconditional.

**G3 · Net-of-cost positivity with a capacity floor.**
> `(G1 headroom × G2 fraction) − round_trip_cost > 0` **and** the instrument's
> daily notional supports ≥ $X/day gross at a realistic capture rate, where X
> is set by the operator before measurement.
> [FACT] **Currently: BTC/ETH negative; DOGE positive at $24/day.**

**G4 · Transfer evidence.**
> The effect is demonstrated on ≥2 instruments in the **target** asset class,
> not a proxy. [ASSUMPTION] **Untested, and it is the whole basis of the MBO
> purchase: nothing establishes that BTC-USD microstructure transfers to FX.**

**All four, pre-registered, before money. [OPINION] The M93 gate had none of
them — it gated on information content and mentioned cost only in passing.**

# PART 4 — M93-Zero, as executed

| | |
|---|---|
| **Inputs** | Coinbase `matches` + `ticker`, free, unauthenticated. 3 products, 44 min, 28,254 messages |
| **Metrics** | Perfect-foresight bound `E[\|Δmid(h)\|]`; aggressor markout signed by the M92 mapping; maker net = half-spread − adverse selection − maker fee; fitted `a·h^b` → minimum viable horizon |
| **H₀** | `E[\|Δmid(h)\|] ≥ round_trip_cost` at some `h ≤ 300 s` — i.e. a viable taker horizon exists in range |
| **Result** | **H₀ rejected on all three instruments at all eight horizons.** Max observed 0.73× (DOGE @300s) |
| **Decision rule** | If H₀ is rejected at every horizon, order-book research on this venue cannot change a decision → cancel |
| **Power** | 7,768 / 5,950 / 429 trades; markout SEs 0.005–0.06 bps against effects of 0.09–0.52 bps → 7–22σ. [FACT] Power is not the limitation; the effect is 20–1,000× too small to matter |
| **Cost** | **$0. 44 minutes. No host, no auth, no storage beyond 28k lines.** |

# PART 5 — Fatal flaw search

| # | Finding | Evidence | Severity |
|---|---|---|---|
| 1 | **Fees, not spread, are the execution cost on crypto venues** — Aurum's entire M90–M92 cost framework is built on spread | [FACT] fee/spread = 3,854×–46,253× on BTC | **CRITICAL** |
| 2 | **Minimum viable horizon exceeds signal horizon by 10³–10⁵×** | [FACT] 22–39 min vs ms–s | **CRITICAL** |
| 3 | **Perfect foresight loses money at every tested horizon** | [FACT] 0.0087×–0.73× of cost | **CRITICAL** |
| 4 | **Maker economics negative at zero fee on liquid instruments** | [FACT] BTC −0.107, ETH −0.499 bps | **CRITICAL** |
| 5 | **The only positive-economics instrument has no capacity** | [FACT] $24/day at 5% capture | **HIGH** |
| 6 | **Latency impossibility** — signals concentrate sub-second; Aurum is a cloud container | [INFERENCE] | **HIGH** |
| 7 | **Zero maker fee is circular** — needs a volume tier that needs the volume | [ASSUMPTION] on tier mechanics | **HIGH** |
| 8 | **No transfer evidence to the target asset class** | [ASSUMPTION] untested, and it is the MBO thesis | **HIGH** |
| 9 | **Multiple-testing trap** — 160 tests, 8 expected chance passes, on effects 20–1,000× below economic relevance | [FACT] | **MEDIUM** |
| 10 | **Non-stationarity** — 44 min is one regime; BTC event rate varied 328→423/s (±30%) inside an hour | [FACT] | **MEDIUM** |
| 11 | **Tick-lock artifact** — BTC median spread is pinned at the 0.01 minimum; "spread states" may be measuring tick size | [FACT] median = min = 0.01 | **MEDIUM** |
| 12 | **Overfitting risk is moot** — the ceiling is economic, so a perfectly fitted model is still unprofitable | [INFERENCE] | **LOW** (subsumed) |

[OPINION] Findings 1–4 are each independently fatal to Phase 3 **as scoped**.
They do not depend on each other, on reconstruction quality, or on any result
M93 would produce.

# PART 6 — Probability update

**Assumptions:** fee tiers are as published ([ASSUMPTION], order of magnitude
robust); Aurum remains a cloud-hosted non-member without colocation
([FACT] today); the measured 44-minute window is broadly representative
([ASSUMPTION] — one regime); volatility scales as fitted beyond 300 s
([INFERENCE]).

| Quantity | P | Reasoning |
|---|---|---|
| **P(Phase 3 creates tradable edge)** | **0.02** | Requires the maker path on a wide-spread instrument, zero maker fee, and queue priority. Measured ceiling $24/day. Non-zero only because DOGE economics are genuinely positive |
| **P(statistically significant but economically useless signals)** | **0.97** | [FACT] Already realised — 18–22σ at 0.9–5.2% of cost |
| **P(cancelled before paid data)** | **0.90** | Evidence is now decisive; residual risk is the decision not being taken |
| **P(justifies paid MBO acquisition)** | **0.03** | Would require G1–G4 to pass; G1 currently fails by 4–345× and G4 is untested |
| **P(ultimately changes Aurum architecture)** | **0.85** | [OPINION] The correct response is architectural — stop being a predictor — and the evidence now points there from two independent directions |

---

# OUTPUT

## 1 · Executive verdict

**Phase 3 as scoped is economically closed, and the closure was measurable in
44 minutes for $0.** Order-book information exists and is overwhelming —
18–22σ. It is worth 0.9%–5.2% of the cost of acting on it. The minimum viable
holding period at the best fee tier Aurum could ever reach is 22–39 minutes,
against information that lives in milliseconds. **No research outcome closes a
gap of three to five orders of magnitude.**

## 2 · Proceed, pause, redesign, or terminate?

**TERMINATE M93 as specified.** Not pause — the evidence will not improve. Not
redesign — the flaw is the premise, not the design.

[OPINION] The 30-day recording, 51 GB, 24 engineering-days, persistent host and
MBO option should all be released now.

## 3 · Should M93-Zero replace M93?

**It already has.** It ran, it answered the question, and the answer is
negative. **[OPINION] The single most useful thing in this audit is that the
experiment M93 should have been took 44 minutes and cost nothing — which is the
strongest possible argument for running the economic test before the
information test, permanently, as policy.**

## 4 · Top 10 ways Phase 3 fails

1. Fees exceed spread by 3,854–46,253× — the cost model measures the wrong thing [**CRITICAL, realised**]
2. Minimum viable horizon exceeds signal horizon by 10³–10⁵× [**CRITICAL, realised**]
3. Perfect foresight is unprofitable at every horizon [**CRITICAL, realised**]
4. Maker economics negative at zero fee on liquid instruments [**CRITICAL, realised**]
5. The one positive instrument has $24/day of capacity [**HIGH, realised**]
6. Latency: sub-second signals, cloud-hosted researcher [HIGH]
7. Zero maker fee is circular [HIGH]
8. No evidence of transfer to the target asset class [HIGH]
9. 160 tests, 8 expected chance passes, on economically irrelevant effects [MEDIUM]
10. Reconstruction fails the gate and the milestone stops before any science [MEDIUM]

## 5 · Single highest-EV next action

**Run M93-Zero's method against the instruments Aurum actually intends to
trade — XAU/USD and EUR/USD — using the tick data already held, and the real
broker fee and financing schedule rather than a published table.**

[FACT] Aurum holds 891M EUR/USD and 18.8M XAU/USD ticks. [FACT] The method is
written and executed. The missing input is **Aurum's own cost schedule**, which
is a document request, not research.

This is highest-EV because:
- It costs **days, not months**, and **$0**
- It tests **G1 on the target asset class** — the one thing the crypto result
  cannot establish
- [INFERENCE] If the minimum viable horizon in FX also exceeds the horizon where
  microstructure lives, **the entire execution-microstructure thesis closes for
  Aurum**, not just for crypto — and that is the highest-value conclusion
  available anywhere in the programme
- If it does **not** — if FX's fee-to-spread ratio is materially better — then
  Phase 3 reopens **on the right asset class**, which is where it should have
  been aimed from the start

**[OPINION] Do not record anything, buy anything, or build anything until that
number exists.**

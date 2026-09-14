# M98 — Universe Census: EXECUTED

**Date:** 2026-09-14
**Status:** **GATE PASSES.** Executed against the live vendor API, not designed.
**Published artifact:** https://claude.ai/code/artifact/01f885cd-e829-4d46-a334-5e048113e8e3
**Reproducible basis:** `universe_census.py` in this directory (stdlib only; reads the
API key from the environment or `apps/core/.env`, never writes it). Raw result in
`census-result.json`.

## Result

The V2 blueprint set the gate: **stop if Aurum cannot reach ~40 effectively
independent instruments.** Measured answer:

| | |
|---|---|
| Catalogue enumerated | 22,966 symbols |
| Live, tradeable, ≥5y history | **2,150** (2,042 stocks · 62 fx · 42 crypto · 4 futures) |
| Measured on 89 real instruments × 640 shared days | **N_eff = 17.6**, ratio **0.198** |
| Projected effective independent | **≈425** |
| **Gate** | **PASSES by ~11×** |
| Time to validate a 5-point edge | **11 days**, against 2.5 years at the 5 instruments the code references today |

Cost: 0.7% of the monthly byte quota, zero of five hourly exports, no data purchase.

## Three findings that came with it

1. **Five real factors, not sixteen states.** Only 5 eigenvalues exceed the
   Marchenko–Pastur noise bound (1.88 at q = 0.139); the largest is 17.7, carrying
   19.9% of trace; mean pairwise correlation 0.134. The blueprint proposes detecting
   sixteen distinct states in a five-dimensional system, so most must be
   redescriptions of the same factors. **Map states to factors and reject duplicates
   before implementation** — which also shrinks the multiple-testing surface.

2. **The equity catalogue is a survivors' list.** 3,855 of 3,982 stocks are live
   (96.8%), and **every one of the 127 dead names last ticked in 2026.** Real
   universes lose 5–10% of names a year. Recorded as **KF-009**.

3. **The macro layer is synthesised.** `/meta` reports
   `synth_candle_classes: ["currency_index","interest_rates","volatility"]` — DXY,
   the rate series and VIX have no native tape. All 88 sovereign-yield series, 79
   credit indices and 14,911 economics series report `live: 0`. The blueprint's own
   example needs four inputs; **three are unavailable as specified.** Gold is
   servable via `GC.F` futures (10.4y, live), not spot `XAU/USD` (0.4y).

## A data-integrity trap, recorded as KF-008

`/candles` **silently ignores unknown query parameters.** `interval=1d` returned
5,000 one-minute bars with no error; the correct parameter is `timeframe`. A study
that asked for daily bars and received minute bars would produce entirely plausible
numbers that mean nothing. Assert bar spacing after any ad-hoc fetch.

## What this does and does not mean

M98 passing does not make the state thesis likely to work. **It makes it testable**,
which is different and lesser. The programme has acquired the ability to be wrong
in eleven days on a question it previously could not ask at all.

---

The blueprint said stop if Aurum cannot reach forty effectively independent instruments. It can reach roughly four hundred. The constraint I flagged as potentially fatal is comfortably satisfied — and the measurement that proves it also shows the whole cross-section moves on five factors, not sixteen states.

Executed against the live vendor API: 22,966-symbol catalogue enumerated, daily bars pulled for 89 real instruments across stocks, FX, crypto and futures, 640 shared trading days, correlation spectrum computed. No data purchase; 0.7% of the monthly byte quota consumed.

Gate

PASS

≥40 effectively independent required

Nominal universe

2,150

live, ≥5y history, tradeable classes

Effective independent

≈425

measured ratio 0.198, projected

Real factors

5

above the Marchenko–Pastur bound

Time to a verdict

11 days

for a 5-point edge, vs 2.5 years today

## What Aurum can actually reach

The repository's source references about five instruments. The vendor catalogue holds 22,966 symbols. Neither number is the answer; the answer is the effective count after correlation, and it had never been measured.

| Class | Total | Live | Live & ≥5y | Usable for a daily cross-section? |
| --- | --- | --- | --- | --- |
| **stocks** | 3,982 | 3,855 | 2,042 | Yes — the bulk of the universe |
| **fx** | 62 | 62 | 62 | Yes — 17 years of ticks, longer in candles |
| **crypto** | 58 | 56 | 42 | Yes |
| **futures** | 68 | 15 | 4 | Thin — but includes `GC.F`, `ES.F` |
| options | 3,186 | 3,016 | 2,397 | Not for a directional cross-section |
| sovereign_yields / credit / bonds / economics | 15,280 | 0 | 0 | **No — not one is live** |
| etf / commodity / index | 67 | 61 | 0 | No — 0.4y of ticks |
| **Tradeable total** | — | — | **2,150** | — |

#### The measurement that decides the gate

89 real instruments — 60 stocks, 15 FX, 10 crypto, 4 futures — over 640 shared trading days of daily closes. Correlation matrix, then eigenvalue spectrum.

A ratio of **0.198**. Applied to the 2,150 live tradeable instruments: **≈425 effectively independent**. Mean pairwise correlation across the sample is 0.134, and the largest eigenvalue accounts for 19.9% of total variance.

| Universe | Effective | Days to validate a 5-point edge |
| --- | --- | --- |
| What the source code references today | 5 | ~900 |
| The 89-instrument sample measured here | 89 | 51 |
| **Full projected universe** | **425** | **11** |

1,565 forecasts at 80% power, a 50% state firing rate and a one-day horizon. **The breadth constraint that the blueprint called potentially fatal is not fatal. It is the easiest problem in the programme, and it was solved by reading a catalogue.**

## Five factors, sixteen states

The same spectrum that passes the gate carries a harder message for the state-detection layer.

**[figure: eigenvalue spectrum of the 89-instrument correlation matrix — five eigenvalues above the Marchenko-Pastur bound — see artifact]* 89 instruments × 640 days, q = 0.139. The Marchenko–Pastur upper bound for pure noise at this aspect ratio is (1+√q)² = 1.88. Five eigenvalues exceed it.*

#### What this does to the state layer

**Most of the sixteen proposed states must be redescriptions of the same few factors.** Trend Expansion, Momentum Continuation and Trend Exhaustion are almost certainly one factor read at three points; Volatility Expansion and Compression are one factor with a sign; Risk-On and Risk-Off are one factor with a sign.

This is not fatal — it is a design instruction. **Pre-register the states by mapping each to a factor and rejecting duplicates before implementation**, rather than discovering after a year that six detectors fire together. It also sharply reduces the multiple-testing surface, which is the other thing the blueprint needed.

## The universe is a survivors' list

M92 found a survivorship-biased equity panel. The catalogue reproduces the defect at 24× the scale, and the evidence is one line.

#### 3,982 stocks. 3,855 live. Every one of the 127 dead names died in 2026.

A real equity universe loses roughly 5–10% of its names each year to delisting, acquisition and bankruptcy. Over a panel reaching back twenty-plus years, the historical universe should be several times larger than the current one, and the dead names should be spread across every year.

**Every non-live stock in this catalogue stopped ticking in 2026.** That is not a historical universe with attrition — it is a snapshot of today's survivors with history backfilled behind them. Any cross-sectional study run on it inherits the bias, and the bias points the same way every time: upward.

**What to do about it, in order of cost:**

- **Ask the vendor directly** whether delisted names are retained and retrievable. One email. If yes, this caveat evaporates.
- **Use FX, crypto and futures for the first pre-registered state.** 108 instruments with no delisting mechanism at all, and therefore no survivorship channel. Smaller, but clean — and 108 nominal is ~21 effective, enough for a 51-day verdict.
- **Treat every equity result as an upper bound** until the panel is reconstructed, and say so in the pre-registration rather than in the discussion.

### And the macro layer is synthesised

`/meta` reports `synth_candle_classes: ["currency_index", "interest_rates", "volatility"]`. **DXY, the rate series and VIX do not have a native tape — their candles are vendor-constructed**, and each carries 0.2 years of ticks. Meanwhile all 88 sovereign-yield series, all 79 credit indices and all 14,911 economics series report `live: 0`.

**Consequence for the blueprint's own worked example.** "Gold + Weak USD + Falling Yields + ETF Inflows" needs four inputs. Gold is servable — via `GC.F` futures (10.4 years, live), not spot `XAU/USD` (0.4 years). The other three are synthetic, dead, or 0.4 years long. `[FACT]` **Three of the four inputs are unavailable as specified.**

## A data-integrity trap worth recording

Found by accident during this census, and it is exactly the kind of thing that puts a contaminated number into a milestone.

#### The API silently ignores unknown query parameters

My first probe requested `interval=1d`. It returned 5,000 rows and no error. The rows were **one-minute bars** — the parameter is `timeframe`, and `interval` was discarded without complaint.

Nothing about the response says the resolution is wrong. A study that asked for daily bars and silently received minute bars would produce entirely plausible numbers that mean nothing. **The repository's own client uses `timeframe` correctly; a researcher writing a one-off script would not know that.**

**Add to `data_quality/known_failures.yaml`, and add an assertion to any ad-hoc fetch: check that the returned bar spacing matches the requested resolution before using the data.**

One more, smaller: the catalogue's `years` field is *tick* history, not candle history. EUR/USD reports 17 years of ticks and returns daily candles from 2003. `XAU/USD` reports 0.4 years and has candles back to 2006. `[NOTE]` The LSE capability audit already flagged this as "the single most important caveat"; this census confirms it and it is why the census filters on tick years understate available daily history.

## What M98 unblocks, and what it does not

| ID | Milestone | Status after M98 |
| --- | --- | --- |
| M98 | Universe census | **PASSES.** ≈425 effective vs a gate of 40 |
| M99 | Forecast registry — leaf module, three records | **Unblocked.** 3 days, no research risk |
| M100 | Loop proof on daily horizons; wire `update_posterior` | **Unblocked.** Daily bars confirmed available across the universe |
| M101 | Baseline battery across the full cross-section | **Unblocked** |
| M102 | One pre-registered single-condition state | **Amended:** map states to factors first and reject duplicates; run it on FX/crypto/futures to sidestep survivorship |
| M98b | **New, and it is one email.** Ask the vendor whether delisted equities are retained | Decides whether 2,042 stocks are usable or an upper bound |

#### Highest-EV next action

**M99 and M100 together — about a week, no data spend, no research risk.** Build the forecast registry as a leaf module, then prove the forecast → resolve → score → update loop end to end on daily horizons with a deliberately trivial forecaster.

That is the apparatus, and it is now the only thing standing between the programme and a real pre-registered test. Every previous milestone built candidates before apparatus. **M98 removed the last excuse not to build the apparatus first.**

### What I would still bet against

`[OPINION]` M98 passing does not make the state thesis likely to work. It makes it *testable*, which is a different and lesser thing. The five-factor result says the cross-section is simpler than the blueprint assumes; the survivorship result says the largest slice of the universe is compromised; and the destination — single-condition states on daily horizons across a wide cross-section — is the most heavily researched territory in finance.

**The honest framing of this result: the programme has just acquired the ability to be wrong quickly and cheaply, on a question it could not previously ask at all.** Eleven days to a verdict instead of two and a half years is the entire value of the milestone, and it is a large one.

**What was executed.** Live vendor API, 14 September 2026. `/health` and `/meta` queried; `/catalog` enumerated in full (22,966 rows, saved); daily bars fetched via `/candles` with `timeframe=1d` for 89 instruments from 2018-01-01; 640 shared trading days retained; Pearson correlation matrix and its eigenvalue spectrum computed by Jacobi rotation in stdlib. Quota consumed: 0.7% of the monthly byte cap, zero of five hourly exports, no data purchase.

**Where this could be wrong.** The 0.198 nominal-to-effective ratio is measured on 89 instruments and *extrapolated* to 2,150 — adding more names from the same few factors will push the ratio down, so 425 is an optimistic ceiling and the true figure is lower, though it would have to fall by more than 10× to fail the gate. The sample is weighted toward high-tick, highly liquid names, which are more correlated than the tail, so the ratio could also be conservative; the two errors run in opposite directions and I have not bounded either. 640 shared days is a single recent regime. And the participation ratio and the Marchenko–Pastur count are different questions with different answers — 17.6 and 5 are both correct and they measure different things.

**Standing caveat.** This is not an independent review; it was produced by the same system that wrote the blueprint whose gate it just passed. `[OPINION]` A measurement that vindicates its author's own roadmap deserves more scrutiny than one that kills it, and this one has had less.

# M103 — Participant Intelligence: What Is Actually Observable

**Date:** 2026-09-14
**Published artifact:** https://claude.ai/artifact/8gvwvM39k8maDqsfFosF3d
**Method:** queried the vendor API directly. Nothing on this page is inferred
from module names or docstrings.
**Executable form:** `aurum_core.forecast.conditions.UNOBSERVABLE` — and
`require_observable()`, which raises.

## The question

M103 asked for participant intelligence, and named the inputs it would
accept: activity regimes, aggressor flow, volatility regimes, liquidity
conditions, cross-market state. It also named what to reject — retail,
institutional and market-maker labels — unless directly observable.

Applying that rule honestly means first establishing what the platform can
see. So the audit is a set of API calls, not a reading of the code.

## What the data actually contains

```
GET /candles?symbol=EUR/USD&timeframe=1d   ->  ts, symbol, open, high, low, close
GET /candles?symbol=BTC/USD&timeframe=1d   ->  ts, symbol, open, high, low, close, volume
GET /candles?symbol=XAU/USD&timeframe=1d   ->  ts, symbol, open, high, low, close, volume
GET /trades   ->  HTTP 404
GET /ticks    ->  HTTP 404
GET /quotes   ->  HTTP 404
GET /depth    ->  HTTP 404
GET /book     ->  HTTP 404
```

Intraday bars are genuine, not resampled daily bars: `timeframe=1m` returns
`00:00, 00:01, 00:02 …` and `1h` returns `00:00, 01:00, 02:00 …`. The
catalogue holds 22,966 series, of which the large majority are macro series
(GDP, CPI, unemployment); the tradable instruments are a minority of it.

**Volume is present on crypto, metals and equities, and absent on FX spot.**
That is correct rather than a gap — there is no consolidated tape for spot
FX — and it means any volume-derived condition exists for some instruments
and cannot exist for others.

## The verdict on each requested input

| Requested input | Verdict | Basis |
|---|---|---|
| Volatility regimes | **OBSERVABLE** | true range from OHLC |
| Cross-market state | **OBSERVABLE** | several symbols aligned on date |
| Activity regimes | **PARTIAL** | volume exists on crypto/metals/equities, not FX spot |
| Aggressor flow | **NOT OBSERVABLE** | no trades endpoint; maker/taker side is not in any response |
| Liquidity conditions | **NOT OBSERVABLE** | no depth endpoint; spread, book imbalance and resting size are all absent |
| Retail labels | **NOT OBSERVABLE** | no data source identifies a counterparty |
| Institutional labels | **NOT OBSERVABLE** | COT covers a few futures markets weekly and classifies reporting obligations, not participant type |
| Market-maker labels | **NOT OBSERVABLE** | inferring one from quote behaviour needs quote data the platform lacks |

Three of the five inputs M103 itself proposed as "measurable" are not
measurable here. Two of them — aggressor flow and liquidity conditions —
were on the list of things to *use*, not things to reject.

## What this kills, and what it kills in existing code

**M102's "Liquidity Vacuum" condition is dead on arrival.** It requires
establishing that resting liquidity was absent. A wide bar is evidence of a
large move, not of thin depth; treating range as a liquidity measure asserts
the very mechanism it claims to observe. It is in `UNOBSERVABLE` with that
reason, and `require_observable("liquidity_vacuum")` raises.

**`aurum_core.orderflow` has no data source.** `Trade`, `FlowWindow`,
`Aggressor`, `aggressor_from_maker_side`, `cumulative_delta`,
`DepthSnapshot`, `depth_collapse` are all correct code with nothing to run
on. They are not deleted — a venue feed would make them live immediately —
but nothing downstream may condition on them today.

**`participants.TickActivityAttacher` requires ticks.** The activity regime
it produces is not reachable from `/candles`. What *is* reachable is a
volume-based activity condition, which is what `activity_expansion`
computes, and it returns `None` rather than `False` on FX so that "no volume
data" and "volume was not expanding" cannot be confused.

## Why the register raises rather than documents

A rule that says "nothing enters forecasting unless it is measurable" is
worth nothing unless it can refuse. `UNOBSERVABLE` maps each rejected name
to the specific absence behind it, and `require_observable` raises
`ForecastInvariantError` with that reason. A register in a document is a
note; a register that raises is a rule. Seven names are refused by test.

An entry leaves the register when a data source arrives that makes it
measurable — never because it would be convenient.

## The conditions that survived

Seven, all strictly causal, all computed from OHLC (plus volume where it
exists):

| Condition | What it measures |
|---|---|
| `volatility_expansion` | recent true range above its trailing median |
| `volatility_compression` | recent true range below its trailing median |
| `trend_expansion` | directional travel large against its trailing median |
| `trend_exhaustion` | trend expansion together with range contraction |
| `momentum_continuation` | 3 consecutive closes the same way |
| `mean_reversion_stretch` | close at the extreme of its trailing range |
| `activity_expansion` | volume above its trailing median (volume-bearing instruments only) |

**Every comparison is against the condition's own trailing median.** That is
deliberate and it removes a whole class of tuning: a median splits its
window in half by construction, so a condition fires about half the time by
definition and its measured lift cannot come from a searched cut-point.

Causality is tested rather than asserted: for every condition, the series
computed on a 300-bar prefix must equal the first 300 entries of the series
computed on 400 bars. A condition that read a later bar would leak the
future into producers that have no other way to see it.

## Naming

`mean_reversion_stretch` is named for what it observes — the close sitting
at the extreme of its range — not for what it is supposed to predict.
Calling it "mean reversion" would smuggle the conclusion into the label, and
whether anything reverts is what the scoring is for. The same applies to
`trend_exhaustion`, which is defined as the conjunction of two measured
conditions rather than as a pattern name.

## Standing of the claims

**VERIFIED FACT.** The vendor exposes OHLC at daily and intraday
resolution, volume on some instrument classes and not others, and no
endpoint for trades, ticks, quotes or depth. Every 404 above was observed.

**VERIFIED FACT.** Aggressor flow, order-book liquidity, and participant-type
labels cannot be computed from what the platform holds. Any module producing
them today is producing them from nothing.

**NOT ESTABLISHED.** That these inputs are worthless. They are *unavailable*,
which is a different claim, and a venue feed or a depth subscription would
move several of them into scope immediately. The register records the
absence of data, not a judgement about the ideas.

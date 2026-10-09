# M101–M102 — The Baseline Battery and the First Real Forecast Producers

**Date:** 2026-09-14
**Published artifact:** https://claude.ai/artifact/8gvwvM39k8maDqsfFosF3d
**Reproduce:** `apps/core/scripts/research/m102/battery.py "EUR/USD" "GBP/USD" "BTC/USD"`
**Raw output:** [`battery_result.json`](battery_result.json) — byte-identical across re-runs.
**Companion:** [M103 observability audit](../m103/00-observability-audit.md)

## What ran

| | |
|---|---|
| Producer–instrument–horizon cells | **102** |
| Forecasts emitted, resolved and scored | **211,829** |
| Distinct producers | 12 |
| Instruments × horizons | EUR/USD, GBP/USD, BTC/USD × 1d, 3d, 5d |
| Metrics per forecast | log loss, multi-class Brier, CRPS, PIT, plus per-class ECE/MCE |
| Unresolvable | **0** |
| Cells reported ACTIVE | **0** |

Every forecast is ternary, carries an explicit `baseline_id`, resolves
against a real bar, and is scored by four proper metrics. Nothing resolved
to "unresolvable" because the third outcome absorbed the flat days that the
binary producers used to discard.

## Why ternary, and where the flat band comes from

A two-outcome direction forecast must do something with the days that go
nowhere, and both honest options are bad: call them `down` and every hit
rate is biased, or drop them and the forecast stops covering what happened.

The band is **10 bps — the round-trip cost the expectancy layer already
charges.** It was taken from an existing constant, not searched. That makes
`P(up)` mean "up by more than it costs to capture", which is the quantity a
decision actually needs, and it makes the third outcome decision-relevant
rather than a statistical convenience. A test confirms that widening the
band moves mass into `flat`, so the sensitivity is measurable rather than
assumed.

## The six baselines, defined by information set

Each producer is defined by exactly what it is allowed to look at. None of
them predicts anything: each reports the empirical distribution of outcomes
conditional on its own information set, and is then scored on whether that
distribution was any good.

| Producer | Information set | Baseline it must beat |
|---|---|---|
| `random_walk` | nothing at all | itself |
| `climatology` | unconditional outcome frequencies | `random_walk` |
| `persistence` | sign of the last one-bar move | `climatology` |
| `momentum` | sign of the trailing `horizon`-bar return | `climatology` |
| `mean_reversion` | close above or below its trailing median | `climatology` |
| `regime_conditional` | a named observable condition | `climatology` |

**A disclosed degeneracy in this design.** At `horizon = 1`, `momentum`'s
lookback equals `persistence`'s, so the two have *identical* information
sets and produce identical forecasts — confirmed in the output, where their
log loss, Brier and CRPS match to four decimals on every 1-day cell. The
battery therefore has five distinct baselines at 1d, not six. This is a
property of defining momentum's lookback as the horizon (which keeps it free
of a searchable parameter), and it is reported rather than hidden.

**Sanity check that the metrics are wired correctly:** `random_walk` scores
a log loss of exactly **1.0986** on all nine cells. That is `ln 3`, the
entropy of the uniform ternary distribution, which is the only value it can
take if the scoring is right.

## Result 1 — beating the uninformed null is nearly free

`climatology` beats `random_walk` in **8 of 9** cells, with skill z from
3.23 to 23.46. This is expected and it is why `random_walk` is not an
acceptable baseline for anything: outcome base rates are not uniform, so
clearing the uniform null demonstrates nothing.

| Instrument | 1d | 3d | 5d |
|---|---|---|---|
| EUR/USD | z = 0.27 **(no)** | z = 8.28 | z = 9.50 |
| GBP/USD | z = 3.23 | z = 9.57 | z = 8.67 |
| BTC/USD | z = 23.46 | z = 19.21 | z = 13.98 |

The exception is informative rather than a failure: **EUR/USD at one day**
has a log loss of 1.0979 against the uniform 1.0986. At a 1-day horizon
with a 10 bps band, EUR/USD's three outcomes are very nearly equiprobable —
there is almost no unconditional structure to exploit, and climatology
correctly reports that by being barely distinguishable from a coin.

## Result 2 — conditioning makes forecasts worse, not better

This is the finding.

| | |
|---|---|
| Conditional cells tested against `climatology` | **84** |
| Cells that beat it (z > +1.96) | **1** |
| Expected by chance at α = 0.05 | **2.1** |
| Cells significantly **worse** (z < −1.96) | **7** |
| Mean skill z across all 84 | **−0.666** |
| Best cell | EUR/USD 1d `volatility_expansion`, z = 2.44, skill score **0.0048** |

Fewer producers beat the baseline than chance alone would deliver, and
seven were significantly worse than it. The single "winner" improves log
loss by 0.48% and is one of 84 tests — precisely what a false positive looks
like.

The mean z of −0.666 is not noise around zero; it is a systematic
degradation with a mechanism. **Conditioning spends sample without buying
information.** Splitting the history on `volatility_expansion` leaves a
conditional base rate estimated from a fraction of the windows, so it is
noisier than the unconditional one — and if the conditioning variable
carries no signal to offset that, the conditional forecast is strictly worse
than simply not conditioning. That is what 84 cells report.

## The defect this run exposed in the knowledge registry

The first pass reported **two ACTIVE cells** whose directional hit-rate lift
was large and significant:

| Cell | lift | lift z | paired skill z | beats baseline |
|---|---:|---:|---:|---|
| GBP/USD 1d `volatility_expansion` | +0.0751 | **6.20** | 1.52 | no |
| BTC/USD 1d `volatility_compression` | +0.0330 | **2.38** | −0.68 | no |

Both were right about direction more often than climatology while
forecasting the *distribution* worse. The hit-rate metric was flattering
producers the proper scoring rule rejected.

The platform's own rule is "beat the baseline **and** pass significance",
and the registry was enforcing only the second half. `build_entry` now takes
`baseline_beaten`, and a producer that failed the paired comparison cannot
be `ACTIVE` however good its lift looks. With the gate wired, ACTIVE cells
went from 2 to **0**.

**The general lesson, and it is the second time this registry has been
caught the same way:** a single summary statistic will eventually flatter
something. The defence is not a better statistic but a second,
differently-constructed one — here a paired proper scoring rule against a
declared baseline — and a rule that takes the conjunction.

## Why the comparison is paired

Some weeks are easy to forecast and some are impossible. Comparing two mean
losses unpaired mostly measures which weeks each producer happened to cover.
Pairing on the resolution key removes the shared difficulty and tests the
only thing at issue: on the occasions when both spoke, was one better.
`compare_skill` refuses unmatched or duplicated windows rather than quietly
taking an intersection, because an intersection silently changes the
question.

The effective sample is `n / horizon` throughout, for the same reason the
M101 repair introduced it: overlapping windows are not independent
evidence. A test confirms a producer cannot manufacture significance by
emitting more often — doubling the rate doubles the count and the overlap
together, leaving z unchanged, where the uncorrected figure would grow by
`sqrt(2)`.

## Calibration

Per-class one-vs-rest ECE and MCE are computed by `edge.calibration` — not
reimplemented — for all three outcomes on every cell. ECE ranges from
**0.0005 to 0.3160** with a median of **0.0143**.

Low ECE here is not a success. These producers are well calibrated because
they emit historical base rates, and a base rate is calibrated almost by
construction. Calibration says the probabilities mean what they say; it says
nothing about whether they are *sharp* enough to be worth acting on. That is
what the skill comparison is for, and it says no.

## Performance note, because it changed the code

A naive walk-forward recomputes, on every bar, work that is identical at
every step. `mean_reversion` alone was extrapolated at ~7 minutes per
instrument-horizon, which would have made the battery a multi-hour run.

The resolved-window series and each producer's raw state series are now
computed once and passed in. The producers trim what they are given to what
the current prefix can see, so passing a full-history series **cannot leak
the future** — and that is asserted, not assumed: tests compare the hoisted
path against the on-the-spot path at many walk-forward steps and require
identical forecast ids, and a further test extends the history and requires
a past forecast to be unchanged. Measured: 0 mismatches, 24× faster, and the
gap widens with history length.

## Verification

| Gate | Result |
|---|---|
| `ruff` / `black` / `mypy --strict` | clean |
| `lint-imports` | **52 kept, 0 broken** — "forecast is a leaf" holds with 84 exports |
| `pytest` forecast modules | **150 passed** |
| `pytest` full suite | **13,368 passed, 0 failed**, 3,324 skipped |
| Determinism | re-run produced a byte-identical `battery_result.json` |
| Credential scan | no match in tracked files |

The 18 collection errors are `psycopg` connection-refused on port 5432 —
PostgreSQL is not running in this container — in modules untouched by this
work. Run without `--junit-xml` and with `--no-summary`, per KF-010.

## Standing of the claims

**VERIFIED FACT.** Six baselines, seven observable conditions, three
horizons and three instruments produce 211,829 forecasts that are stored,
resolved, scored on four proper metrics, calibrated per class, compared to
their declared baselines on a paired test, and written to a knowledge
registry — deterministically, with no human in the loop.

**VERIFIED FACT.** No conditional producer in this set beats `climatology`.
One of 84 cells clears significance where 2.1 are expected by chance, seven
are significantly worse, and the mean skill z is −0.666.

**INFERENCE (high confidence).** The negative mean is systematic rather than
sampling noise: conditioning shrinks the estimation sample, and none of
these conditions carries enough signal to pay for that. The mechanism
predicts what is observed — the degradation is worst on the conditions that
fire least often.

**NOT ESTABLISHED.** That conditional forecasting cannot work. Seven
OHLC-derived conditions at three horizons on three instruments is a narrow
search. What is established is that **this** family of conditions, on
**this** data, does not pay for itself — and that the machinery to find out
now costs one command and returns a z-score rather than an argument.

**The bar any future producer must clear**, now enforced in code: beat
`climatology` on a paired proper scoring rule by more than 1.96 standard
errors on the *effective* sample, and clear a 10 bps round trip. Two
candidates have already been refused by it.

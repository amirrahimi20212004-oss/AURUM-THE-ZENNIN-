# M101 — The First Complete Learning Cycle, Executed End to End

**Date:** 2026-09-14
**Published artifact:** https://claude.ai/artifact/MWCbtsUyLFgFK2aPKPBHF8
**Instruction followed:** wire existing modules before creating new intelligence;
prefer execution over architecture, reachability over sophistication, measurable
learning over theoretical complexity.
**Reproduce:** superseded — see the amendment below.

> **Amendment, 2026-09-14 (M102).** The producers this run used were
> **binary** (`up` / `down`, with exactly-flat days recorded as
> unresolvable). M102 replaced them with ternary producers
> (`down` / `flat` / `up`), because a two-outcome direction forecast has to
> either call a flat day `down` — biasing every hit rate — or drop it,
> which stops the forecast covering what happened.
>
> `run_loop.py` was deleted rather than ported: `scripts/research/m102/battery.py`
> does everything it did and more. **The consequence, stated plainly: the
> numbers on this page can no longer be reproduced by current code.** They
> are a historical record of the binary producers, recoverable at commit
> `2f7909e`. The findings that carried forward — that nothing beat chance,
> and that the knowledge registry needed a significance gate — were
> re-derived independently by the ternary battery in `docs/evidence/m102/`.
**Raw output:** [`loop_result.json`](loop_result.json) — byte-identical across re-runs.

## What ran

Nine stages on one call path, walked forward over real LSE daily history with no
manual intervention at any point:

```
OBSERVE -> HYPOTHESIZE -> FORECAST -> DECIDE -> EXECUTE -> RESOLVE
        -> SCORE -> UPDATE BELIEFS -> STORE KNOWLEDGE
```

| Quantity | Value |
|---|---|
| Instruments | EUR/USD, GBP/USD, BTC/USD |
| Bars | 3,717 / 3,712 / 3,147 |
| Forecasts emitted, stored, resolved, scored | **35,095** |
| Unresolvable (exactly flat close) | 13, each recorded with a reason |
| Manual interventions | 0 |
| Producer–instrument cells judged | 12 |

**Anti-look-ahead is structural, not asserted.** At step `i` a producer sees
`bars[:i+1]`; resolution reads `bars[i+5]`. The forecast is constructed, hashed
and recorded *before* the resolving bar is touched. `forecast_random_walk` takes
no history argument at all — a producer that cannot receive the future cannot
peek at it, and a test asserts the signature so the guarantee is not quietly
given up.

## What the wiring fixed

M97 found `EdgeObservation.expected_probability` had **zero source suppliers** —
the calibration layer existed, was correct, and scored nothing, because nothing
ever produced a forward probability for it to grade. The loop bridges every
resolved forecast into an `EdgeObservation` with that field populated. It is the
first time the field has had a supplier, and the first time
`probability.bayesian.update_posterior` has been reached from an entry point that
produced a result.

## The result: nothing works, and the system said so itself

| Instrument | Producer | n | n_eff | lift | z | Brier | Status |
|---|---|---:|---:|---:|---:|---:|---|
| EUR/USD | climatology/1.0 | 3,507 | 701 | 0.0000 | 0.00 | 0.2508 | DEAD |
| EUR/USD | persistence/1.0 | 3,501 | 700 | −0.0120 | −0.63 | 0.2511 | DEAD |
| EUR/USD | random_walk/1.0 | 3,507 | 701 | −0.4907 | −25.99 | 0.2500 | INSUFFICIENT |
| EUR/USD | regime_conditional:volatility_compressed | 2,251 | 450 | −0.0018 | −0.08 | 0.2514 | DEAD |
| GBP/USD | climatology/1.0 | 3,498 | 699 | 0.0000 | 0.00 | 0.2508 | DEAD |
| GBP/USD | persistence/1.0 | 3,493 | 698 | **+0.0106** | 0.56 | 0.2509 | DEAD |
| GBP/USD | random_walk/1.0 | 3,498 | 699 | −0.4791 | −25.34 | 0.2500 | INSUFFICIENT |
| GBP/USD | regime_conditional:volatility_compressed | 2,158 | 431 | **+0.0329** | 1.37 | 0.2517 | DEAD |
| BTC/USD | climatology/1.0 | 2,937 | 587 | 0.0000 | 0.00 | 0.2506 | DEAD |
| BTC/USD | persistence/1.0 | 2,937 | 587 | −0.0027 | −0.13 | 0.2505 | DEAD |
| BTC/USD | random_walk/1.0 | 2,937 | 587 | −0.5247 | −25.42 | 0.2500 | INSUFFICIENT |
| BTC/USD | regime_conditional:volatility_compressed | 805 | 161 | −0.0398 | −1.01 | 0.2538 | DEAD |

**ACTIVE cells: 0 of 12.** Every Brier score falls in [0.2500, 0.2538] — the
coin-flip value is 0.2500. Every posterior mean lands in [0.4817, 0.5247]. The
largest lift the platform has ever produced is +0.0329 at z = 1.37, and it is
recorded as DEAD.

Decisions across all three instruments: **long 1,511, short 496, flat 33,088 —
94.28% flat.** Nothing was told to prefer flat. `flat` is evaluated at exactly
zero as one candidate among the others, and it wins because no forecast clears a
10 bps round trip. **M93-Zero reproduced automatically by a wired system rather
than argued in a document.**

## The registry was wrong, and this is what it got wrong

The first run over three instruments reported **two ACTIVE entries**: GBP/USD
`persistence` at +0.0106 and GBP/USD `regime_conditional` at +0.0329. Both were
computed on raw counts of 3,493 and 2,158 observations.

Those counts are 5-day forecasts emitted daily. Each shares four days of its
window with its neighbour, so the independent evidence is roughly `n/5`:

| Cell | n | n_eff | lift | standard error | z | correct verdict |
|---|---:|---:|---:|---:|---:|---|
| GBP/USD persistence | 3,493 | 698 | +0.0106 | 0.0189 | **0.56** | DEAD |
| GBP/USD regime_conditional | 2,158 | 431 | +0.0329 | 0.0241 | **1.37** | DEAD |

Neither clears 1.96. Across **nine judged cells at α = 0.05, 0.45 false positives
are expected by chance** — and two were reported. The registry was not finding a
weak edge worth nurturing; it was laundering a coin flip into a stored belief.

The fix is `SIGNIFICANCE_Z = Decimal("1.96")` in the status rule, with
`effective_sample` and `lift_z` as first-class recorded fields, and ranking on
`lift_z` rather than raw lift. Two regression tests pin the observed numbers
directly:
`test_the_gbp_usd_persistence_cell_is_dead` and
`test_the_gbp_usd_regime_cell_is_dead`. The gate cannot be loosened without a
test naming the exact cells it would re-admit.

Three further tests guard the ways the gate could be gamed:

- **`test_a_forecaster_cannot_reach_active_by_emitting_more_often`** — doubling the
  emission rate at a fixed horizon doubles the raw count and the overlap together,
  so `z` is unchanged. Without this, any dead cell could be resurrected by
  sampling more finely.
- **`test_the_same_lift_survives_on_a_large_enough_independent_sample`** — the very
  same +0.0329 becomes ACTIVE at n_eff = 8,000. The gate rejects weak *evidence*,
  not small *effects*; this is why it is on `z` and not on lift.
- **`test_ranking_is_on_significance_not_raw_lift`** — the lower-ranked entry has the
  larger raw lift, asserted explicitly.

**This is the honest summary of the defect: an unvalidated threshold behaved
exactly as an unvalidated threshold does. It was caught because the loop produced
a number that could be checked, not because the design anticipated it.**

## Abstention is reported, never netted out

`random_walk` shows lift −0.4907 and abstention 1.000. It emits p = 0.5 on every
bar, and `_hit_rate` counts p = 0.5 as a miss — a deliberate anti-gaming rule, so
a producer cannot manufacture a hit rate by declining to have a view. A 100%
abstainer is therefore recorded **INSUFFICIENT, not DEAD**: it expressed no view
and has not been refuted. Confusing silence with failure would be a different
error, and the `abstention_rate` field exists so the distinction is visible in the
record rather than resolved by an argument.

## Verification

| Gate | Result |
|---|---|
| `ruff check` | All checks passed |
| `black --check` | 11 files unchanged |
| `mypy` (strict) | Success: no issues found in 8 source files |
| `lint-imports` | **52 contracts kept, 0 broken** — including *"forecast is a leaf — it imports nothing from aurum_core"* |
| `pytest` (forecast modules) | **85 passed** |
| `pytest` (full suite) | **13,303 passed, 0 failed**, 3,324 skipped |
| Determinism | Re-run produced a byte-identical `loop_result.json` |
| Credential scan | `git grep -nIE "lse_live_[0-9a-fA-F]{32}"` — no match in tracked files |

The 18 collection errors in the full run are `psycopg.OperationalError: connection
refused` on port 5432 — PostgreSQL is not running in this container. They occur in
modules untouched by this work. Run **without** `--junit-xml`, per KF-010; the
reporter also crashes folding skips, so `--no-summary` was required to obtain the
counts at all.

## What this does and does not establish

**VERIFIED FACT.** A forecast can now be produced, stored, decided on, resolved,
scored, folded into a posterior, and written to a knowledge registry, on one call
path, over real data, deterministically, with no human in the loop. Four baseline
producers and three instruments have been measured. All twelve cells are at or
below chance.

**VERIFIED FACT.** No producer in this set has a detectable directional edge at
a 5-day horizon on these three instruments. The strongest candidate is 1.37
standard errors from zero on overlapping windows.

**NOT ESTABLISHED.** That no edge exists. Four naive baselines at one horizon on
three liquid instruments is a narrow search, and a negative result over it is
evidence about *these producers*, not about the instruments. The loop's value is
that it now costs a command to test the next hypothesis, and the answer arrives
with a z-score attached instead of a narrative.

**The falsification target this sets up:** any future producer must beat
`climatology` by more than 1.96 standard errors *on the effective sample*, and
must clear a 10 bps round trip, before the system will do anything other than say
`flat`. Both conditions are now enforced by code that has already refused two
candidates.

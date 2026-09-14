# Intelligence Layer — Audit, Gap Analysis, and the One Piece Built

**Date:** 2026-09-14
**Published artifact:** https://claude.ai/code/artifact/dbf238b9-85b1-43e7-a96d-4bfa8d1e2b9b
**Instruction followed:** audit before writing code; build only what is genuinely absent.

## Audit — five of six layers already exist

| # | Requested layer | Already written | LOC | Reach | Verdict |
|---|---|---|---|---|---|
| 1 | Cause Intelligence / CauseGraph | `knowledge_graph_engine` (`Graph`, `Edge`, `build_edge`, `diff_graphs`, dependency/dependents closure), `causal_reasoning` (`Assumption`, `ReasoningContext`, `Counterfactual`), `symbolic_reasoning` (unification, backward chaining) | 7,422 | 0% | Exists — **unscoreable** |
| 2 | Participant Intelligence | `participants` (`ActivityRegime`, `ActivityFeatures`, `TickActivityAttacher`, `CotFeatures`, `CrossMarketAttacher`, `LeakageReport`, `validate_no_leakage`), `behavioural_finance` (observation lifecycle + confidence) | 2,246 | 0% | Exists — wire |
| 3 | Forecast Engine | M99 shipped registry/records/invariants. **Producer genuinely absent** | — | — | **The real gap** |
| 4 | Opportunity Engine | `edge.metrics.compute_expectancy` (*realised* only); `decision_engine` + `decision_graph` inert | 4,754 | 0% | **Forward EV built today** |
| 5 | Learning Engine | `probability.bayesian` — `compute_beta_posterior`, `update_posterior` (**0 source callers**) | 1,339 | 0% | Exists — wire |
| 6 | Edge Discovery | `alpha_discovery`, `discovery`, `relationship_discovery`, `feature_mining`, `edge_intelligence` | ~9,700 | 0% | Becomes a query |
| | **Total for these six layers** | | **~25,500** | **0%** | |

## The finding that governs the build

**"USD weakness 35%" has no `resolution_key`.** M99's `Forecast` type refuses to
construct without one. There is no observation, ever, that establishes what fraction
of a past move a given driver caused — a causal attribution is an interpretation, not
a forecast, and cannot enter the registry.

**The resolvable form:** a cause is not an attribution about the past, it is a
*conditioning variable* whose reliability is measured by the forecasts it conditions.

| Unresolvable | Resolvable |
|---|---|
| "USD weakness caused 35% of the gold rally" | "Conditional on USD weakness, P(XAU up 5d) = 0.58" |
| no resolution key | `resolution_key = "XAU/USD:close:+5d"` |
| weight asserted by the producer | weight **is** the measured lift over `baseline_id` |
| never scored, never wrong, never learned from | dies when it stops beating its baseline |

Consequences: **"cause reliability" (item 5) is the calibration of a conditional
producer against its baseline** — M99 already carries `baseline_id` for exactly this,
and `update_posterior` is the Bayesian update over it. **"Recurring causes" (item 6)
is a `GROUP BY` over the registry**, not a 9,700-line engine.

## Built: `forecast/expectancy.py` (207 lines, 11 tests)

`edge.metrics.compute_expectancy` scores *realised* observations. Nothing converted a
*forward* distribution into the expected value of an action. That is item 4.

- **Costs cannot be omitted.** A cost defaulting to zero is how "even perfect
  prediction loses money" goes unnoticed.
- **`flat` is a candidate, not a fallback** — evaluated at zero alongside the others,
  so "no trade without positive EV, no exceptions" is *flat being unbeatable by a
  negative number*, not a guard a caller can skip.
- **Payoffs must cover every outcome**; a missing one would be silently scored zero.
- **Units must match and be stated.**
- `required_edge(cost, move)` = `C / 2M` — 3.1 points on 5-day gold at 10 bps.

**The decisive test — M93-Zero as a unit test.** A 5-point edge on a 100 bps move
grosses 10 bps; a 10 bps round trip takes all of it; `is_viable` is `False`; the
system answers `flat`, without a special case.

## Verification

```
43 passed                                  forecast package (32 + 11)
All checks passed!                         ruff
8 files would be left unchanged            black
Success: no issues found in 6 source files mypy strict
Contracts: 52 kept, 0 broken               import-linter (leaf contract holds)
13,261 passed, 3,324 skipped, 0 failed     full suite, no regressions
```

## Next, in order

1. **A forecast producer** — climatology, persistence, random walk. These are also the
   baselines everything must beat. *1 week.*
2. **Call `update_posterior`.** Written, tested, zero callers. *1 day.*
3. **A conditional producer** with one named conditioner and a baseline — layer 1 in
   its resolvable form. *1 week.*
4. **The discovery query** — group scores by producer, rank by expectancy, stability,
   sample size, calibration. *2 days.*
5. **Wire `participants` features as conditioners.** Layer 2, reused not rebuilt. *1 week.*

**Do not build:** a second cause graph (7,422 lines exist — add a weight to `Edge` if
it is ever wired); a participant model that names *who* traded (the venue `side` field
is the maker's, and the LSE crypto feed has no side at all in 100% of 2.5M ticks).

## Standing objection

All of this is apparatus. It makes the programme able to be wrong quickly and cheaply,
which is worth a lot and is not an edge. The honest expectation is that the first three
producers all lose to their baselines, discovered in weeks. **That is the apparatus
working, not failing.**

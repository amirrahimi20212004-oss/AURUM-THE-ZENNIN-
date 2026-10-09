# M104 — Causal Edge Discovery Engine

**Date:** 2026-09-15
**Published artifact:** https://claude.ai/artifact/J1KyUhLTk9t2LRApP6Q6KB
**Reproduce:** `apps/core/scripts/research/m104/discover.py "EUR/USD" "GBP/USD" "BTC/USD"`
**Raw output:** [`discovery_result.json`](discovery_result.json)

> **Headline.** The engine ran, and it found nothing that survives scrutiny.
> More usefully, it found that **its own parametric statistics would have
> reported six discoveries**, and that they are artifacts of the test rather
> than facts about markets. The deliverable of this milestone is the
> apparatus that established that.

---

## 1. Gap analysis

### What already exists

| Capability | Where | Verdict |
|---|---|---|
| Lift, hit rate, per-cell z, decay | `forecast.knowledge` | **Reuse** — single source of truth |
| Log loss, Brier, CRPS, PIT | `forecast.scoring` | **Reuse** |
| Paired baseline superiority | `forecast.skill` | **Reuse** |
| Bayesian belief update | `probability.bayesian` | **Reuse** |
| Bonferroni (as a confidence level) | `research.validation` | **Reuse** — keeps its role for confirmatory gates |
| Correlation, cointegration, half-life | `relationship_discovery.statistics` | Real content, **imprisoned**: the package imports SQLAlchemy, so nothing that must run without a database can reach it |

### What is dead code

A module-level reachability audit (`docs/evidence/programme-review/reachability.py`)
run at the start of this milestone:

```
modules                     14/52 reachable
source reachable              48,368  (40.0%)
source UNREACHABLE            72,439  (60.0%)
tests guarding dead code      91,304  (6,961 test functions)
```

**Every module M104 might have reused is in the unreachable set:**
`feature_mining` (2,653), `discovery` (2,466), `causal_reasoning` (2,417),
`hypothesis_generation` (2,057), `edge_intelligence` (1,977),
`knowledge_graph_engine` (1,970), plus `relationship_discovery`,
`alpha_discovery` and `hypothesis_engine`. Inspection shows why they could
not simply be wired up: `hypothesis_engine`, `alpha_discovery` and
`behavioural_finance` are database lifecycle scaffolding — `Base`,
`ObservationRow`, `record_event`, status transitions — with no analytical
content at all. They store verdicts; they do not reach them.

### What was genuinely absent

**The platform had no normal CDF and no quantile function.** `math.erf`
appeared in no source file. A z-score could therefore never become a
p-value, and without p-values a family-wise correction is not expressible.
That is the gap M104 actually needed to fill, and everything else in the new
package follows from it.

### Correction to the brief

Rule 9 states that `update_posterior` has **0 source callers** and that the
milestone fails if it remains unused. That was true when it was written and
is not true now: M102's battery wired it (`battery.py:455`), and this
milestone's engine calls it once per driver per cell — **81 posterior
updates** in the recorded run. The rule is satisfied; the premise needed
updating.

---

## 2. Architecture

```
observable condition  ──►  Driver          (named, with observable_via)
                           Hypothesis      (driver × instrument × horizon × baseline)
                              │
                              ▼
   forecast.forecast_regime_conditional  ──►  Forecast  (ternary, baselined)
                              │
                              ▼
        resolve against a real bar  ──►  Resolution
                              │
                              ▼
     log loss · Brier · CRPS · PIT   ──►  Score
                              │
                              ├──►  probability.update_posterior   (belief)
                              └──►  forecast.knowledge.build_entry (per-cell z)
                              │
                              ▼
        causal_discovery.stouffer_z    (combine cells, instrument-grouped)
        causal_discovery.two_sided_p   (z → p, via the new normal CDF)
        causal_discovery.assess_family (Bonferroni + BH over drivers AND pairs)
                              │
                              ▼
                    PLACEBO GATE (rotation null)  ──►  status
```

`aurum_core.causal_discovery` is a leaf, enforced by a new import-linter
contract (**53 kept, 0 broken**). It computes nothing that `forecast`
already computes: `DriverReliability` *carries* win rate, lift, Brier and
log loss rather than recomputing them, because the last two milestones were
both spent repairing a metric that had drifted from its twin.

---

## 3. What ran

| | |
|---|---|
| Drivers tested | 11 |
| Driver pairs tested | 41 |
| **Family size** | **52** |
| Forecasts emitted, resolved, scored | **123,044** |
| Cells (instrument × horizon) | 9 |
| Bayesian posterior updates | **81** |
| Drivers reaching SUPPORTED | **0** |

---

## 4. The defect this milestone found in itself

The first run promoted **six drivers to SUPPORTED**. All six were wrong,
for two separate reasons, each caught by a different check.

### 4a. `stouffer_z` inflated every combined z by 3×

The first implementation took a flat list of cell z-scores and an
`independent_groups` count, summed **every** z, and divided by
`sqrt(groups)`. That inflates the result by exactly `len(zs) / groups` — a
factor of **3** for nine cells across three instruments.

| | first version | corrected |
|---|---:|---:|
| Nine cells at z = −3, three instruments | **−15.59** | **−5.20** |

Per-cell z-scores near −3 became a combined **−22.6**. The module's own
docstring warned about precisely this error while the code committed it.

The fix removes the possibility rather than the instance: `stouffer_z` now
takes `dict[group, list[z]]`, averages within a group (treating correlated
cells as perfectly correlated — the conservative end) and combines across
groups. **An optional correctness parameter is one somebody will leave out**,
so the grouping is now impossible to omit. SUPPORTED went 6 → 2.

### 4b. The parametric null is not standard normal

Converting z to p through `normal_cdf` assumes the null distribution of
`lift_z` is N(0,1). The rotation test shows it is not. Rotating a driver's
own condition series — preserving its autocorrelation exactly, destroying
only its alignment with returns — gives these nulls:

| Driver | placebo median | placebo range |
|---|---:|---|
| `volatility_compression` | −0.88 | −6.72 … +3.36 |
| `regime_transition` | −2.68 | −5.87 … +1.49 |
| `trend_exhaustion` | −2.09 | −4.73 … +1.41 |
| `momentum_continuation` | −1.79 | −6.57 … +0.66 |

**The null is centred well below zero and is over-dispersed.** Conditioning
on any sparse, persistent series degrades the forecast relative to the
unconditional baseline, whether or not the series carries information. This
is M102's "conditioning spends sample without buying information" measured
directly as a null distribution.

The consequence is severe and quantified:

| Driver | parametric p | **empirical p** | verdict |
|---|---:|---:|---|
| `volatility_compression` | 0.000000 | **0.040** | CANDIDATE |
| `regime_transition` | 0.000000 | **0.080** | **REJECTED** |
| `trend_exhaustion` | 0.006316 | **0.360** | **REJECTED** |
| `momentum_continuation` | 0.066651 | **0.480** | **REJECTED** |

`regime_transition` was SUPPORTED at p ≈ 0 on the parametric test and is
rejected at p = 0.08 on its own null. `momentum_continuation`'s real z
(−1.83) is **indistinguishable from its placebo median** (−1.79) — the
clearest possible demonstration that the apparent effect *is* the artifact.

---

## 5. Result

**Zero drivers are SUPPORTED. One is a CANDIDATE, at the resolution floor.**

`volatility_compression` (z = −7.54, 0 of 24 rotations as extreme) reaches
an empirical p of 0.040. That is the smallest p-value 24 rotations can
express: a rotation test's floor is `1/(rotations+1)`.

To certify it at the family-wide Bonferroni threshold — 0.05/52 = **0.00096**
— would require **1,039 rotations**, roughly 11 hours of compute. This is
stated as a number rather than a caveat because it is the honest boundary of
what this evidence can support: the study is powered to *reject*, and is not
powered to *confirm*.

### Pairs

41 pairs were tested and all 41 were carried into the same family as the
drivers, which is why the threshold is 0.05/52 rather than 0.05/11. The best
pair reaches p = 0.215. 24 of 41 show positive `excess_over_marginals`,
which at these p-values is what chance produces.

### Rule 1's research objects

139 moves of ≥2% over 5 days in 3,462 days. The driver-presence table is
reported with the all-days base rate beside it, because the share alone is
meaningless: `trend_expansion` precedes 63.3% of big moves and occurs on
49.1% of all days — an excess of 14 points, which is the only part carrying
information, and which the driver's own z-score (−0.35, rejected) shows is
not predictive of *direction*.

---

## 6. Kill gates

| Gate | Rule | Status |
|---|---|---|
| Observability | `require_observable()` raises on 7 named claims | **Active** — enforced in `build_driver_series` |
| Resolution path | a `Hypothesis` without instrument, horizon or baseline cannot be constructed | **Active** |
| Family-wide correction | drivers **and** pairs in one family; cherry-picking the family is pinned by test | **Active** |
| Independence | cells sharing an instrument count once | **Active** — after the 3× repair |
| Placebo | a driver must beat its own rotated series | **Active** — killed 3 of 4 screened |
| Rotation floor | a verdict may not claim a p below `1/(rotations+1)` | **Active** — caps the best result at CANDIDATE |

**The milestone-terminating condition, stated plainly:** if no driver
reaches SUPPORTED under a family-wide correction *and* its own rotation
null, the correct conclusion is that this driver family carries no
directional information — not that the thresholds need loosening. That is
the condition currently met.

---

## 7. Verification

| Gate | Result |
|---|---|
| `ruff` / `black` / `mypy --strict` | clean |
| `lint-imports` | **53 kept, 0 broken** — including the new `causal_discovery is a leaf` |
| `pytest` (new modules) | 55 passed |
| `pytest` full suite | **13,423 passed, 0 failed**, 3,324 skipped |
| Credential scan | no match in tracked files |

The 18 collection errors are `psycopg` connection-refused on port 5432 —
PostgreSQL is not running in this container — in modules untouched here.

### A second flaw, found while reading the output

The first run used one fixed cross-market reference for every instrument, so
EUR/USD was its own reference and `cross_market_confirmation` fired on every
bar (base rate **1.000**) — a degenerate condition contributing nothing for a
third of the cells. Fixed to select a different market per instrument, and
the run repeated.

---

## 8. Standing of the claims

**VERIFIED FACT.** The loop runs end to end: an observable condition becomes
a driver, a driver becomes a hypothesis with a mandatory resolution path,
the hypothesis becomes ternary forecasts that resolve against real bars, the
forecasts are scored on four proper metrics, beliefs are updated
(81 posterior updates), and drivers are ranked against the family that
produced them.

**VERIFIED FACT.** No driver in this set reaches SUPPORTED. One reaches
CANDIDATE at the rotation floor.

**VERIFIED FACT.** The null distribution of conditional `lift_z` is not
standard normal on this data: rotation medians run −0.88 to −2.68. Any
verdict derived from `normal_cdf` alone is therefore unreliable, and one
driver's p moved from 0.000000 to 0.080 when measured against its own null.

**INFERENCE (high confidence).** The negative null is the same mechanism
M102 measured: conditioning shrinks the estimation sample, so the
conditional base rate is noisier than the unconditional one, and a noisier
estimate scores worse. The rotation test reproduces it with no signal
present at all.

**NOT ESTABLISHED.** That `volatility_compression` carries no information.
It survived 24 rotations; it was not tested against 1,039. The honest state
is *unresolved at this compute budget*, and the number is recorded so the
question can be closed rather than re-litigated.

**NOT ESTABLISHED.** That causal discovery cannot work here. Eleven
OHLC-derived drivers on three instruments is a narrow search, and M103
already established that the inputs most likely to carry participant
information — aggressor flow, order-book liquidity — are not observable from
this vendor at all.

---

## 9. What this changes for the next milestone

The bottleneck has moved again, and precisely:

1. **A parametric p-value is not usable on this statistic.** Every future
   driver verdict needs a rotation null. Budget for it.
2. **The family is the unit of judgement.** 11 drivers cost 55 pairs; a
   search twice the size costs four times the correction.
3. **More drivers of this kind will not help.** They are all functions of
   the same OHLC series, and the rotation null shows what conditioning on
   such a series does when it carries nothing. New *information* — a
   different data source — is the only thing that changes the answer, which
   is the same conclusion M103 reached from the other direction.

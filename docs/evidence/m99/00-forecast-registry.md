# M99 — Forecast Registry: BUILT

**Date:** 2026-09-14
**Status:** **SHIPPED.** `aurum_core.forecast` exists, passes 32 tests, mypy strict,
ruff, black and a new import-linter contract. No research risk; this is apparatus.

## What was built

A domain-independent leaf module, `apps/core/src/aurum_core/forecast/`:

| File | Lines | Purpose |
|---|---|---|
| `models.py` | 235 | `Forecast`, `Resolution`, `Score` + construction-time invariants |
| `registry.py` | 164 | `ForecastRegistry` port + `InMemoryForecastRegistry` reference impl |
| `scoring.py` | 166 | Log loss, multi-class Brier, CRPS, PIT, PIT histogram |
| `identity.py` | 85 | Content-addressed `forecast_id` |
| `__init__.py` | 75 | Public interface |

## Why a leaf

`edge` already imports `research` (`edge/ingestion.py:81-82`). A registry callable
by both the component that *resolves* and the component that *scores* cannot live
in either without cycling the graph. `aurum_core.forecast` imports nothing from
`aurum_core`, enforced by a new import-linter contract — **52 contracts kept, 0 broken.**

## The invariants, enforced at construction

- `resolves_at` must be **strictly after** `created_at`. A forecast that resolves
  in its own past is a retrospective description.
- `resolution_key`, `baseline_id`, `decision_relevance`, `producer`, `instrument`
  must all be non-empty. `baseline_id` makes "beats a simpler baseline" a check
  rather than an aspiration; `decision_relevance` is where research theatre is refused.
- Probabilities non-empty, each in `[0,1]`, summing to 1 within tolerance.
- **`Forecast` has no outcome field** — it cannot be written retrospectively.
- **`Resolution` has no probability field** — it cannot smuggle a prediction.
- **`unresolvable` requires a stated reason.** Silently dropping unresolvable
  forecasts is how a registry acquires the survivorship bias of KF-009.

## The invariants only the registry can enforce

- A resolution before `resolves_at` is **refused** — resolving early reads the
  outcome before the forecast was checkable.
- A score whose `scorer` equals the forecast's `producer` is **refused** — a
  forecaster that writes its own score is not being measured.
- Re-emitting an identical forecast is idempotent; recording a *different*
  forecast under an existing id is refused.
- `dead_forecasts()` — resolved-but-unscored plus unresolvable. **This is the
  query M97 existed to make possible.**

## What was deliberately not built

Binary calibration — Brier, ECE, MCE, reliability buckets, probability and
confidence drift — already exists in `edge.calibration` with 166 passing tests and
is **not reimplemented**. `forecast.scoring` adds only the distributional metrics
the platform lacked. This mirrors the discipline `probability/calibration.py`
already documents in the other direction.

## The M100 gate, in miniature

`test_pit_is_flat_for_a_well_calibrated_synthetic_forecaster` runs 4,000 forecasts
from a forecaster stating the true probabilities and asserts the PIT mass lands in
proportion to them. **If it fails, the scoring harness is wrong and no real
forecaster should be pointed at it.** It passes.

## Verification

```
32 passed in 0.40s                      (new module)
Contracts: 52 kept, 0 broken            (import-linter)
All checks passed!                      (ruff)
Success: no issues found in 5 source files  (mypy strict)
13,250 passed, 3,324 skipped, 0 failed  (full suite, no regressions)
```

## Correction to M96, and a new critical defect

The full-suite run surfaced that my earlier M96 figure — "16,542 collect but only
4,303 run" — **was wrong**. 4,303 was an artefact of `--junit-xml` crashing pytest's
terminal reporter partway through and truncating the session. Run without it, the
suite completes: **13,250 passed, 3,324 skipped, 0 failed.** About 80% runs without
a database, not 26%.

Recorded as **KF-010**, severity critical: **a CI job using `--junit-xml` reports
green while silently skipping 9,818 tests**, including every file alphabetically
after `test_edge_i`. The only signal is one `INTERNALERROR` line above a passing
summary. Mitigation: assert in CI that passed+skipped equals the collected count.

## Next

M100 — point a deliberately trivial forecaster at daily horizons across the M98
universe, resolve it, score it, and wire `update_posterior` (which still has zero
source callers). The apparatus is now in place; that is the loop proof.

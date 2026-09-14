"""The three forecast-lifecycle records, and the invariants that make the
lifecycle enforceable rather than aspirational.

**Why this module exists.** `edge.observations.EdgeObservation` fuses a
forecast and its outcome into one record: `outcome` is one of its eleven
*required* fields and `expected_probability` is one of its forty-nine
*optional* ones. A prediction therefore cannot be recorded before it
resolves — the type makes an unresolved forecast unrepresentable, so
every calibration statistic the platform computes scores a probability
that was attached retrospectively to an already-finished trade. M97
traced the consequence: `expected_probability` has zero suppliers in
source, so `edge.calibration.compute_brier_score` returns `None`.

**The fix is structural, not procedural.** Splitting the lifecycle into
three records makes the illegal state unrepresentable in the *other*
direction: a `Forecast` has no outcome field, so it cannot be written
after the fact; a `Resolution` has no probability field, so it cannot
smuggle a prediction; and a `Score` is a third record, so a producer
cannot mark its own work.

**Leaf discipline.** This package imports nothing from `aurum_core`. That
is not stylistic. `edge` already imports `research`, so a resolver
callable by both the component that *resolves* (`research.execution`) and
the component that *scores* (`edge.calibration`) cannot live in either
without cycling the dependency graph. A leaf that imports nothing can be
imported by everything. The import-linter contract "forecast is
stdlib-only" enforces it.

**Determinism.** Exact `Decimal` arithmetic throughout, matching
`edge.calibration`'s convention. No float, no randomness, no fitting.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from typing import Literal

ForecastType = Literal["direction", "magnitude", "regime", "execution"]
"""The four forecast families. Each is a discrete probability
distribution over its own named outcomes; `resolution_key` says how the
realised outcome is looked up, and the vocabulary of outcome names is the
producer's to declare — this module does not enumerate regime names or
direction labels, because doing so would make a leaf module the arbiter
of domain vocabulary."""

Outcome = Literal["resolved", "unresolvable"]
"""A resolution either observed the outcome or established that it never
can be. **`"unresolvable"` is a recorded state, never a silent drop** —
dropping unresolvable forecasts is how a registry develops the
survivorship bias M92 found in the equity panel and M98 found again in
the vendor's own catalogue (KF-009)."""

PROBABILITY_SUM_TOLERANCE = Decimal("0.000001")
"""Probabilities must sum to one within this tolerance. Non-zero because
a producer dividing counts into `Decimal` may land a few units in the
last place away from exactly one; small enough that a genuinely
unnormalised distribution is still rejected."""


class ForecastInvariantError(ValueError):
    """A record was constructed that would break the lifecycle.

    Raised at construction time, never at write time, so that an invalid
    forecast cannot exist in memory long enough to be logged, passed
    around, or partially persisted.
    """


@dataclass(frozen=True, slots=True)
class Forecast:
    """A claim about the future that can be checked later.

    Carries **no outcome and no score**. Both live in separate records,
    which is what prevents this type from being written retrospectively.
    """

    forecast_id: str
    """Content hash over every field below. See `identity.compute_forecast_id`.
    Re-emitting an identical forecast is therefore idempotent, and altering
    any part of one produces a different id rather than overwriting the
    original."""

    created_at: datetime
    producer: str
    """Module and version that emitted this. A miscalibrated forecaster has
    to be identifiable, or calibration measures the platform rather than
    any component of it."""

    instrument: str
    """M98 measured the universe at roughly 425 effectively independent
    instruments against the five the source code referenced. Breadth is
    what closes the calibration loop inside a working timeframe, so every
    forecast is instrument-scoped from the first field."""

    forecast_type: ForecastType
    horizon: str
    """Human-readable horizon label — `"1h"`, `"1d"`, `"5d"`, `"20d"`.
    Free text because the registry groups by it; `resolves_at` is the
    field that actually decides when this becomes checkable."""

    probabilities: dict[str, Decimal]
    """Discrete distribution over named outcomes. Must be non-empty, each
    value in `[0, 1]`, summing to one within `PROBABILITY_SUM_TOLERANCE`."""

    resolves_at: datetime
    """**Required, and must be after `created_at`.** A forecast whose
    resolution point is not in its own future is a description of the
    past wearing a forecast's shape."""

    resolution_key: str
    """**Required, non-empty.** Names what to look up to check this — an
    instrument and field, a fill identifier, a regime label source. A
    producer that cannot say what would settle its claim has not made
    one."""

    baseline_id: str
    """**Required.** The simpler model this claims to beat. Without it,
    "outperforms a simpler baseline" is an aspiration rather than a
    check, and the registry cannot compute the comparison at all."""

    decision_relevance: str
    """**Required, non-empty.** The decision that consumes this forecast.
    A distribution no decision consumes is research theatre by the
    project's own definition, and this field is where that gets refused."""

    confidence: Decimal | None = None
    """The producer's own stated confidence, on whatever scale it
    documents. Optional and deliberately unconstrained: it is scored
    against outcomes like everything else, never trusted."""

    uncertainty: Decimal | None = None
    """The producer's own dispersion measure. Same status as
    `confidence`."""

    rationale: str = ""
    evidence: tuple[str, ...] = ()
    """References to the evidence this rests on — document paths, run
    ids, dataset hashes. Free-form because a leaf module cannot know the
    platform's citation scheme."""

    def __post_init__(self) -> None:
        if self.resolves_at <= self.created_at:
            raise ForecastInvariantError(
                f"resolves_at ({self.resolves_at.isoformat()}) must be strictly after "
                f"created_at ({self.created_at.isoformat()}); a forecast that resolves "
                "in its own past is a retrospective description, not a forecast"
            )
        for name in (
            "resolution_key",
            "baseline_id",
            "decision_relevance",
            "producer",
            "instrument",
        ):
            if not getattr(self, name).strip():
                raise ForecastInvariantError(f"{name} must be a non-empty string")
        if not self.probabilities:
            raise ForecastInvariantError("probabilities must not be empty")
        for outcome, p in self.probabilities.items():
            if not outcome.strip():
                raise ForecastInvariantError(
                    "probability outcome names must be non-empty"
                )
            if p < 0 or p > 1:
                raise ForecastInvariantError(
                    f"probability for {outcome!r} is {p}, outside [0, 1]"
                )
        total = sum(self.probabilities.values(), Decimal(0))
        if abs(total - Decimal(1)) > PROBABILITY_SUM_TOLERANCE:
            raise ForecastInvariantError(
                f"probabilities sum to {total}, not 1 (tolerance "
                f"{PROBABILITY_SUM_TOLERANCE}); an unnormalised distribution cannot be scored"
            )


@dataclass(frozen=True, slots=True)
class Resolution:
    """What actually happened. Carries no probability of any kind."""

    forecast_id: str
    resolved_at: datetime
    outcome: Outcome
    resolver: str
    """Which component established this. A resolver that is also the
    producer is not refused here — it is refused by the registry, where
    the forecast is available to compare against."""

    observed_outcome: str | None = None
    """The name, from the forecast's own `probabilities` keys, of what
    occurred. `None` exactly when `outcome == "unresolvable"`."""

    observed_value: Decimal | None = None
    """The realised quantity where one exists — a return, a cost, a fill
    price. Optional because regime and direction forecasts resolve to a
    label, not a number."""

    unresolvable_reason: str = ""

    def __post_init__(self) -> None:
        if self.outcome == "resolved":
            if not (self.observed_outcome or "").strip():
                raise ForecastInvariantError(
                    "a resolved Resolution must name observed_outcome"
                )
            if self.unresolvable_reason:
                raise ForecastInvariantError(
                    "unresolvable_reason must be empty on a resolved Resolution"
                )
        else:
            if self.observed_outcome is not None:
                raise ForecastInvariantError(
                    "an unresolvable Resolution must not name an observed_outcome"
                )
            if not self.unresolvable_reason.strip():
                raise ForecastInvariantError(
                    "an unresolvable Resolution must state unresolvable_reason; "
                    "silently dropping it is how a registry acquires survivorship bias"
                )
        if not self.resolver.strip():
            raise ForecastInvariantError("resolver must be a non-empty string")


@dataclass(frozen=True, slots=True)
class Score:
    """One metric applied to one resolved forecast by one scorer."""

    forecast_id: str
    metric: str
    value: Decimal
    scorer: str
    """The component that computed this. The registry refuses a score
    whose scorer is the forecast's own producer — a forecaster that can
    write its own score is not being measured."""

    scorer_version: str
    scored_at: datetime

    def __post_init__(self) -> None:
        for name in ("metric", "scorer", "scorer_version"):
            if not getattr(self, name).strip():
                raise ForecastInvariantError(f"{name} must be a non-empty string")

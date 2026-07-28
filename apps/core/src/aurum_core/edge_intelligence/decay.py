"""Edge Decay Detection (`docs/73` §8, ADR-0057).

**This engine produces evidence and nothing else.** Milestone 55 states
the constraint directly -- "It must never automatically retire or modify
an edge" -- and the module enforces it structurally: there is no import
of any upstream mutator anywhere in this file, every function returns a
frozen dataclass, and a regression test proves no `edge_lifecycle` write
function (`register_edge`, `retire_edge`, `add_edge_evidence`,
`record_health_evaluation`) is reachable from this module at all.

Why evidence rather than automatic action, stated once here and again in
ADR-0057: decay signals are noisy, and every one of the five below can
fire for a benign reason. A rolling decline can be a normal drawdown
inside a still-profitable edge; a regime shift can be exactly the
condition the edge was designed for; significance loss can be a thin
sample rather than a dead edge. Retiring automatically on any of them
would destroy a working edge on a bad month, and would do so through a
code path no human reviewed. Producing evidence instead leaves the
irreversible act -- retirement -- with the operator, while still making
the case in full.

The five signals are exactly the five the milestone names.
"""

from dataclasses import dataclass
from decimal import Decimal
from typing import Literal

from aurum_core.edge.metrics import compute_expectancy
from aurum_core.edge.observations import EdgeObservation
from aurum_core.edge.reports import (
    MIN_GROUP_SAMPLE_SIZE_FOR_DEPENDENCY,
    compute_edge_decay_report,
)

DecaySignalKind = Literal[
    "rolling_performance_deterioration",
    "confidence_degradation",
    "feature_drift",
    "regime_shift",
    "significance_loss",
]

ALL_DECAY_SIGNAL_KINDS: tuple[DecaySignalKind, ...] = (
    "rolling_performance_deterioration",
    "confidence_degradation",
    "feature_drift",
    "regime_shift",
    "significance_loss",
)
"""Fixed order -- every report emits all five, detected or not, so two
reports are always structurally comparable (the milestone's mandatory
stable ordering)."""

_MIN_CONFIDENCE = Decimal("0.5")
"""Below this, `edge.metrics.compute_confidence_score` output is treated
as degraded. Reusing that shipped score rather than defining a second
confidence notion."""

_MIN_SIGNIFICANT_SAMPLE = MIN_GROUP_SAMPLE_SIZE_FOR_DEPENDENCY * 4
"""Statistical significance is not tested here -- no distributional
assumption is available and inventing one would be exactly the opaque
scoring the milestone prohibits. What *is* checkable is whether the
sample is large enough for significance to be claimed at all, so this
signal fires on sample inadequacy and says so plainly."""


@dataclass(frozen=True, slots=True, kw_only=True)
class DecaySignal:
    """One decay check: whether it fired, and the numbers behind it."""

    kind: DecaySignalKind
    detected: bool
    evidence: str
    observed_value: Decimal | None = None
    reference_value: Decimal | None = None


@dataclass(frozen=True, slots=True, kw_only=True)
class DecayReport:
    """`docs/73` §8. All five signals for one edge. Carries no
    recommendation -- `recommendations.py` reads this, and only an
    operator acts on that."""

    edge_id: str
    signals: tuple[DecaySignal, ...]
    detected_count: int


def _first_and_last_fold_expectancy(
    observations: tuple[EdgeObservation, ...], *, fold_count: int
) -> tuple[Decimal | None, Decimal | None]:
    folds = compute_edge_decay_report(list(observations), fold_count=fold_count)
    if len(folds) < 2:
        return None, None
    return folds[0].metrics.expectancy, folds[-1].metrics.expectancy


def detect_rolling_performance_deterioration(
    observations: tuple[EdgeObservation, ...], *, fold_count: int = 4
) -> DecaySignal:
    """`docs/73` §8. Compares the latest chronological fold's expectancy
    against the earliest, reusing the shipped
    `edge.reports.compute_edge_decay_report` folds rather than defining
    a second folding scheme."""
    first, last = _first_and_last_fold_expectancy(observations, fold_count=fold_count)
    if first is None or last is None:
        return DecaySignal(
            kind="rolling_performance_deterioration",
            detected=False,
            evidence=(
                "Insufficient resolved observations to compare the earliest and "
                "latest chronological folds; no deterioration claimed."
            ),
        )
    detected = last < first
    return DecaySignal(
        kind="rolling_performance_deterioration",
        detected=detected,
        observed_value=last,
        reference_value=first,
        evidence=(
            f"Latest-fold expectancy {last} versus earliest-fold {first}: "
            f"{'declined' if detected else 'did not decline'}."
        ),
    )


def detect_confidence_degradation(*, current_confidence: Decimal | None) -> DecaySignal:
    """`docs/73` §8. Reads the already-computed
    `edge.metrics.confidence_score`."""
    if current_confidence is None:
        return DecaySignal(
            kind="confidence_degradation",
            detected=False,
            evidence="No confidence score available; no degradation claimed.",
        )
    detected = current_confidence < _MIN_CONFIDENCE
    return DecaySignal(
        kind="confidence_degradation",
        detected=detected,
        observed_value=current_confidence,
        reference_value=_MIN_CONFIDENCE,
        evidence=(
            f"Confidence score {current_confidence} versus floor "
            f"{_MIN_CONFIDENCE}: {'below' if detected else 'at or above'} floor."
        ),
    )


def detect_feature_drift(
    observations: tuple[EdgeObservation, ...],
    *,
    baseline_conditions: tuple[str, ...],
    condition: str = "setup_type",
) -> DecaySignal:
    """`docs/73` §8. Drift is reported when the set of condition values
    actually observed no longer matches the caller's stated baseline.

    `baseline_conditions` is an explicit input rather than something
    inferred from an earlier window: inferring it would require this
    module to decide what "before" means, and two callers would get two
    different answers from the same data.
    """
    observed = tuple(
        sorted(
            {
                str(getattr(o, condition, None) or "unclassified")
                for o in observations
                if o.r_multiple is not None
            }
        )
    )
    baseline = tuple(sorted(set(baseline_conditions)))
    detected = bool(baseline) and observed != baseline
    return DecaySignal(
        kind="feature_drift",
        detected=detected,
        evidence=(
            f"Observed {condition} values {list(observed)} versus baseline "
            f"{list(baseline)}: {'drifted' if detected else 'unchanged'}."
            if baseline
            else (
                f"No baseline {condition} values supplied; drift cannot be "
                f"assessed and is not claimed."
            )
        ),
    )


def detect_regime_shift(
    *, previous_regime: str | None, current_regime: str | None
) -> DecaySignal:
    """`docs/73` §8. Both regimes are caller-supplied, for the same
    reason `detect_feature_drift`'s baseline is."""
    if previous_regime is None or current_regime is None:
        return DecaySignal(
            kind="regime_shift",
            detected=False,
            evidence=(
                "Regime context incomplete; no shift claimed. A missing regime "
                "is not evidence of stability."
            ),
        )
    detected = previous_regime != current_regime
    return DecaySignal(
        kind="regime_shift",
        detected=detected,
        evidence=(
            f"Regime {previous_regime!r} -> {current_regime!r}: "
            f"{'changed' if detected else 'unchanged'}."
        ),
    )


def detect_significance_loss(*, resolved_count: int) -> DecaySignal:
    """`docs/73` §8. Fires on sample inadequacy, and says exactly that
    -- no distributional test is performed (module docstring)."""
    detected = resolved_count < _MIN_SIGNIFICANT_SAMPLE
    return DecaySignal(
        kind="significance_loss",
        detected=detected,
        observed_value=Decimal(resolved_count),
        reference_value=Decimal(_MIN_SIGNIFICANT_SAMPLE),
        evidence=(
            f"{resolved_count} resolved observation(s) versus the "
            f"{_MIN_SIGNIFICANT_SAMPLE} required before significance may be "
            f"claimed: {'insufficient' if detected else 'sufficient'}."
        ),
    )


def detect_decay(
    observations: tuple[EdgeObservation, ...],
    *,
    edge_id: str,
    current_confidence: Decimal | None,
    baseline_conditions: tuple[str, ...] = (),
    previous_regime: str | None = None,
    current_regime: str | None = None,
    fold_count: int = 4,
) -> DecayReport:
    """`docs/73` §8. All five signals, always in
    `ALL_DECAY_SIGNAL_KINDS` order. Produces evidence only -- nothing in
    this call path writes anything (module docstring)."""
    resolved_count = sum(1 for o in observations if o.r_multiple is not None)
    signals = (
        detect_rolling_performance_deterioration(observations, fold_count=fold_count),
        detect_confidence_degradation(current_confidence=current_confidence),
        detect_feature_drift(observations, baseline_conditions=baseline_conditions),
        detect_regime_shift(
            previous_regime=previous_regime, current_regime=current_regime
        ),
        detect_significance_loss(resolved_count=resolved_count),
    )
    return DecayReport(
        edge_id=edge_id,
        signals=signals,
        detected_count=sum(1 for s in signals if s.detected),
    )


def summarise_win_rate_change(
    observations: tuple[EdgeObservation, ...], *, fold_count: int = 4
) -> tuple[Decimal | None, Decimal | None]:
    """`docs/73` §8. Earliest- and latest-fold win rate -- supporting
    evidence the health engine cites, computed with the shipped
    `edge.metrics.compute_win_rate`."""
    folds = compute_edge_decay_report(list(observations), fold_count=fold_count)
    if len(folds) < 2:
        return None, None
    return folds[0].metrics.win_rate, folds[-1].metrics.win_rate


def whole_sample_expectancy(
    observations: tuple[EdgeObservation, ...],
) -> Decimal | None:
    """Convenience re-export of the shipped computation, so callers of
    this module never need to import `edge.metrics` themselves."""
    return compute_expectancy(list(observations))

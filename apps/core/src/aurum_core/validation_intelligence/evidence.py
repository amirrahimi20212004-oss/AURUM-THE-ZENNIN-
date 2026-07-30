"""The hypothesis-to-evidence adapter (`docs/75` §4, ADR-0059).

**This is the seam, not the statistics.** `research.validation_science`
already defines `ValidationEvidenceInput` generically, and its own
`KNOWN_VALIDATION_TARGET_TYPES` already names `"hypothesis"` as a first
-class target kind (Milestone 51, ADR-0053) -- built before Milestone 56
existed, deliberately generic over "returns, regime labels, bias
attestations, parameter values" rather than coupled to any specific
upstream module. This module's only job is to convert a
`hypothesis_generation.CandidateHypothesis` plus the
`MarketObservation`s it rests on into that already-defined shape, so
every statistical computation downstream is the mature, already-shipped
Milestone 51 implementation -- never a second one.

Every numeric input is **caller-supplied, never inferred**, mirroring
`hypothesis_generation.observations`'s own "explicit input, never
autonomously fetched" discipline one layer down: an observation with no
recorded `magnitude` contributes nothing to the return series (excluded,
never treated as a zero), and out-of-sample observations, parameter
values, and health-score facts are all separate, explicit arguments --
this module has no way to fabricate any of them.
"""

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal

from aurum_core.hypothesis_generation.hypotheses import CandidateHypothesis
from aurum_core.hypothesis_generation.observations import MarketObservation
from aurum_core.research.validation_science.facts import ValidationEvidenceInput

_UNKNOWN_LABEL = "unknown"
"""Mirrors `ValidationEvidenceInput`'s own documented graceful
degradation for an unlabelled observation -- never dropped, never
`None`, always this literal (`facts.py` Context, `scientific_tests
.run_regime_segmentation`'s identical convention)."""


def _observation_reference(observation: MarketObservation) -> str:
    """The identical reference scheme `hypothesis_generation.patterns`
    uses, so the same observation is recognisable across both
    packages."""
    return f"{observation.domain}:{observation.subject}@{observation.observed_at.isoformat()}"


def _returns_and_labels(
    observations: tuple[MarketObservation, ...],
) -> tuple[tuple[Decimal, ...], tuple[str, ...], tuple[str, ...]]:
    """Returns, regime labels, and instrument labels, built together in
    one pass so all three stay index-aligned -- an observation missing
    `magnitude` is excluded from all three, never padded with a
    fabricated value."""
    returns: list[Decimal] = []
    regimes: list[str] = []
    instruments: list[str] = []
    for observation in observations:
        if observation.magnitude is None:
            continue
        returns.append(observation.magnitude)
        regimes.append(observation.regime or _UNKNOWN_LABEL)
        instruments.append(observation.asset or _UNKNOWN_LABEL)
    return tuple(returns), tuple(regimes), tuple(instruments)


@dataclass(frozen=True, slots=True, kw_only=True)
class EvidenceBundle:
    """`docs/75` §4. The `ValidationEvidenceInput` this validation run
    was built from, plus the two reference sets it was built from --
    kept so the run's own `validation_id` can be derived from an exact
    fingerprint of what was actually used, and so a reviewer can trace
    every return value back to the observation that produced it."""

    hypothesis: CandidateHypothesis
    evidence: ValidationEvidenceInput
    in_sample_references: tuple[str, ...]
    out_of_sample_references: tuple[str, ...]


def build_validation_evidence(
    hypothesis: CandidateHypothesis,
    *,
    in_sample_observations: tuple[MarketObservation, ...],
    out_of_sample_observations: tuple[MarketObservation, ...] = (),
    parameter_values: tuple[Decimal, ...] = (),
    trial_count: int = 1,
    edge_age_days: int = 0,
    baseline_health_score: Decimal | None = None,
    current_health_score: Decimal | None = None,
    market_exposure_fraction: Decimal | None = None,
    liquidity_robustness_score: Decimal | None = None,
    execution_robustness_score: Decimal | None = None,
    walk_forward_start: datetime | None = None,
    walk_forward_end: datetime | None = None,
    walk_forward_train_span_days: int = 90,
    walk_forward_test_span_days: int = 30,
) -> EvidenceBundle:
    """`docs/75` §4. Every field this function cannot honestly derive
    from a bare observation series -- `parameter_values`,
    `edge_age_days`, both health scores, `market_exposure_fraction`,
    and the liquidity/execution robustness scores -- is an explicit,
    optional, caller-supplied argument, mirroring `ValidationEvidenceInput`'s
    own documented stance that these facts are genuinely unavailable at
    this level of abstraction.

    `walk_forward_start`/`walk_forward_end` populate the identical
    fields `bias.detect_data_leakage` reads (`facts.py`'s own
    `ValidationEvidenceInput.walk_forward_start`/`walk_forward_end`) --
    the *same* window bounds `engine.py` passes to
    `walkforward.run_walk_forward_validation`, never a second,
    independently-supplied pair. Leaving this adapter's own window
    parameters absent while a walk-forward run elsewhere used a real
    window would falsely report a critical `data_leakage` finding purely
    from this adapter's own omission, not from any real leakage.

    The four bias-safety flags (`survivorship_safe`, `look_ahead_safe`,
    `selection_safe`, `optimisation_safe`, `publication_safe`) are
    deliberately **not** parameters here: this function does not attest
    to them, and `ValidationEvidenceInput`'s own defaults
    (`True`, i.e. "no problem detected") would otherwise let a caller
    silently assert cleanliness by omission. Any caller that has
    evidence of a bias problem must construct `ValidationEvidenceInput`
    directly and override the relevant flag -- this adapter only
    covers what a bare hypothesis and its observations can honestly
    attest to.
    """
    in_sample_returns, regime_labels, instrument_labels = _returns_and_labels(
        in_sample_observations
    )
    out_of_sample_returns, _, _ = _returns_and_labels(out_of_sample_observations)

    evidence = ValidationEvidenceInput(
        in_sample_returns=in_sample_returns,
        out_of_sample_returns=out_of_sample_returns,
        regime_labels=regime_labels,
        instrument_labels=instrument_labels,
        parameter_values=parameter_values,
        trial_count=trial_count,
        edge_age_days=edge_age_days,
        baseline_health_score=baseline_health_score,
        current_health_score=current_health_score,
        market_exposure_fraction=market_exposure_fraction,
        liquidity_robustness_score=liquidity_robustness_score,
        execution_robustness_score=execution_robustness_score,
        walk_forward_start=walk_forward_start,
        walk_forward_end=walk_forward_end,
        walk_forward_train_span_days=walk_forward_train_span_days,
        walk_forward_test_span_days=walk_forward_test_span_days,
    )
    return EvidenceBundle(
        hypothesis=hypothesis,
        evidence=evidence,
        in_sample_references=tuple(
            sorted(_observation_reference(o) for o in in_sample_observations)
        ),
        out_of_sample_references=tuple(
            sorted(_observation_reference(o) for o in out_of_sample_observations)
        ),
    )

"""Deterministic bias detection (`docs/69` §8, ADR-0053) -- seven named
bias types, each a real, disclosed check: five are direct readings of
the caller's own attestation flags on `ValidationEvidenceInput` (this
module has no way to independently observe whether e.g. a delisted
instrument was excluded from a caller's own historical universe --
fabricating such a check would be dishonest, mirrors `facts.py`'s own
"caller-supplied, never fetched" precedent for evidence this platform
does not itself persist); the remaining two (Data Leakage, Multiple
Testing) are structurally/statistically derivable and computed for
real. `bonferroni_adjusted_confidence_level` is reused directly from
`research.validation` -- already generic over `(base, trial_count)`,
never `TradeResult`-coupled.
"""

from dataclasses import dataclass
from decimal import Decimal

from aurum_core.research.validation import (
    bonferroni_adjusted_confidence_level as _bonferroni_adjusted_confidence_level,
)
from aurum_core.research.validation_science.facts import ValidationEvidenceInput

KNOWN_BIAS_TYPES: frozenset[str] = frozenset(
    {
        "look_ahead_bias",
        "survivorship_bias",
        "selection_bias",
        "data_leakage",
        "multiple_testing",
        "optimisation_bias",
        "publication_bias",
    }
)
"""The instruction's own seven named bias types."""

_BASE_SIGNIFICANCE_LEVEL = Decimal("0.95")
_MULTIPLE_TESTING_TRIAL_THRESHOLD = 5
"""Below this many trials, multiplicity correction has negligible
effect and is not itself treated as evidence of bias (a single trial,
or a small handful, is not "trying many strategies until one works")."""


@dataclass(frozen=True, slots=True, kw_only=True)
class BiasFinding:
    bias_type: str
    detected: bool
    value: Decimal | None
    narrative: str


def detect_look_ahead_bias(evidence: ValidationEvidenceInput) -> BiasFinding:
    detected = not evidence.look_ahead_safe
    return BiasFinding(
        bias_type="look_ahead_bias",
        detected=detected,
        value=None,
        narrative=(
            "caller attests the evidence used no information unavailable at "
            "decision time"
            if not detected
            else "caller attests look-ahead information was used"
        ),
    )


def detect_survivorship_bias(evidence: ValidationEvidenceInput) -> BiasFinding:
    detected = not evidence.survivorship_safe
    return BiasFinding(
        bias_type="survivorship_bias",
        detected=detected,
        value=None,
        narrative=(
            "caller attests the evidence universe was not survivorship-filtered"
            if not detected
            else "caller attests the evidence universe excludes delisted/failed instruments"
        ),
    )


def detect_selection_bias(evidence: ValidationEvidenceInput) -> BiasFinding:
    detected = not evidence.selection_safe
    return BiasFinding(
        bias_type="selection_bias",
        detected=detected,
        value=None,
        narrative=(
            "caller attests the evidence sample was not cherry-picked"
            if not detected
            else "caller attests the evidence sample was selectively chosen"
        ),
    )


def detect_data_leakage(evidence: ValidationEvidenceInput) -> BiasFinding:
    """Structural: leakage is impossible when `walk_forward_start`/
    `walk_forward_end` are both supplied (`WalkForwardWindow`'s own
    `test_start == train_end` invariant makes train/test overlap
    unrepresentable, `research.walkforward`'s own module docstring),
    combined with the caller's own `look_ahead_safe` attestation --
    real evidence, not a name-only echo of `detect_look_ahead_bias`."""
    has_walk_forward_structure = (
        evidence.walk_forward_start is not None
        and evidence.walk_forward_end is not None
    )
    detected = not evidence.look_ahead_safe or not has_walk_forward_structure
    if not detected:
        narrative = (
            "walk-forward window structure and look-ahead attestation both "
            "rule out leakage"
        )
    elif not has_walk_forward_structure:
        narrative = "no walk-forward window structure supplied to rule out leakage"
    else:
        narrative = "caller attests look-ahead information was used"
    return BiasFinding(
        bias_type="data_leakage", detected=detected, value=None, narrative=narrative
    )


def detect_multiple_testing(evidence: ValidationEvidenceInput) -> BiasFinding:
    """Real, closed-form: the Bonferroni-adjusted confidence level for
    `evidence.trial_count`, reused directly from `research.validation
    .bonferroni_adjusted_confidence_level`. `detected` when
    `trial_count` exceeds `_MULTIPLE_TESTING_TRIAL_THRESHOLD`."""
    adjusted_confidence_level = _bonferroni_adjusted_confidence_level(
        base=_BASE_SIGNIFICANCE_LEVEL, trial_count=evidence.trial_count
    )
    detected = evidence.trial_count > _MULTIPLE_TESTING_TRIAL_THRESHOLD
    return BiasFinding(
        bias_type="multiple_testing",
        detected=detected,
        value=adjusted_confidence_level,
        narrative=(
            f"{evidence.trial_count} trial(s), Bonferroni-adjusted confidence "
            f"level {adjusted_confidence_level}"
        ),
    )


def detect_optimisation_bias(evidence: ValidationEvidenceInput) -> BiasFinding:
    detected = not evidence.optimisation_safe
    return BiasFinding(
        bias_type="optimisation_bias",
        detected=detected,
        value=None,
        narrative=(
            "caller attests parameters were not fit to the same sample used "
            "for evaluation"
            if not detected
            else "caller attests in-sample optimisation informed the evaluated parameters"
        ),
    )


def detect_publication_bias(evidence: ValidationEvidenceInput) -> BiasFinding:
    detected = not evidence.publication_safe
    return BiasFinding(
        bias_type="publication_bias",
        detected=detected,
        value=None,
        narrative=(
            "caller attests this study was not selectively surfaced only "
            "because it succeeded"
            if not detected
            else "caller attests selective reporting may be present"
        ),
    )


def detect_all_biases(evidence: ValidationEvidenceInput) -> tuple[BiasFinding, ...]:
    """`docs/69` §8. Always all seven named bias findings, regardless of
    outcome."""
    return (
        detect_look_ahead_bias(evidence),
        detect_survivorship_bias(evidence),
        detect_selection_bias(evidence),
        detect_data_leakage(evidence),
        detect_multiple_testing(evidence),
        detect_optimisation_bias(evidence),
        detect_publication_bias(evidence),
    )

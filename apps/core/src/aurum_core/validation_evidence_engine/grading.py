"""Deterministic, closed-form evidence grading (`docs/47` §7, VG
register) -- the one real logic this module owns itself. No machine
learning, no AI, no randomness. `composite` is the **minimum**, not the
average, of the three input scores -- a single weak dimension cannot be
masked by two strong ones (ADR-0031 Decision).
"""

from dataclasses import dataclass
from decimal import Decimal

from aurum_core.validation_evidence_engine.lifecycle import EvidenceGrade


@dataclass(frozen=True, slots=True, kw_only=True)
class GradingThresholds:
    """`docs/47` §7 VG register -- disclosed, reasoned, unvalidated
    research-default round numbers, the same disclosure class
    `research_scheduler`'s PS-xx/`relationship_discovery`'s RD-xx/
    `hypothesis_engine`'s HP-xx already use for their own thresholds."""

    grade_a_min_score: Decimal = Decimal("0.9")
    """VG-01."""
    grade_a_min_sample_size: int = 200
    """VG-02."""
    grade_b_min_score: Decimal = Decimal("0.75")
    """VG-03."""
    grade_b_min_sample_size: int = 100
    """VG-04."""
    grade_c_min_score: Decimal = Decimal("0.6")
    """VG-05."""
    grade_c_min_sample_size: int = 50
    """VG-06."""
    grade_d_min_score: Decimal = Decimal("0.4")
    """VG-07."""
    grade_d_min_sample_size: int = 30
    """VG-08."""

    def __post_init__(self) -> None:
        scores = (
            self.grade_a_min_score,
            self.grade_b_min_score,
            self.grade_c_min_score,
            self.grade_d_min_score,
        )
        for score in scores:
            if not (Decimal("0") <= score <= Decimal("1")):
                raise ValueError(f"grade thresholds must be within [0, 1], got {score}")
        if not (
            self.grade_a_min_score
            >= self.grade_b_min_score
            >= self.grade_c_min_score
            >= self.grade_d_min_score
        ):
            raise ValueError(
                "grade score thresholds must be monotonically non-increasing "
                "from A to D"
            )
        sample_sizes = (
            self.grade_a_min_sample_size,
            self.grade_b_min_sample_size,
            self.grade_c_min_sample_size,
            self.grade_d_min_sample_size,
        )
        for sample_size in sample_sizes:
            if sample_size < 0:
                raise ValueError(
                    f"grade sample-size thresholds must be >= 0, got {sample_size}"
                )
        if not (
            self.grade_a_min_sample_size
            >= self.grade_b_min_sample_size
            >= self.grade_c_min_sample_size
            >= self.grade_d_min_sample_size
        ):
            raise ValueError(
                "grade sample-size thresholds must be monotonically "
                "non-increasing from A to D"
            )


_DEFAULT_THRESHOLDS = GradingThresholds()


def compute_evidence_grade(
    *,
    statistical_score: Decimal,
    robustness_score: Decimal,
    confidence_score: Decimal,
    sample_size: int,
    thresholds: GradingThresholds = _DEFAULT_THRESHOLDS,
) -> EvidenceGrade:
    """`docs/47` §7. `composite` is the weakest of the three input
    scores, never their average."""
    composite = min(statistical_score, robustness_score, confidence_score)
    if (
        composite >= thresholds.grade_a_min_score
        and sample_size >= thresholds.grade_a_min_sample_size
    ):
        return "grade_a"
    if (
        composite >= thresholds.grade_b_min_score
        and sample_size >= thresholds.grade_b_min_sample_size
    ):
        return "grade_b"
    if (
        composite >= thresholds.grade_c_min_score
        and sample_size >= thresholds.grade_c_min_sample_size
    ):
        return "grade_c"
    if (
        composite >= thresholds.grade_d_min_score
        and sample_size >= thresholds.grade_d_min_sample_size
    ):
        return "grade_d"
    return "rejected"

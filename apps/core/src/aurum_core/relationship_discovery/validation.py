"""Deterministic, relationship-type-agnostic statistical validation
gate (`docs/45` §5.4, RD register). No machine learning, no AI, no
randomness. Disclosed, reasoned, unvalidated research-default
thresholds -- plain dataclass fields, not routed through
`aurum_core.registry` (same precedent `research_scheduler.priorities`
already set for its own PS-xx register, ADR-0029 Decision).
"""

from dataclasses import dataclass
from decimal import Decimal


@dataclass(frozen=True, slots=True, kw_only=True)
class ValidationParameters:
    min_sample_size: int = 30
    """RD-01."""
    min_strength_threshold: Decimal = Decimal("0.6")
    """RD-02."""

    def __post_init__(self) -> None:
        if self.min_sample_size < 1:
            raise ValueError(
                f"min_sample_size must be >= 1, got {self.min_sample_size}"
            )
        if not (Decimal("0") <= self.min_strength_threshold <= Decimal("1")):
            raise ValueError(
                "min_strength_threshold must be within [0, 1], got "
                f"{self.min_strength_threshold}"
            )


@dataclass(frozen=True, slots=True, kw_only=True)
class ValidationResult:
    passed: bool
    reasons: tuple[str, ...]


_DEFAULT_PARAMS = ValidationParameters()


def validate_relationship_candidate(
    *,
    metric_value: Decimal,
    sample_size: int,
    params: ValidationParameters = _DEFAULT_PARAMS,
) -> ValidationResult:
    """`docs/45` §5.4. The caller is responsible for supplying
    `metric_value` already on a comparable, bounded scale -- this gate
    is deliberately identical for every `RelationshipType` (ADR-0029
    Decision)."""
    reasons: list[str] = []
    if sample_size < params.min_sample_size:
        reasons.append(
            f"sample_size {sample_size} below minimum {params.min_sample_size}"
        )
    if abs(metric_value) < params.min_strength_threshold:
        reasons.append(
            f"|metric_value| {abs(metric_value)} below minimum strength "
            f"threshold {params.min_strength_threshold}"
        )
    return ValidationResult(passed=not reasons, reasons=tuple(reasons))

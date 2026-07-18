"""Pure input-domain range guards (`docs/50` §5), not statistical
models -- these validate that a caller-supplied score is within its
declared domain, never compute or judge one. `discover_relationship`/
`weaken_relationship`/`decay_relationship` intentionally contain no
threshold-comparison logic of their own (ADR-0034 Context/Consequences
item 3) -- that decision belongs to a future statistical layer.
"""

from decimal import Decimal


def validate_confidence_score(confidence_score: Decimal) -> None:
    if not (Decimal("0") <= confidence_score <= Decimal("1")):
        raise ValueError(
            f"confidence_score must be within [0, 1], got {confidence_score}"
        )


def validate_stability_score(stability_score: Decimal) -> None:
    if not (Decimal("0") <= stability_score <= Decimal("1")):
        raise ValueError(
            f"stability_score must be within [0, 1], got {stability_score}"
        )


def validate_half_life(half_life: Decimal) -> None:
    if half_life <= Decimal("0"):
        raise ValueError(f"half_life must be strictly positive, got {half_life}")

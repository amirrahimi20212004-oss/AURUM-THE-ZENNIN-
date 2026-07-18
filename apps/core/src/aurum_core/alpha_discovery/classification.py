"""Pure input-domain range guard (`docs/53` §5, ADR-0037) -- not a
statistical model. `validate_confidence` validates that a caller-
supplied score is within its declared domain, never computes or judges
one. Shared by `AlphaCandidate.confidence_score` and
`AlphaAssessment.confidence`.
"""

from decimal import Decimal


def validate_confidence(confidence: Decimal) -> None:
    if not (Decimal("0") <= confidence <= Decimal("1")):
        raise ValueError(f"confidence must be within [0, 1], got {confidence}")

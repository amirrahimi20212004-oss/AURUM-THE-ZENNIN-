"""Classification vocabulary (`docs/49` §3.2, ADR-0033). No AI, no
machine learning -- a human or a future rules-based process assigns
`observation_type`/`confidence_score` explicitly; this module never
infers either itself.
"""

from decimal import Decimal

KNOWN_BEHAVIOURAL_CATEGORIES: frozenset[str] = frozenset(
    {
        "herd_behaviour",
        "panic_selling",
        "panic_buying",
        "momentum_chasing",
        "mean_reversion_behaviour",
        "disposition_effect",
        "anchoring",
        "overreaction",
        "underreaction",
        "loss_aversion",
        "fear",
        "greed",
    }
)
"""Documented reference set only -- `observation_type` is a plain `str`
field, never validated against this set, so that "future categories
without modification" (the instruction's own requirement) is literally
true: adding a new category requires no code change at all."""


def validate_confidence_score(confidence_score: Decimal) -> None:
    if not (Decimal("0") <= confidence_score <= Decimal("1")):
        raise ValueError(
            f"confidence_score must be within [0, 1], got {confidence_score}"
        )

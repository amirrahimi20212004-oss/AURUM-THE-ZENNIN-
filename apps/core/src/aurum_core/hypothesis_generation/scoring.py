"""Transparent evidence scoring (`docs/74` §8, ADR-0058).

**This module knows nothing about hypotheses.** It provides the scoring
primitive -- a named, weighted, individually-explained component and the
reduction over a set of them -- and `ranking.py` applies it to
hypotheses. Keeping it separate is deliberate: Research Prioritisation
over anomalies, features or research plans is a foreseeable future
capability of this package, and every one of those needs exactly this
"score, but say what fed it" shape. A version of this logic embedded in
hypothesis ranking would have to be copied to reach them.

The rule the milestone imposes -- "every score must be explainable" --
is enforced structurally rather than by convention: a `ScoreComponent`
cannot be constructed without an `explanation`, and `ScoreBreakdown`
retains every component, so a total can always be decomposed back into
the evidence that produced it.

Weights are explicit and sum-normalised, never learned. `Decimal`
throughout, never `float` (docs/02 P-03).
"""

from dataclasses import dataclass
from decimal import Decimal

_ZERO = Decimal("0")
_ONE = Decimal("1")


class InvalidScoreComponentError(ValueError):
    """Raised when a component's value falls outside `[0, 1]`, or its
    weight is negative -- either would make the normalised total
    meaningless while still producing a number, which is worse than
    failing."""


@dataclass(frozen=True, slots=True, kw_only=True, order=True)
class ScoreComponent:
    """One named contribution to a score.

    `order=True` sorts by `name`, so a breakdown always renders its
    components in the same order regardless of construction order.
    """

    name: str
    value: Decimal
    weight: Decimal
    explanation: str


@dataclass(frozen=True, slots=True, kw_only=True)
class ScoreBreakdown:
    """A total plus every component that produced it. The total alone is
    never reported anywhere in this package without the breakdown."""

    total: Decimal
    components: tuple[ScoreComponent, ...]

    def component(self, name: str) -> ScoreComponent:
        """Raises `KeyError` for an unknown component -- a caller asking
        for a component that does not exist has a bug worth surfacing."""
        for candidate in self.components:
            if candidate.name == name:
                return candidate
        raise KeyError(name)


def make_component(
    *, name: str, value: Decimal, weight: Decimal, explanation: str
) -> ScoreComponent:
    """`docs/74` §8. Validates loudly; `explanation` is required."""
    if not (_ZERO <= value <= _ONE):
        raise InvalidScoreComponentError(
            f"component {name!r} value {value} is outside [0, 1]"
        )
    if weight < _ZERO:
        raise InvalidScoreComponentError(
            f"component {name!r} weight {weight} is negative"
        )
    if not explanation:
        raise InvalidScoreComponentError(
            f"component {name!r} must carry an explanation"
        )
    return ScoreComponent(
        name=name, value=value, weight=weight, explanation=explanation
    )


def combine(components: tuple[ScoreComponent, ...]) -> ScoreBreakdown:
    """`docs/74` §8. The weighted mean, normalised by total weight, with
    every component retained.

    Returns a zero total for an empty component set or zero total weight
    rather than raising: "no evidence" is a legitimate scoring outcome
    and should rank last, not abort the run. Components are sorted so
    the breakdown is order-independent.
    """
    ordered = tuple(sorted(components))
    total_weight = sum((c.weight for c in ordered), _ZERO)
    if not ordered or total_weight == _ZERO:
        return ScoreBreakdown(total=_ZERO, components=ordered)
    weighted = sum((c.value * c.weight for c in ordered), _ZERO)
    return ScoreBreakdown(total=weighted / total_weight, components=ordered)


def explain_breakdown(breakdown: ScoreBreakdown) -> tuple[str, ...]:
    """`docs/74` §8. One line per component, then the total -- the
    rendering-neutral form every explanation in this package uses."""
    lines = tuple(
        f"{c.name}: value {c.value}, weight {c.weight} -- {c.explanation}"
        for c in breakdown.components
    )
    return (
        *lines,
        f"total: {breakdown.total} (weighted mean of {len(lines)} component(s))",
    )


def ratio(numerator: int, denominator: int) -> Decimal:
    """A bounded `[0, 1]` ratio, used by callers building components.

    Returns zero for a non-positive denominator rather than raising --
    the same "absent evidence scores zero" stance `combine` takes.
    """
    if denominator <= 0:
        return _ZERO
    value = Decimal(numerator) / Decimal(denominator)
    return min(value, _ONE)

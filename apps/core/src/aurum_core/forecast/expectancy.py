"""Expected value over a forecast's scenario distribution.

**The gap this fills.** `edge.metrics.compute_expectancy` computes
expectancy over *realised* `EdgeObservation`s — trades that already
happened. Nothing in the platform converts a *forward* scenario
distribution into the expected value of taking an action, which is the
step between "here is a distribution" and "therefore do this". That step
is what this module is.

**The rule it enforces.** No action is returned unless its expected value
is positive. `FLAT` is always available and always costs nothing, so an
opportunity set with no positive-EV action resolves to doing nothing —
which is the correct answer far more often than a trading system's
architecture usually admits.

**Costs are required, not defaulted.** A cost argument that defaults to
zero is precisely how "even perfect prediction loses money" goes
unnoticed: M93-Zero measured perfect foresight at 0.9% to 73% of a
round trip across three instruments and eight horizons. A caller that
cannot state its costs cannot compute an expected value, and this module
refuses rather than assuming they are small.

**Payoffs are the caller's, probabilities are the forecast's.** This
module never invents a payoff. The forecast says how likely each outcome
is; the caller says what each outcome pays under each action, because
that depends on stop placement, target, and sizing that a leaf module
cannot know.
"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from typing import Literal

from aurum_core.forecast.models import Forecast, ForecastInvariantError

Action = Literal["long", "short", "flat"]
"""The three actions evaluated. `flat` is not a fallback, it is a
candidate: doing nothing has an expected value of zero, and any action
that cannot beat zero after costs loses to it."""


class ExpectancyError(ValueError):
    """An expected value was requested that cannot be honestly computed."""


@dataclass(frozen=True, slots=True)
class ActionPayoffs:
    """What each forecast outcome pays, under one action, before costs.

    Expressed in whatever unit the caller uses consistently — R multiples,
    basis points, currency. This module does not care which, and does not
    convert between them, so a caller mixing units will get a wrong answer
    that no type can catch. State the unit in `unit` and keep it constant.
    """

    action: Action
    payoff_by_outcome: dict[str, Decimal]
    unit: str

    def __post_init__(self) -> None:
        if not self.payoff_by_outcome:
            raise ExpectancyError(f"{self.action} has no payoffs")
        if not self.unit.strip():
            raise ExpectancyError(
                "unit must be stated; an unlabelled payoff is unusable"
            )


@dataclass(frozen=True, slots=True)
class ActionEV:
    """One action's expected value, with the cost that was charged to it."""

    action: Action
    gross_ev: Decimal
    cost: Decimal
    net_ev: Decimal
    unit: str

    @property
    def is_viable(self) -> bool:
        """Strictly positive. Zero is not viable — it ties with doing nothing
        while carrying execution risk that the arithmetic does not model."""
        return self.net_ev > 0


@dataclass(frozen=True, slots=True)
class OpportunityVerdict:
    """The chosen action and the full comparison that produced it."""

    forecast_id: str
    chosen: Action
    evs: tuple[ActionEV, ...]
    unit: str

    @property
    def chosen_ev(self) -> Decimal:
        for ev in self.evs:
            if ev.action == self.chosen:
                return ev.net_ev
        raise ExpectancyError("chosen action is not in the comparison")  # unreachable


def compute_action_ev(
    forecast: Forecast,
    payoffs: ActionPayoffs,
    *,
    cost: Decimal,
) -> ActionEV:
    """Expected value of one action under the forecast's distribution.

    `payoffs` must name every outcome the forecast does. A missing outcome
    is refused rather than treated as a zero payoff: silently scoring an
    unnamed outcome at zero turns an incomplete payoff table into a
    favourable-looking expected value.
    """
    if cost < 0:
        raise ExpectancyError(
            f"cost is {cost}; a negative cost is a rebate and must be stated as one"
        )
    missing = set(forecast.probabilities) - set(payoffs.payoff_by_outcome)
    if missing:
        raise ExpectancyError(
            f"{payoffs.action} payoffs do not cover {sorted(missing)}; an outcome with no "
            "stated payoff would be silently scored at zero"
        )
    gross = Decimal(0)
    for outcome, probability in forecast.probabilities.items():
        gross += probability * payoffs.payoff_by_outcome[outcome]
    return ActionEV(
        action=payoffs.action,
        gross_ev=gross,
        cost=cost,
        net_ev=gross - cost,
        unit=payoffs.unit,
    )


def choose_action(
    forecast: Forecast,
    *,
    long_payoffs: ActionPayoffs,
    short_payoffs: ActionPayoffs,
    round_trip_cost: Decimal,
) -> OpportunityVerdict:
    """Evaluate LONG, SHORT and FLAT; return the highest-EV action.

    `flat` is evaluated at exactly zero — no payoff table, no cost. It wins
    whenever neither direction clears its costs, which is the whole point:
    **the brief's "no trade recommendation without positive expected value,
    no exceptions" is implemented here as `flat` being unbeatable by a
    negative number**, not as a separate guard that a caller could skip.
    """
    if long_payoffs.action != "long" or short_payoffs.action != "short":
        raise ExpectancyError(
            "long_payoffs must be the long action and short_payoffs the short"
        )
    if long_payoffs.unit != short_payoffs.unit:
        raise ExpectancyError(
            f"payoff units differ ({long_payoffs.unit!r} vs {short_payoffs.unit!r}); "
            "comparing expected values across units is meaningless"
        )
    unit = long_payoffs.unit
    evs = (
        compute_action_ev(forecast, long_payoffs, cost=round_trip_cost),
        compute_action_ev(forecast, short_payoffs, cost=round_trip_cost),
        ActionEV(
            action="flat",
            gross_ev=Decimal(0),
            cost=Decimal(0),
            net_ev=Decimal(0),
            unit=unit,
        ),
    )
    best = max(evs, key=lambda e: e.net_ev)
    chosen: Action = best.action if best.is_viable else "flat"
    return OpportunityVerdict(
        forecast_id=forecast.forecast_id, chosen=chosen, evs=evs, unit=unit
    )


def required_edge(*, round_trip_cost: Decimal, expected_move: Decimal) -> Decimal:
    """The probability edge a directional forecast needs to clear its costs.

    For a two-outcome forecast at probability `0.5 + d` on an expected move
    `M`, paying `C` round trip, expected value is `2*d*M - C`, so breakeven
    is `d* = C / (2M)`. Returned as a probability, so `0.031` means "three
    and a bit percentage points above a coin flip".

    Stated as a function rather than left in a document because it is the
    number that decides whether a forecast is worth producing at all, and
    it should be computable at the point of deciding.
    """
    if expected_move <= 0:
        raise ExpectancyError("expected_move must be positive")
    if round_trip_cost < 0:
        raise ExpectancyError("round_trip_cost must not be negative")
    return round_trip_cost / (Decimal(2) * expected_move)


def scenario_distribution(probabilities: dict[str, Decimal]) -> dict[str, Decimal]:
    """Validate a scenario distribution without constructing a `Forecast`.

    Useful to a producer assembling a distribution before it knows its
    `resolves_at` — but note that a distribution which never becomes a
    `Forecast` never enters the registry and is therefore never scored.
    **This function exists to validate, not to provide a way around the
    registry.**
    """
    if not probabilities:
        raise ForecastInvariantError("probabilities must not be empty")
    total = sum(probabilities.values(), Decimal(0))
    if abs(total - Decimal(1)) > Decimal("0.000001"):
        raise ForecastInvariantError(f"probabilities sum to {total}, not 1")
    for outcome, p in probabilities.items():
        if p < 0 or p > 1:
            raise ForecastInvariantError(
                f"probability for {outcome!r} is {p}, outside [0, 1]"
            )
    return dict(probabilities)

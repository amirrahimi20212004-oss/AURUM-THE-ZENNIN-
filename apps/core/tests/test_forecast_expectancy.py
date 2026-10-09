"""`forecast.expectancy` tests — the step between a distribution and an action.

The decisive test in this file is the last one: a forecast with a real
directional edge that still loses to doing nothing once costs are charged.
That is the M93-Zero result expressed as a unit test, and it is the reason
`flat` is a candidate action rather than a fallback.
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest

from aurum_core.forecast import (
    ActionPayoffs,
    ExpectancyError,
    Forecast,
    choose_action,
    compute_action_ev,
    compute_forecast_id,
    required_edge,
    scenario_distribution,
)

T0 = datetime(2026, 9, 14, 12, 0, tzinfo=UTC)
T1 = T0 + timedelta(days=5)


def _forecast(probabilities: dict[str, Decimal]) -> Forecast:
    fields: dict[str, object] = {
        "created_at": T0,
        "producer": "conditional/1.0",
        "instrument": "XAU/USD",
        "forecast_type": "direction",
        "horizon": "5d",
        "probabilities": probabilities,
        "resolves_at": T1,
        "resolution_key": "XAU/USD:close:2026-09-19",
        "baseline_id": "unconditional/1.0",
        "decision_relevance": "whether to take directional exposure",
    }
    return Forecast(forecast_id=compute_forecast_id(**fields), **fields)  # type: ignore[arg-type]


BPS = "bps"
LONG = ActionPayoffs(
    action="long",
    unit=BPS,
    payoff_by_outcome={"up": Decimal(100), "down": Decimal(-100)},
)
SHORT = ActionPayoffs(
    action="short",
    unit=BPS,
    payoff_by_outcome={"up": Decimal(-100), "down": Decimal(100)},
)


def test_costs_cannot_be_omitted() -> None:
    """There is no default cost. A caller must state one."""
    with pytest.raises(TypeError):
        choose_action(
            _forecast({"up": Decimal("0.6"), "down": Decimal("0.4")}),  # type: ignore[call-arg]
            long_payoffs=LONG,
            short_payoffs=SHORT,
        )


def test_payoffs_must_cover_every_outcome() -> None:
    f = _forecast(
        {"up": Decimal("0.5"), "flat": Decimal("0.2"), "down": Decimal("0.3")}
    )
    with pytest.raises(ExpectancyError, match="silently scored at zero"):
        compute_action_ev(f, LONG, cost=Decimal(10))


def test_units_must_match_across_actions() -> None:
    other = ActionPayoffs(
        action="short",
        unit="R",
        payoff_by_outcome={"up": Decimal(-1), "down": Decimal(1)},
    )
    with pytest.raises(ExpectancyError, match="units differ"):
        choose_action(
            _forecast({"up": Decimal("0.6"), "down": Decimal("0.4")}),
            long_payoffs=LONG,
            short_payoffs=other,
            round_trip_cost=Decimal(10),
        )


def test_a_real_edge_chooses_the_right_direction() -> None:
    v = choose_action(
        _forecast({"up": Decimal("0.6"), "down": Decimal("0.4")}),
        long_payoffs=LONG,
        short_payoffs=SHORT,
        round_trip_cost=Decimal(10),
    )
    assert v.chosen == "long"
    assert v.chosen_ev == Decimal(10)  # 0.6*100 - 0.4*100 - 10


def test_the_mirror_edge_chooses_short() -> None:
    v = choose_action(
        _forecast({"up": Decimal("0.4"), "down": Decimal("0.6")}),
        long_payoffs=LONG,
        short_payoffs=SHORT,
        round_trip_cost=Decimal(10),
    )
    assert v.chosen == "short"


def test_a_coin_flip_does_nothing() -> None:
    v = choose_action(
        _forecast({"up": Decimal("0.5"), "down": Decimal("0.5")}),
        long_payoffs=LONG,
        short_payoffs=SHORT,
        round_trip_cost=Decimal(10),
    )
    assert v.chosen == "flat"
    assert v.chosen_ev == 0


def test_zero_ev_loses_to_doing_nothing() -> None:
    """Exactly breakeven is not viable — it ties with flat while carrying
    execution risk the arithmetic does not model."""
    v = choose_action(
        _forecast({"up": Decimal("0.55"), "down": Decimal("0.45")}),
        long_payoffs=LONG,
        short_payoffs=SHORT,
        round_trip_cost=Decimal(10),
    )
    assert v.chosen == "flat"


def test_required_edge_matches_the_closed_form() -> None:
    # 10 bps round trip on a 161 bps expected move -> 3.1 percentage points
    d = required_edge(round_trip_cost=Decimal(10), expected_move=Decimal(161))
    assert Decimal("0.031") < d < Decimal("0.032")


def test_required_edge_refuses_a_zero_move() -> None:
    with pytest.raises(ExpectancyError, match="expected_move"):
        required_edge(round_trip_cost=Decimal(10), expected_move=Decimal(0))


def test_scenario_distribution_rejects_an_unnormalised_input() -> None:
    with pytest.raises(Exception, match="sum to"):
        scenario_distribution({"up": Decimal("0.6"), "down": Decimal("0.6")})


def test_a_genuine_edge_can_still_lose_to_costs() -> None:
    """M93-Zero as a unit test.

    A five-point directional edge is real, statistically detectable given
    enough forecasts, and worth nothing here: on a 100 bps move it grosses
    10 bps and the round trip charges 10. The system must answer `flat`,
    and it must do so without a special guard — `flat` simply wins.
    """
    f = _forecast({"up": Decimal("0.55"), "down": Decimal("0.45")})
    v = choose_action(
        f, long_payoffs=LONG, short_payoffs=SHORT, round_trip_cost=Decimal(10)
    )
    long_ev = next(e for e in v.evs if e.action == "long")
    assert long_ev.gross_ev == Decimal(10)
    assert long_ev.net_ev == Decimal(0)
    assert not long_ev.is_viable
    assert v.chosen == "flat"

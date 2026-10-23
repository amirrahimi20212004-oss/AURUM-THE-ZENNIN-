"""Early research-feasibility screen: every class and its guarantees."""

from __future__ import annotations

import dataclasses
import sys
from pathlib import Path

sys.path.insert(
    0, str(Path(__file__).resolve().parents[1] / "scripts" / "research" / "aree")
)

import feasibility as fz  # type: ignore[import-not-found]

BASE = fz.Candidate(
    name="t",
    instrument="ES.F",
    intraday_executable=True,
    aurum_market=True,
    events_per_year=250.0,
    frequency_source="structural estimate",
    historical_years=7.0,
    cluster_m_star=1.0,
    icc=0.0,
    event_sd=1.0,
    plausible_effect=0.15,
    prior_sd=0.10,
    cost_low=0.02,
    cost_high=0.04,
    cost_status="MEASURED",
    data_available=True,
    guard_ceiling="EXPLORATORY",
    unread_period_available=False,
    effort_days=5.0,
    value_if_fails="mechanism bound",
)


def k(**kw: object) -> str:
    return str(fz.screen(dataclasses.replace(BASE, **kw)).klass)


def test_every_class_is_reachable_in_rule_order() -> None:
    assert k() == "RESEARCHABLE_NOW"
    assert k(intraday_executable=False) == "NOT_WORTH_FURTHER_WORK"
    assert k(data_available=False) == "REQUIRES_BETTER_DATA"
    assert k(guard_ceiling="DENIED") == "REQUIRES_BETTER_DATA"
    assert k(cost_low=0.2, cost_high=0.3) == "ECONOMICALLY_UNSUITABLE"
    assert (
        k(cost_status="ASSUMED", cost_low=0.02, cost_high=0.12)
        == "REQUIRES_COST_MEASUREMENTS"
    )
    assert k(historical_years=0.5) == "REQUIRES_FORWARD_EVIDENCE"
    assert k(events_per_year=12.0, historical_years=7.0) == "NOT_WORTH_FURTHER_WORK"


def test_unmeasured_costs_never_condemn_on_an_assumed_midpoint() -> None:
    """An effect inside an ASSUMED cost band needs measurement, not a verdict."""
    assert k(
        plausible_effect=0.05, cost_low=0.02, cost_high=0.12, cost_status="ASSUMED"
    ) == ("REQUIRES_COST_MEASUREMENTS")
    assert k(
        plausible_effect=0.05, cost_low=0.06, cost_high=0.12, cost_status="ASSUMED"
    ) == ("ECONOMICALLY_UNSUITABLE")


def test_no_outcome_input_exists() -> None:
    """Observed profitability can never advance a candidate."""
    banned = (
        "return",
        "pnl",
        "profit",
        "expectancy",
        "sharpe",
        "outcome",
        "result",
        "win",
    )
    for f in dataclasses.fields(fz.Candidate):
        assert not any(b in f.name.lower() for b in banned), f.name


def test_c3_as_known_before_its_outcomes_would_not_have_advanced() -> None:
    """Calibration on C3, using only pre-outcome facts (doc 18): 38/yr
    executable, 7 years, SD 1.25 R, costs 0.034-0.22 R unmeasured."""
    c3 = dataclasses.replace(
        BASE,
        events_per_year=38.0,
        cluster_m_star=1.27,
        icc=0.1,
        event_sd=1.25,
        plausible_effect=0.15,
        cost_low=0.034,
        cost_high=0.22,
        cost_status="ASSUMED",
    )
    assert fz.screen(c3).klass == "REQUIRES_COST_MEASUREMENTS"


def test_information_gain_is_monotone_in_sample_size() -> None:
    a = fz.screen(dataclasses.replace(BASE, historical_years=2.0)).numbers[
        "info_bits_hist"
    ]
    b = fz.screen(dataclasses.replace(BASE, historical_years=8.0)).numbers[
        "info_bits_hist"
    ]
    assert b > a > 0


def test_unmeasured_costs_block_economic_claims_not_mechanism_research() -> None:
    c = dataclasses.replace(BASE, cost_status="UNKNOWN", cost_low=0.02, cost_high=0.12)
    mech, econ, _ = fz.permissions(c)
    assert mech.granted and not econ.granted
    assert any("UNKNOWN" in r for r in econ.reasons)


def test_economic_needs_measured_costs_verified_fidelity_and_net_power() -> None:
    _, econ, _ = fz.permissions(BASE)
    assert not econ.granted  # fidelity NONE by default
    v = dataclasses.replace(BASE, implementation_fidelity="VERIFIED")
    assert fz.permissions(v)[1].granted
    thin = dataclasses.replace(v, cost_low=0.12, cost_high=0.14)  # net 0.02
    assert not fz.permissions(thin)[1].granted


def test_confirmation_routes() -> None:
    unread = dataclasses.replace(
        BASE, unread_period_available=True, guard_ceiling="CONFIRMATORY_ELIGIBLE"
    )
    assert fz.permissions(unread)[2].reasons == ("route: UNREAD_PERIOD",)
    seen_frequent = fz.permissions(BASE)[2]
    assert seen_frequent.granted and seen_frequent.reasons[0].startswith(
        "route: FORWARD"
    )
    rare = dataclasses.replace(BASE, events_per_year=12.0, historical_years=30.0)
    assert not fz.permissions(rare)[2].granted


def test_c3_pre_outcome_facts_grant_no_permission() -> None:
    c3 = dataclasses.replace(
        BASE,
        events_per_year=38.0,
        cluster_m_star=1.27,
        icc=0.1,
        event_sd=1.25,
        plausible_effect=0.15,
        cost_low=0.034,
        cost_high=0.22,
        cost_status="ASSUMED",
    )
    assert [p.granted for p in fz.permissions(c3)] == [False, False, False]

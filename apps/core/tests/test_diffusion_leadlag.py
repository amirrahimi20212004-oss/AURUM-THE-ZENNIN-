"""Tests for the cross-market lead/lag engine and its governance.

Lead/lag is the easiest relationship in finance to find by accident, so the
negative tests carry the weight here. Two independent *persistent* series
cross-correlate at non-zero lags by construction; a market that is simply
open longer than another looks like it leads it; and a seventeen-lag scan
finds something in noise. Each of those has a test that must come back
negative, and they matter more than the one test that finds a lead that is
really there.
"""

from __future__ import annotations

import random
from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest

from aurum_core.diffusion import (
    DIFFUSION_GATES,
    MIN_SHARED,
    STABILITY_MINIMUM,
    DiffusionError,
    classify,
    classify_source,
    measure_lead_lag,
    synchronise,
    verdict,
)

START = datetime(2024, 1, 1, tzinfo=UTC)
BARS = 5000
ROTATIONS = 50
SEED = 20260915


def _prices(
    returns: list[float], *, minutes: list[int] | None = None
) -> list[tuple[datetime, Decimal]]:
    """Cumulate returns into a price series on a one-minute grid."""
    grid = minutes if minutes is not None else list(range(len(returns)))
    price = Decimal(100)
    out: list[tuple[datetime, Decimal]] = []
    for offset, step in zip(grid, returns, strict=True):
        price += price * Decimal(str(round(step, 9)))
        out.append((START + timedelta(minutes=offset), price))
    return out


def _white(n: int, *, seed: int) -> list[float]:
    rng = random.Random(seed)
    return [rng.gauss(0, 0.0005) for _ in range(n)]


def _persistent(n: int, *, seed: int, phi: float = 0.9) -> list[float]:
    """An AR(1) return series. Persistent enough to cross-correlate with
    anything else persistent, which is the point."""
    rng = random.Random(seed)
    value = 0.0
    out: list[float] = []
    for _ in range(n):
        value = phi * value + rng.gauss(0, 0.0005)
        out.append(value)
    return out


def test_a_genuine_five_minute_lead_is_found() -> None:
    source = _white(BARS, seed=SEED)
    noise = _white(BARS, seed=SEED + 1)
    follower = [
        0.8 * source[i - 5] + 0.2 * noise[i] if i >= 5 else noise[i]
        for i in range(BARS)
    ]
    result = measure_lead_lag(
        _prices(source),
        _prices(follower),
        left="LEAD",
        right="FOLLOW",
        family_size=1,
        rotations=ROTATIONS,
    )
    assert result.leader == "LEAD"
    assert result.follower == "FOLLOW"
    assert result.best_lag_minutes == 5
    assert result.empirical_p == Decimal(1) / Decimal(ROTATIONS + 1)
    assert abs(result.correlation_at_best_lag) > abs(result.correlation_at_zero)
    assert result.stability == Decimal(1)
    assert result.lags_scanned == 17
    assert result.status == "UNDETERMINED"


def test_two_independent_persistent_series_do_not_lead_each_other() -> None:
    """The test the rotation null exists for.

    Both series are strongly autocorrelated and entirely unrelated. A
    parametric reading of their largest cross-correlation over seventeen
    lags would find something; the rotation null, which preserves each
    series' own persistence, does not.
    """
    result = measure_lead_lag(
        _prices(_persistent(BARS, seed=SEED)),
        _prices(_persistent(BARS, seed=SEED + 99)),
        left="A",
        right="B",
        family_size=1,
        rotations=ROTATIONS,
    )
    assert result.empirical_p > Decimal("0.05")
    assert (
        classify(result, family_alpha=Decimal("0.05"), tested_out_of_sample=True).status
        == "COINCIDENT"
    )


def test_a_market_that_is_merely_open_longer_does_not_lead() -> None:
    """The asynchronous-hours trap, reproduced.

    Both instruments respond to the same factor at the same minute. One
    trades continuously; the other only in the first twenty minutes of each
    hour, like a cash session inside a 24-hour market. There is no lead
    here, and a pairing built on array offsets rather than wall-clock time
    would report one.
    """
    common = _white(BARS, seed=SEED)
    open_minutes = [i for i in range(BARS) if (i % 60) < 20]
    session = _prices([common[i] for i in open_minutes], minutes=open_minutes)

    window = synchronise(_prices(common), session, left="ALLDAY", right="SESSION")
    assert window.shared_timestamps >= MIN_SHARED
    assert window.overlap_fraction == Decimal(1)

    result = measure_lead_lag(
        _prices(common),
        session,
        left="ALLDAY",
        right="SESSION",
        family_size=1,
        rotations=ROTATIONS,
    )
    assert result.best_lag_minutes == 0
    assert (
        classify(result, family_alpha=Decimal("0.05"), tested_out_of_sample=True).status
        == "COINCIDENT"
    )


def test_returns_spanning_a_session_gap_are_excluded() -> None:
    """A move across an overnight close is not a one-minute return."""
    open_minutes = [i for i in range(BARS) if (i % 60) < 20]
    series = _prices(_white(len(open_minutes), seed=SEED), minutes=open_minutes)
    window = synchronise(series, series[:], left="A", right="B")
    # Twenty bars an hour yield nineteen one-minute returns, not twenty.
    assert window.left_total == len(open_minutes) - (BARS // 60) - 1


def test_an_instrument_cannot_be_measured_against_itself() -> None:
    series = _prices(_white(BARS, seed=SEED))
    with pytest.raises(DiffusionError, match="against itself"):
        measure_lead_lag(series, series, left="X", right="X", family_size=1)


def test_mismatched_bar_grids_are_refused() -> None:
    minute_bars = _prices(_white(BARS, seed=SEED))
    hourly = [(START + timedelta(hours=i), Decimal(100 + i)) for i in range(200)]
    with pytest.raises(DiffusionError, match="means different things"):
        synchronise(minute_bars, hourly, left="M", right="H")


def test_markets_that_barely_overlap_are_refused() -> None:
    """Under half the smaller series shared is not a comparison."""
    common = _white(BARS, seed=SEED)
    sparse_minutes = [i for i in range(BARS) if (i % 10) < 3]
    dense_minutes = [i for i in range(BARS) if (i % 10) >= 2]
    left = _prices([common[i] for i in dense_minutes], minutes=dense_minutes)
    right = _prices([common[i] for i in sparse_minutes], minutes=sparse_minutes)
    with pytest.raises(DiffusionError, match=r"MIN_SHARED|MIN_OVERLAP_FRACTION"):
        measure_lead_lag(
            left,
            right,
            left="DENSE",
            right="SPARSE",
            family_size=1,
            rotations=ROTATIONS,
        )


def _leading_result() -> object:
    source = _white(BARS, seed=SEED)
    noise = _white(BARS, seed=SEED + 1)
    follower = [
        0.8 * source[i - 5] + 0.2 * noise[i] if i >= 5 else noise[i]
        for i in range(BARS)
    ]
    return measure_lead_lag(
        _prices(source),
        _prices(follower),
        left="LEAD",
        right="FOLLOW",
        family_size=20,
        rotations=ROTATIONS,
    )


def test_a_clean_lead_passes_every_gate() -> None:
    result = _leading_result()
    decided = verdict(
        result,  # type: ignore[arg-type]
        family_alpha=Decimal("0.05"),
        tested_out_of_sample=True,
    )
    assert decided.status == "LEADING"
    assert decided.failed == ()
    assert set(decided.passed) == set(DIFFUSION_GATES)


def test_the_rotation_count_bounds_what_a_scan_can_conclude() -> None:
    """The constraint that decides how large a scan may be.

    An empirical p cannot fall below `1 / (rotations + 1)`. With 50
    rotations the floor is 0.0196, so a twenty-pair scan — whose Bonferroni
    alpha is 0.0025 — cannot produce a `LEADING` verdict no matter how real
    the lead. This is not a defect to route around; it is the reason a scan
    must choose its rotation count from its family size before it runs.
    M104 shipped with eight rotations and a floor of 0.11, which made its
    placebo gate decorative.
    """
    result = _leading_result()
    assert result.empirical_p == Decimal(1) / Decimal(ROTATIONS + 1)
    decided = verdict(
        result,  # type: ignore[arg-type]
        family_alpha=Decimal("0.05") / Decimal(20),
        tested_out_of_sample=True,
    )
    assert decided.status == "COINCIDENT"
    assert decided.failed == ("survives_multiplicity",)
    # 400 rotations would be the minimum that makes this family reachable.
    assert Decimal(1) / Decimal(401) < Decimal("0.05") / Decimal(20)


def test_an_in_sample_measurement_is_never_leading() -> None:
    result = _leading_result()
    decided = verdict(
        result,  # type: ignore[arg-type]
        family_alpha=Decimal("0.05") / Decimal(20),
        tested_out_of_sample=False,
    )
    assert decided.status == "COINCIDENT"
    assert "out_of_sample" in decided.failed


def test_multiplicity_can_fail_where_permutation_passes() -> None:
    """A p of 1/51 clears 0.05 and not 0.05/20."""
    result = _leading_result()
    decided = verdict(
        result,  # type: ignore[arg-type]
        family_alpha=Decimal("0.0001"),
        tested_out_of_sample=True,
    )
    assert "survives_multiplicity" in decided.failed
    assert "survives_permutation" in decided.passed
    assert decided.status == "COINCIDENT"


def test_a_lead_weaker_than_the_contemporaneous_link_is_refused() -> None:
    """Nonsynchronous trading produces lagged correlation with no
    information flow, and the rotation null cannot remove it."""
    common = _white(BARS, seed=SEED)
    noise = _white(BARS, seed=SEED + 7)
    echo = [0.9 * common[i] + 0.1 * noise[i] for i in range(BARS)]
    result = measure_lead_lag(
        _prices(common),
        _prices(echo),
        left="A",
        right="B",
        family_size=1,
        rotations=ROTATIONS,
    )
    assert result.best_lag_minutes == 0
    decided = verdict(result, family_alpha=Decimal("0.05"), tested_out_of_sample=True)
    assert "has_lag" in decided.failed
    assert decided.status == "COINCIDENT"


def test_family_alpha_must_be_a_probability() -> None:
    result = _leading_result()
    with pytest.raises(DiffusionError, match="family_alpha"):
        classify(
            result,  # type: ignore[arg-type]
            family_alpha=Decimal(0),
            tested_out_of_sample=True,
        )


def _source(**overrides: object) -> object:
    kwargs: dict[str, object] = {
        "source": "economic_calendar",
        "events": 300,
        "reaction_p": Decimal("0.001"),
        "pre_event_p": Decimal("0.4"),
        "family_alpha": Decimal("0.01"),
        "peak_horizon_minutes": 60,
        "shortest_horizon_minutes": 1,
        "absorbed_instantly": False,
        "stability": Decimal("0.8"),
        "novelty": Decimal("0.3"),
        "cross_market_impact": 4,
        "predictive_value": Decimal("0.02"),
        "reaction_speed_minutes": Decimal(60),
    }
    kwargs.update(overrides)
    return classify_source(**kwargs)  # type: ignore[arg-type]


def test_a_source_the_market_front_ran_is_lagging_however_clean_its_reaction() -> None:
    """The most convincing artifact this package can produce.

    A heavily anticipated release shows a large, significant, stable
    reaction. It is still not informing the market, and the pre-event test
    is what says so.
    """
    reliability = _source(pre_event_p=Decimal("0.01"))
    assert reliability.status == "LAGGING"  # type: ignore[attr-defined]
    assert "before the release" in reliability.notes  # type: ignore[attr-defined]


def test_an_undetectable_source_is_undetermined_not_lagging() -> None:
    reliability = _source(reaction_p=Decimal("0.6"))
    assert reliability.status == "UNDETERMINED"  # type: ignore[attr-defined]


def test_a_source_absorbed_before_it_can_be_observed_is_coincident() -> None:
    reliability = _source(peak_horizon_minutes=1, absorbed_instantly=True)
    assert reliability.status == "COINCIDENT"  # type: ignore[attr-defined]


def test_a_source_that_leads_is_leading() -> None:
    assert _source().status == "LEADING"  # type: ignore[attr-defined]


def test_an_unstable_lead_is_coincident() -> None:
    reliability = _source(stability=STABILITY_MINIMUM - Decimal("0.01"))
    assert reliability.status == "COINCIDENT"  # type: ignore[attr-defined]
    assert "episode" in reliability.notes  # type: ignore[attr-defined]


def test_multiplicity_applies_to_sources_too() -> None:
    """A p of 0.02 clears 0.05 alone and not one of twenty tests."""
    assert (
        _source(reaction_p=Decimal("0.02"), family_alpha=Decimal("0.05")).status  # type: ignore[attr-defined]
        == "LEADING"
    )
    assert (
        _source(reaction_p=Decimal("0.02"), family_alpha=Decimal("0.0025")).status  # type: ignore[attr-defined]
        == "UNDETERMINED"
    )

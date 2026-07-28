"""Edge Measurement (`docs/73` §5, ADR-0057) -- the nine named
statistics, and the proof that seven of them are the shipped
`edge.metrics`/`edge.reports` computations rather than a second set of
formulas that could disagree."""

from decimal import Decimal

import pytest

from aurum_core.edge.metrics import (
    compute_expectancy,
    compute_max_drawdown,
    compute_profit_factor,
    compute_sharpe_ratio,
    compute_sortino_ratio,
    compute_win_rate,
    generate_edge_metrics,
)
from aurum_core.edge.reports import compute_edge_stability_score
from aurum_core.edge_intelligence.identifiers import derive_measurement_id
from aurum_core.edge_intelligence.measurement import (
    EdgeMeasurement,
    compute_volatility,
    measure_edge,
)
from support.edge_intelligence_fixtures import (
    WINDOW_END,
    WINDOW_START,
    D,
    make_series,
)

_ALTERNATING = ["2", "-1"] * 12
_NINE_STATISTICS = [
    "expectancy",
    "win_rate",
    "profit_factor",
    "sharpe_ratio",
    "sortino_ratio",
    "max_drawdown",
    "volatility",
    "stability",
    "confidence",
]


def _measure(values: list[str] | None = None, **kwargs: object) -> EdgeMeasurement:
    observations = make_series(values if values is not None else _ALTERNATING)
    return measure_edge(
        observations,
        edge_id=str(kwargs.get("edge_id", "edge-1")),
        window_start=str(kwargs.get("window_start", WINDOW_START)),
        window_end=str(kwargs.get("window_end", WINDOW_END)),
    )


# --- the nine statistics -----------------------------------------------------------


@pytest.mark.parametrize("statistic", _NINE_STATISTICS)
def test_measurement_carries_statistic(statistic: str) -> None:
    """The nine Milestone 55 names, all present."""
    assert hasattr(_measure(), statistic)


@pytest.mark.parametrize(
    ("statistic", "shipped"),
    [
        ("expectancy", compute_expectancy),
        ("win_rate", compute_win_rate),
        ("profit_factor", compute_profit_factor),
        ("sharpe_ratio", compute_sharpe_ratio),
        ("sortino_ratio", compute_sortino_ratio),
        ("max_drawdown", compute_max_drawdown),
    ],
)
def test_statistic_equals_the_shipped_computation(
    statistic: str, shipped: object
) -> None:
    """Reused, not reimplemented -- a second formula here could silently
    disagree with the one the rest of the platform uses."""
    observations = make_series(_ALTERNATING)
    measurement = measure_edge(
        observations, edge_id="e", window_start="a", window_end="b"
    )
    assert getattr(measurement, statistic) == shipped(list(observations))  # type: ignore[operator]


def test_stability_equals_the_shipped_computation() -> None:
    observations = make_series(_ALTERNATING)
    measurement = measure_edge(
        observations, edge_id="e", window_start="a", window_end="b"
    )
    assert measurement.stability == compute_edge_stability_score(list(observations))


def test_confidence_equals_the_shipped_confidence_score() -> None:
    observations = make_series(_ALTERNATING)
    measurement = measure_edge(
        observations, edge_id="e", window_start="a", window_end="b"
    )
    assert (
        measurement.confidence
        == generate_edge_metrics(list(observations)).confidence_score
    )


def test_source_metrics_is_the_whole_shipped_result() -> None:
    """Kept so every reported number traces to the shipped computation
    that produced it."""
    observations = make_series(_ALTERNATING)
    measurement = measure_edge(
        observations, edge_id="e", window_start="a", window_end="b"
    )
    assert measurement.source_metrics == generate_edge_metrics(list(observations))


# --- volatility, the one statistic this module adds --------------------------------


def test_volatility_of_a_constant_series_is_zero() -> None:
    assert compute_volatility(make_series(["1", "1", "1", "1"])) == D("0")


def test_volatility_of_a_symmetric_series() -> None:
    """Population standard deviation of [1, -1] is exactly 1."""
    assert compute_volatility(make_series(["1", "-1"])) == D("1")


@pytest.mark.parametrize(
    ("values", "expected"),
    [
        (["2", "-2"], D("2")),
        (["3", "-3"], D("3")),
        (["5", "5", "5"], D("0")),
        (["0", "0"], D("0")),
    ],
)
def test_volatility_values(values: list[str], expected: Decimal) -> None:
    assert compute_volatility(make_series(values)) == expected


def test_volatility_is_none_for_a_single_observation() -> None:
    """A standard deviation over one point is an artefact, not a
    dispersion measure."""
    assert compute_volatility(make_series(["1"])) is None


def test_volatility_is_none_for_an_empty_series() -> None:
    assert compute_volatility(()) is None


def test_volatility_ignores_unresolved_observations() -> None:
    """An unresolved observation has no realised R-multiple and must
    never be counted as a zero."""
    from support.edge_intelligence_fixtures import make_observation

    resolved = make_series(["1", "-1"])
    with_unresolved = (*resolved, make_observation(r_multiple=None, index=99))
    assert compute_volatility(with_unresolved) == compute_volatility(resolved)


def test_volatility_returns_decimal_not_float() -> None:
    """docs/02 P-03 -- never routed through binary floating point."""
    assert isinstance(compute_volatility(make_series(["1", "-1"])), Decimal)


def test_volatility_is_never_negative() -> None:
    value = compute_volatility(make_series(["5", "-3", "2", "-7"]))
    assert value is not None and value >= 0


# --- identity and window -----------------------------------------------------------


def test_measurement_id_is_derived_from_edge_and_window() -> None:
    measurement = _measure()
    assert measurement.measurement_id == derive_measurement_id(
        edge_id="edge-1", window_start=WINDOW_START, window_end=WINDOW_END
    )


def test_measurement_id_is_deterministic() -> None:
    assert _measure().measurement_id == _measure().measurement_id


@pytest.mark.parametrize("field", ["edge_id", "window_start", "window_end"])
def test_measurement_id_changes_with_identity_field(field: str) -> None:
    baseline = _measure().measurement_id
    changed = _measure(**{field: "different"}).measurement_id  # type: ignore[arg-type]
    assert changed != baseline


def test_measurement_echoes_its_window() -> None:
    measurement = _measure()
    assert (measurement.window_start, measurement.window_end) == (
        WINDOW_START,
        WINDOW_END,
    )


def test_measurement_is_frozen() -> None:
    measurement = _measure()
    with pytest.raises(AttributeError):
        measurement.expectancy = D("9")  # type: ignore[misc]


# --- counts and degenerate inputs --------------------------------------------------


@pytest.mark.parametrize("count", [0, 1, 2, 5, 24])
def test_sample_count_tracks_the_series(count: int) -> None:
    observations = make_series(["1"] * count)
    measurement = measure_edge(
        observations, edge_id="e", window_start="a", window_end="b"
    )
    assert measurement.sample_count == count


@pytest.mark.parametrize("statistic", _NINE_STATISTICS)
def test_empty_series_yields_none_not_zero(statistic: str) -> None:
    """Never fabricate certainty -- an absent statistic is `None`."""
    measurement = measure_edge((), edge_id="e", window_start="a", window_end="b")
    assert getattr(measurement, statistic) is None


def test_empty_series_still_produces_a_measurement() -> None:
    measurement = measure_edge((), edge_id="e", window_start="a", window_end="b")
    assert measurement.sample_count == 0
    assert measurement.measurement_id


def test_measurement_is_deterministic() -> None:
    assert _measure() == _measure()


def test_measurement_never_reads_the_clock() -> None:
    """Two measurements of the same observations are equal -- a clock
    read would make them differ."""
    observations = make_series(_ALTERNATING)
    first = measure_edge(observations, edge_id="e", window_start="a", window_end="b")
    second = measure_edge(observations, edge_id="e", window_start="a", window_end="b")
    assert first == second


@pytest.mark.parametrize("fold_count", [1, 2, 4, 8])
def test_fold_count_is_honoured(fold_count: int) -> None:
    observations = make_series(_ALTERNATING)
    measurement = measure_edge(
        observations,
        edge_id="e",
        window_start="a",
        window_end="b",
        fold_count=fold_count,
    )
    assert measurement.stability == compute_edge_stability_score(
        list(observations), fold_count=fold_count
    )

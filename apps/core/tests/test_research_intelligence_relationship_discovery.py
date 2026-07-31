"""Relationship Discovery (`docs/76` §8, ADR-0060) -- correlation,
correlation-shift and lead/lag structure between two instrument series.

Not to be confused with `aurum_core.relationship_discovery` (Milestone
27) -- this module reuses its `statistics.py` pure functions only."""

from decimal import Decimal

from aurum_core.research_intelligence.relationship_discovery import (
    ALL_RELATIONSHIP_SIGNAL_KINDS,
    RELATIONSHIP_SIGNAL_KIND_ORDER,
    discover_relationships,
    find_correlation,
    find_correlation_shift,
    find_lead_lag,
    relationships_of_kind,
)
from support.research_intelligence_fixtures import D, make_series_pair

_TIMEDELTA_HOURS = 1


def test_relationship_signal_kind_order_matches_all_kinds() -> None:
    assert set(RELATIONSHIP_SIGNAL_KIND_ORDER) == ALL_RELATIONSHIP_SIGNAL_KINDS


def test_relationship_signal_kind_order_has_three_kinds() -> None:
    assert len(RELATIONSHIP_SIGNAL_KIND_ORDER) == 3


# --- find_correlation ------------------------------------------------------------------


def test_find_correlation_discovers_a_strong_correlation() -> None:
    pair = make_series_pair(
        series_a=tuple(D(i) for i in range(1, 21)),
        series_b=tuple(D(i) * D("2") for i in range(1, 21)),
    )
    signal = find_correlation(pair)
    assert signal is not None
    assert signal.relationship_kind == "correlation"
    assert signal.statistic == D("1")


def test_find_correlation_below_floor_is_none() -> None:
    """A floor above `1` can never be cleared by any Pearson
    correlation (bounded in `[-1, 1]`), regardless of the data."""
    pair = make_series_pair()
    assert find_correlation(pair, floor=Decimal("1.5")) is None


def test_find_correlation_signal_id_is_deterministic() -> None:
    pair = make_series_pair()
    first = find_correlation(pair)
    second = find_correlation(pair)
    assert first is not None and second is not None
    assert first.signal_id == second.signal_id


# --- find_correlation_shift -------------------------------------------------------------


def test_find_correlation_shift_discovers_a_regime_change() -> None:
    """Early half perfectly correlated, late half perfectly
    anti-correlated -- the milestone's own "changing correlations"."""
    early_a = tuple(D(i) for i in range(1, 11))
    early_b = tuple(D(i) for i in range(1, 11))
    late_a = tuple(D(i) for i in range(1, 11))
    late_b = tuple(D(11 - i) for i in range(1, 11))
    pair = make_series_pair(series_a=early_a + late_a, series_b=early_b + late_b)
    signal = find_correlation_shift(pair)
    assert signal is not None
    assert signal.relationship_kind == "correlation_shift"


def test_find_correlation_shift_below_floor_is_none() -> None:
    pair = make_series_pair(
        series_a=tuple(D(i) for i in range(1, 21)),
        series_b=tuple(D(i) * D("2") for i in range(1, 21)),
    )
    assert find_correlation_shift(pair, floor=Decimal("0.99")) is None


def test_find_correlation_shift_below_min_half_length_is_none() -> None:
    pair = make_series_pair(
        series_a=(D("1"), D("2"), D("3")), series_b=(D("3"), D("1"), D("2"))
    )
    assert find_correlation_shift(pair, min_half_length=5) is None


# --- find_lead_lag ------------------------------------------------------------------


def test_find_lead_lag_discovers_a_leading_instrument() -> None:
    base = tuple(D(i) for i in range(1, 21))
    leader = base
    follower = (D("0"), *base[:-1])  # follower is leader shifted by one period
    pair = make_series_pair(series_a=leader, series_b=follower)
    signal = find_lead_lag(pair)
    assert signal is not None
    assert signal.relationship_kind == "lead_lag"
    assert signal.lag is not None


def test_find_lead_lag_below_floor_is_none() -> None:
    """A floor above `1` can never be cleared by any Pearson
    correlation (bounded in `[-1, 1]`), regardless of the data --
    foolproof rather than relying on picked values happening to be weak
    at every candidate lag."""
    pair = make_series_pair()
    assert find_lead_lag(pair, floor=Decimal("1.5")) is None


def test_find_lead_lag_respects_max_lag() -> None:
    pair = make_series_pair()
    signal = find_lead_lag(pair, max_lag=1)
    if signal is not None:
        assert signal.lag is not None
        assert abs(signal.lag) <= 1


# --- discover_relationships -----------------------------------------------------------


def test_discover_relationships_over_empty_pairs_is_empty() -> None:
    assert discover_relationships(()) == ()


def test_discover_relationships_is_order_independent() -> None:
    """The same two instruments in either input order discover
    identical signals, via canonicalisation."""
    forward = make_series_pair(instrument_a="EURUSD", instrument_b="GBPUSD")
    backward = make_series_pair(
        instrument_a="GBPUSD",
        instrument_b="EURUSD",
        series_a=forward.series_b,
        series_b=forward.series_a,
    )
    assert discover_relationships((forward,)) == discover_relationships((backward,))


def test_discover_relationships_canonicalises_instrument_order() -> None:
    pair = make_series_pair(instrument_a="ZZZUSD", instrument_b="AAAUSD")
    signals = discover_relationships((pair,))
    for signal in signals:
        assert signal.instrument_a <= signal.instrument_b


def test_discover_relationships_is_sorted() -> None:
    signals = discover_relationships((make_series_pair(),))
    assert list(signals) == sorted(signals)


def test_discover_relationships_is_deterministic() -> None:
    pair = make_series_pair()
    assert discover_relationships((pair,)) == discover_relationships((pair,))


def test_discover_relationships_over_multiple_pairs() -> None:
    first = make_series_pair(instrument_a="EURUSD", instrument_b="GBPUSD")
    second = make_series_pair(instrument_a="USDJPY", instrument_b="USDCHF")
    signals = discover_relationships((first, second))
    instruments = {(s.instrument_a, s.instrument_b) for s in signals}
    assert instruments <= {("EURUSD", "GBPUSD"), ("USDCHF", "USDJPY")}


# --- relationships_of_kind ----------------------------------------------------------


def test_relationships_of_kind_filters() -> None:
    signals = discover_relationships((make_series_pair(),))
    filtered = relationships_of_kind(signals, kind="correlation")
    assert all(s.relationship_kind == "correlation" for s in filtered)


def test_relationships_of_kind_with_no_matches_is_empty() -> None:
    assert relationships_of_kind((), kind="correlation") == ()

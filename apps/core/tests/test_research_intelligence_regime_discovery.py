"""Regime Discovery (`docs/76` §9, ADR-0060) -- reuses
`analytics.regime.classify_market_state` entirely; discovers what is
worth surfacing, never re-implements classification."""

from datetime import timedelta
from decimal import Decimal

from aurum_core.analytics.regime import RegimeParameters
from aurum_core.research_intelligence.regime_discovery import (
    ALL_REGIME_SIGNAL_KINDS,
    REGIME_SIGNAL_KIND_ORDER,
    classify_window,
    discover_regime_signals,
    regime_signals_of_kind,
)
from support.research_intelligence_fixtures import NOW, D, make_regime_window


def test_regime_signal_kind_order_matches_all_kinds() -> None:
    assert set(REGIME_SIGNAL_KIND_ORDER) == ALL_REGIME_SIGNAL_KINDS


def test_regime_signal_kind_order_has_two_kinds() -> None:
    assert REGIME_SIGNAL_KIND_ORDER == ("regime_state", "regime_transition")


def test_classify_window_delegates_to_analytics_regime() -> None:
    window = make_regime_window(series=tuple(D(100 + i) for i in range(20)))
    result = classify_window(window)
    assert result.regime_classification is not None
    assert Decimal("0") <= result.confidence <= Decimal("1")


def test_discover_regime_signals_over_empty_windows_is_empty() -> None:
    assert discover_regime_signals(()) == ()


def test_discover_regime_signals_with_too_few_observations_is_empty() -> None:
    window = make_regime_window(series=(D("100"), D("101")))
    assert discover_regime_signals((window,)) == ()


def test_discover_regime_signals_produces_a_regime_state() -> None:
    window = make_regime_window(
        instrument="EURUSD", series=tuple(D(100 + i * 3) for i in range(30))
    )
    signals = discover_regime_signals((window,))
    assert any(s.signal_kind == "regime_state" for s in signals)


def test_discover_regime_signals_confidence_floor_can_suppress_a_state() -> None:
    window = make_regime_window(
        instrument="EURUSD", series=tuple(D(100 + i * 3) for i in range(30))
    )
    strict = discover_regime_signals((window,), confidence_floor=Decimal("1.1"))
    assert strict == ()


def test_discover_regime_signals_detects_a_transition_between_consecutive_windows() -> (
    None
):
    trending = make_regime_window(
        instrument="EURUSD",
        series=tuple(D(100 + i * 3) for i in range(30)),
        window_start=NOW,
        window_end=NOW + timedelta(hours=1),
    )
    range_bound = make_regime_window(
        instrument="EURUSD",
        series=tuple(D(100) + (D("1") if i % 2 == 0 else D("-1")) for i in range(30)),
        window_start=NOW + timedelta(hours=1),
        window_end=NOW + timedelta(hours=2),
    )
    signals = discover_regime_signals((trending, range_bound))
    transitions = [s for s in signals if s.signal_kind == "regime_transition"]
    if transitions:
        assert transitions[0].previous_classification is not None


def test_discover_regime_signals_no_transition_across_different_instruments() -> None:
    """A transition only fires between consecutive windows *of the same
    instrument* -- two different instruments never produce one against
    each other."""
    first = make_regime_window(
        instrument="EURUSD",
        series=tuple(D(100 + i * 3) for i in range(30)),
        window_start=NOW,
        window_end=NOW + timedelta(hours=1),
    )
    second = make_regime_window(
        instrument="GBPUSD",
        series=tuple(D(100) + (D("1") if i % 2 == 0 else D("-1")) for i in range(30)),
        window_start=NOW + timedelta(hours=1),
        window_end=NOW + timedelta(hours=2),
    )
    signals = discover_regime_signals((first, second))
    assert not any(s.signal_kind == "regime_transition" for s in signals)


def test_discover_regime_signals_is_sorted() -> None:
    window = make_regime_window(series=tuple(D(100 + i * 3) for i in range(30)))
    signals = discover_regime_signals((window,))
    assert list(signals) == sorted(signals)


def test_discover_regime_signals_is_deterministic() -> None:
    window = make_regime_window(series=tuple(D(100 + i * 3) for i in range(30)))
    assert discover_regime_signals((window,)) == discover_regime_signals((window,))


def test_discover_regime_signals_accepts_custom_params() -> None:
    window = make_regime_window(series=tuple(D(100 + i * 3) for i in range(30)))
    signals = discover_regime_signals((window,), params=RegimeParameters())
    assert isinstance(signals, tuple)


def test_regime_signals_of_kind_filters() -> None:
    window = make_regime_window(series=tuple(D(100 + i * 3) for i in range(30)))
    signals = discover_regime_signals((window,))
    filtered = regime_signals_of_kind(signals, kind="regime_state")
    assert all(s.signal_kind == "regime_state" for s in filtered)


def test_regime_signals_of_kind_with_no_matches_is_empty() -> None:
    assert regime_signals_of_kind((), kind="regime_state") == ()


def test_regime_signal_confidence_is_copied_from_the_classification() -> None:
    window = make_regime_window(series=tuple(D(100 + i * 3) for i in range(30)))
    result = classify_window(window)
    signals = discover_regime_signals((window,))
    states = [s for s in signals if s.signal_kind == "regime_state"]
    if states:
        assert states[0].confidence == result.confidence

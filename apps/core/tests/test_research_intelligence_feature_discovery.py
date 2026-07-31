"""Feature Discovery (`docs/76` §11, ADR-0060) -- entirely reused from
`feature_mining` (Milestone 21). Selection only: `GOOD`/`DEGRADED`
quality is usable, `POOR`/`UNAVAILABLE` is filtered, never surfaced with
a caveat."""

from aurum_core.research_intelligence.feature_discovery import (
    discover_feature_signals,
    feature_signals_for_category,
)
from support.research_intelligence_fixtures import point_in_time_contexts


def test_discover_feature_signals_returns_a_result_for_a_real_context() -> None:
    context = point_in_time_contexts()[0]
    signals = discover_feature_signals(context)
    assert isinstance(signals, tuple)


def test_discover_feature_signals_only_returns_acceptable_quality() -> None:
    context = point_in_time_contexts()[0]
    signals = discover_feature_signals(context)
    for signal in signals:
        assert signal.quality_state in {"GOOD", "DEGRADED"}


def test_discover_feature_signals_can_be_restricted_by_category() -> None:
    context = point_in_time_contexts()[0]
    restricted = discover_feature_signals(context, category="momentum")
    unrestricted = discover_feature_signals(context)
    assert len(restricted) <= len(unrestricted)


def test_discover_feature_signals_is_sorted() -> None:
    context = point_in_time_contexts()[0]
    signals = discover_feature_signals(context)
    assert list(signals) == sorted(signals)


def test_discover_feature_signals_is_deterministic() -> None:
    context = point_in_time_contexts()[0]
    assert discover_feature_signals(context) == discover_feature_signals(context)


def test_discover_feature_signals_carries_the_instrument() -> None:
    context = point_in_time_contexts(instrument="GBPUSD")[0]
    signals = discover_feature_signals(context)
    for signal in signals:
        assert signal.instrument == "GBPUSD"


def test_discover_feature_signals_accepts_a_narrower_acceptable_set() -> None:
    context = point_in_time_contexts()[0]
    only_good = discover_feature_signals(
        context, acceptable_quality_states=frozenset({"GOOD"})
    )
    default = discover_feature_signals(context)
    assert len(only_good) <= len(default)
    assert all(s.quality_state == "GOOD" for s in only_good)


def test_discover_feature_signals_signal_id_has_expected_prefix() -> None:
    context = point_in_time_contexts()[0]
    signals = discover_feature_signals(context)
    assert all(s.signal_id.startswith("rif-") for s in signals)


def test_feature_signals_for_category_filters_by_feature_id() -> None:
    context = point_in_time_contexts()[0]
    signals = discover_feature_signals(context)
    if signals:
        wanted = (signals[0].feature_id,)
        filtered = feature_signals_for_category(signals, feature_ids=wanted)
        assert all(s.feature_id in wanted for s in filtered)


def test_feature_signals_for_category_with_no_matching_ids_is_empty() -> None:
    context = point_in_time_contexts()[0]
    signals = discover_feature_signals(context)
    assert feature_signals_for_category(signals, feature_ids=("no-such-id",)) == ()


def test_feature_signals_for_category_does_not_recompute() -> None:
    """A view, not a recomputation -- narrowing an already-discovered
    set never changes any retained value."""
    context = point_in_time_contexts()[0]
    signals = discover_feature_signals(context)
    if signals:
        wanted = (signals[0].feature_id,)
        filtered = feature_signals_for_category(signals, feature_ids=wanted)
        assert filtered[0] == signals[0] or filtered == ()

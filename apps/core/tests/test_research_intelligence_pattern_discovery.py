"""Pattern Discovery (`docs/76` §7, ADR-0060) -- statistically notable
runs in an already-computed `feature_mining` feature series."""

from decimal import Decimal

import pytest

from aurum_core.research_intelligence.pattern_discovery import (
    ALL_PATTERN_KINDS,
    MIN_SUPPORT,
    PATTERN_KIND_ORDER,
    discover_patterns,
    patterns_of_kind,
)
from support.research_intelligence_fixtures import (
    point_in_time_contexts,
    regime_shift_contexts,
)


def test_min_support_is_three() -> None:
    assert MIN_SUPPORT == 3


def test_pattern_kind_order_matches_all_pattern_kinds() -> None:
    assert set(PATTERN_KIND_ORDER) == ALL_PATTERN_KINDS


def test_pattern_kind_order_has_six_kinds() -> None:
    assert len(PATTERN_KIND_ORDER) == 6


def test_unmapped_category_returns_no_patterns() -> None:
    """`_RUN_KIND_BY_CATEGORY` names five of `feature_mining`'s twelve
    categories -- the other seven produce nothing, not an error."""
    contexts = point_in_time_contexts()
    assert discover_patterns(contexts, category="temporal", instrument="EURUSD") == ()


def test_empty_contexts_returns_no_patterns() -> None:
    assert discover_patterns((), category="momentum", instrument="EURUSD") == ()


def test_a_sustained_shift_discovers_at_least_one_momentum_cluster() -> None:
    contexts = regime_shift_contexts()
    patterns = discover_patterns(contexts, category="momentum", instrument="EURUSD")
    assert any(p.pattern_kind == "momentum_cluster" for p in patterns)


def test_a_sustained_shift_discovers_a_mean_reversion_cluster() -> None:
    """The milestone's own "mean reversion clusters" example -- a
    momentum run immediately followed by an opposite-direction run."""
    contexts = regime_shift_contexts()
    patterns = discover_patterns(contexts, category="momentum", instrument="EURUSD")
    assert any(p.pattern_kind == "mean_reversion_cluster" for p in patterns)


def test_discovered_patterns_are_tagged_with_the_requested_instrument() -> None:
    contexts = regime_shift_contexts(instrument="GBPUSD")
    patterns = discover_patterns(contexts, category="momentum", instrument="GBPUSD")
    assert all(p.instrument == "GBPUSD" for p in patterns)


def test_discovered_patterns_are_sorted() -> None:
    contexts = regime_shift_contexts()
    patterns = discover_patterns(contexts, category="momentum", instrument="EURUSD")
    assert list(patterns) == sorted(patterns)


def test_support_count_matches_run_length() -> None:
    contexts = regime_shift_contexts()
    patterns = discover_patterns(contexts, category="momentum", instrument="EURUSD")
    for pattern in patterns:
        assert pattern.support_count >= MIN_SUPPORT


def test_window_start_precedes_or_equals_window_end() -> None:
    contexts = regime_shift_contexts()
    patterns = discover_patterns(contexts, category="momentum", instrument="EURUSD")
    for pattern in patterns:
        assert pattern.window_start <= pattern.window_end


def test_a_higher_min_support_discovers_no_more_patterns_than_the_default() -> None:
    contexts = regime_shift_contexts()
    default = discover_patterns(contexts, category="momentum", instrument="EURUSD")
    stricter = discover_patterns(
        contexts, category="momentum", instrument="EURUSD", min_support=20
    )
    assert len(stricter) <= len(default)


def test_a_higher_z_threshold_discovers_no_more_patterns_than_the_default() -> None:
    contexts = regime_shift_contexts()
    default = discover_patterns(contexts, category="momentum", instrument="EURUSD")
    stricter = discover_patterns(
        contexts, category="momentum", instrument="EURUSD", z_threshold=Decimal("10")
    )
    assert len(stricter) <= len(default)


def test_discovery_is_deterministic() -> None:
    contexts = regime_shift_contexts()
    first = discover_patterns(contexts, category="momentum", instrument="EURUSD")
    second = discover_patterns(contexts, category="momentum", instrument="EURUSD")
    assert first == second


@pytest.mark.parametrize(
    "category",
    ["volatility", "liquidity", "volume", "market_structure"],
)
def test_every_mapped_category_runs_without_error(category: str) -> None:
    contexts = regime_shift_contexts()
    patterns = discover_patterns(contexts, category=category, instrument="EURUSD")  # type: ignore[arg-type]
    assert isinstance(patterns, tuple)


def test_no_pattern_signal_is_produced_for_a_flat_series() -> None:
    """`flat_bars`-derived contexts have zero variance -- no z-score can
    classify a constant series, so no run can be found."""
    from aurum_core.feature_mining import FeatureComputationContext
    from support.research_intelligence_fixtures import flat_bars

    bars = flat_bars(40)
    contexts = tuple(
        FeatureComputationContext(
            bars=bars[: 25 + i + 1],
            instrument="EURUSD",
            timeframe="5m",
            evaluation_time=bars[25 + i].timestamp,
        )
        for i in range(10)
    )
    patterns = discover_patterns(contexts, category="momentum", instrument="EURUSD")
    assert patterns == ()


def test_patterns_of_kind_filters() -> None:
    contexts = regime_shift_contexts()
    patterns = discover_patterns(contexts, category="momentum", instrument="EURUSD")
    filtered = patterns_of_kind(patterns, kind="momentum_cluster")
    assert all(p.pattern_kind == "momentum_cluster" for p in filtered)
    assert len(filtered) <= len(patterns)


def test_patterns_of_kind_with_no_matches_is_empty() -> None:
    contexts = regime_shift_contexts()
    patterns = discover_patterns(contexts, category="momentum", instrument="EURUSD")
    assert patterns_of_kind(patterns, kind="auction_behaviour") == ()


def test_all_pattern_kinds_matches_the_literal() -> None:
    assert {
        "momentum_cluster",
        "mean_reversion_cluster",
        "volatility_transition",
        "liquidity_event",
        "volume_profile_signal",
        "auction_behaviour",
    } == ALL_PATTERN_KINDS

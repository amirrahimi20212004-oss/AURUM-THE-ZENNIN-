"""`discovery.vocabulary` tests. Pure functions -- no database required."""

from aurum_core.discovery.vocabulary import (
    ALL_HYPOTHESIS_CATEGORIES,
    ALL_INSTRUMENT_CLASSES,
    ALL_PROMOTION_STATUSES,
    is_valid_hypothesis_category,
    is_valid_instrument_class,
    is_valid_promotion_status,
)


def test_hypothesis_categories_has_exactly_ten_entries() -> None:
    assert len(ALL_HYPOTHESIS_CATEGORIES) == 10


def test_instrument_scope_is_closed_to_forex_metals_indices() -> None:
    """Task brief "Instrument Scope (Version 1)" -- an explicit
    architectural constraint, not an oversight."""
    assert {"forex", "metals", "indices"} == ALL_INSTRUMENT_CLASSES


def test_instrument_scope_excludes_out_of_scope_asset_classes() -> None:
    for excluded in ("stocks", "equities", "etfs", "options", "crypto"):
        assert not is_valid_instrument_class(excluded)


def test_promotion_statuses_has_exactly_eight_entries() -> None:
    assert len(ALL_PROMOTION_STATUSES) == 8
    assert {
        "draft",
        "backtested",
        "validated",
        "shadow",
        "candidate",
        "approved",
        "archived",
        "rejected",
    } == ALL_PROMOTION_STATUSES


def test_is_valid_hypothesis_category() -> None:
    assert is_valid_hypothesis_category("trend_continuation")
    assert not is_valid_hypothesis_category("astrology")


def test_is_valid_promotion_status() -> None:
    assert is_valid_promotion_status("draft")
    assert not is_valid_promotion_status("unknown_stage")

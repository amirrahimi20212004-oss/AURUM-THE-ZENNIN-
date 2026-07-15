"""`feature_mining.categories` tests. Pure functions -- no database
required.
"""

from aurum_core.feature_mining.categories import (
    ALL_FEATURE_CATEGORIES,
    RESERVED_CATEGORIES,
    is_valid_feature_category,
)


def test_twelve_categories_registered() -> None:
    assert len(ALL_FEATURE_CATEGORIES) == 12


def test_reserved_categories_are_a_subset() -> None:
    assert RESERVED_CATEGORIES <= ALL_FEATURE_CATEGORIES
    assert {"trend", "cross_instrument", "regime_dependent"} == RESERVED_CATEGORIES


def test_is_valid_feature_category() -> None:
    assert is_valid_feature_category("volatility")
    assert not is_valid_feature_category("astrology")

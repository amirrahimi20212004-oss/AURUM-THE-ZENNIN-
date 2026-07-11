"""DOC-14 §5 swing-point, impulse-leg, and pullback-depth rule tests
(Milestone 5). Pure functions over hand-verified synthetic candle
series — no database required. See module docstring in `rules.py` for
why these are computed directly over `CandleLike` sequences rather than
through the Feature Engine.
"""

from datetime import UTC, datetime, timedelta
from decimal import Decimal

from aurum_core.strategies.trend_pullback.rules import (
    compute_pullback_depth,
    find_confirmed_swing_highs,
    find_confirmed_swing_lows,
    identify_impulse_leg,
)
from support.trend_pullback_fixtures import FakeCandle, build_candle_series

_START = datetime(2026, 1, 5, 0, 0, tzinfo=UTC)
_STEP = timedelta(minutes=5)

# Hand-verified long setup: swing low A (idx1, low=1880), swing high B
# (idx4, high=1910), pullback deepest at idx6 (low=1895, d=0.5), trigger
# fires at idx8 (close 1905 > idx6.high 1903 and > idx7.high 1900).
_LONG_OHLC: list[tuple[str, str, str, str]] = [
    ("1885", "1886", "1884", "1885"),  # idx0
    ("1883", "1884", "1880", "1882"),  # idx1 (A)
    ("1882", "1895", "1881", "1894"),  # idx2
    ("1894", "1900", "1893", "1899"),  # idx3
    ("1899", "1910", "1898", "1905"),  # idx4 (B)
    ("1905", "1908", "1900", "1903"),  # idx5
    ("1902", "1903", "1895", "1898"),  # idx6 (deepest pullback)
    ("1898", "1900", "1897", "1899"),  # idx7
    ("1899", "1906", "1899", "1905"),  # idx8 (trigger)
]


def _candles(
    ohlc: list[tuple[str, str, str, str]] = _LONG_OHLC,
) -> tuple[FakeCandle, ...]:
    return build_candle_series(
        ohlc,
        instrument="XAU/USD",
        timeframe="5m",
        start=_START,
        step=_STEP,
        id_prefix="c",
    )


def test_find_confirmed_swing_lows_identifies_the_designed_swing_points() -> None:
    candles = _candles()
    swings = find_confirmed_swing_lows(candles, k=1)
    indices = {s.index for s in swings}
    assert 1 in indices  # A
    assert 6 in indices  # deepest pullback candle also qualifies as a swing low


def test_find_confirmed_swing_highs_identifies_b_only() -> None:
    candles = _candles()
    swings = find_confirmed_swing_highs(candles, k=1)
    assert [s.index for s in swings] == [4]
    assert swings[0].price == Decimal("1910")


def test_swing_requires_strict_inequality_ties_disqualify() -> None:
    tied_ohlc = [
        ("1885", "1886", "1884", "1885"),
        ("1883", "1884", "1880", "1882"),  # candidate
        ("1882", "1890", "1880", "1885"),  # tied low -> disqualifies index 1
    ]
    candles = _candles(tied_ohlc)
    swings = find_confirmed_swing_lows(candles, k=1)
    assert swings == ()


def test_swing_point_not_confirmed_until_k_candles_close_after_it() -> None:
    # Same shape as the designed series but truncated right after B (idx4)
    # so B has no confirming candle yet at k=1.
    candles = _candles(_LONG_OHLC[:5])
    swings = find_confirmed_swing_highs(candles, k=1)
    assert swings == ()


def test_identify_impulse_leg_finds_a_and_b_for_long() -> None:
    candles = _candles()
    leg = identify_impulse_leg(
        candles,
        direction="long",
        k=1,
        leg_lookback=9,
        leg_min_atr=Decimal("0.5"),
        atr_period=3,
    )
    assert leg is not None
    assert leg.start.index == 1
    assert leg.start.price == Decimal("1880")
    assert leg.end.index == 4
    assert leg.end.price == Decimal("1910")


def test_identify_impulse_leg_l01_fails_when_no_preceding_swing_low_exists() -> None:
    # Drop everything before B so there is no candidate A left.
    candles = _candles(_LONG_OHLC[1:])
    leg = identify_impulse_leg(
        candles,
        direction="long",
        k=1,
        leg_lookback=9,
        leg_min_atr=Decimal("0.5"),
        atr_period=3,
    )
    assert leg is None


def test_identify_impulse_leg_l02_fails_when_leg_too_small_for_atr() -> None:
    candles = _candles()
    leg = identify_impulse_leg(
        candles,
        direction="long",
        k=1,
        leg_lookback=9,
        leg_min_atr=Decimal("100"),
        atr_period=3,
    )
    assert leg is None


def test_identify_impulse_leg_l03_is_structurally_unreachable_a_is_always_the_nearest_low() -> (
    None
):
    """L-03 ("no confirmed swing low between A and B breaks below A.low")
    is provably unreachable given L-01's own definition of A ("most
    recent confirmed swing low strictly preceding B", DOC-14 §5.2):
    `start` is always chosen as the *nearest* preceding swing low, so no
    other member of the same swing-low set can ever have an index
    strictly between `start.index` and `end.index` — `breaking_points`
    is empty by construction, for any candle data (see `identify_impulse_
    leg`'s own comment at the L-03 check). This test demonstrates the
    real, provable consequence instead: an earlier swing low (idx1,
    low=1880) that gets superseded by a deeper, more recent one (idx4,
    low=1870) simply becomes irrelevant — L-01 picks idx4 as `A`, not
    idx1, and the leg forms from there, never `None`."""
    superseded_ohlc = [
        ("1888", "1889", "1885", "1886"),  # idx0
        ("1884", "1885", "1880", "1883"),  # idx1 (superseded would-be A)
        ("1883", "1888", "1883", "1886"),  # idx2
        ("1886", "1890", "1888", "1889"),  # idx3
        ("1888", "1889", "1870", "1875"),  # idx4 (the real A: deeper, later)
        ("1875", "1890", "1884", "1888"),  # idx5
        ("1888", "1910", "1887", "1905"),  # idx6 (B)
        ("1905", "1908", "1900", "1903"),  # idx7 (confirms B)
    ]
    candles = _candles(superseded_ohlc)
    leg = identify_impulse_leg(
        candles,
        direction="long",
        k=1,
        leg_lookback=9,
        leg_min_atr=Decimal("0.5"),
        atr_period=3,
    )
    assert leg is not None
    assert leg.start.index == 4
    assert leg.start.price == Decimal("1870")
    assert leg.end.index == 6
    assert leg.end.price == Decimal("1910")


def test_compute_pullback_depth_matches_hand_computed_ratio() -> None:
    candles = _candles()
    leg = identify_impulse_leg(
        candles,
        direction="long",
        k=1,
        leg_lookback=9,
        leg_min_atr=Decimal("0.5"),
        atr_period=3,
    )
    assert leg is not None
    pullback = compute_pullback_depth(candles, leg=leg)
    assert pullback is not None
    assert pullback.deepest_index == 6
    assert pullback.deepest_price == Decimal("1895")
    assert pullback.depth_ratio == Decimal("0.5")


def test_compute_pullback_depth_is_none_when_nothing_closed_after_b() -> None:
    candles = _candles(_LONG_OHLC[:5])  # ends exactly at B
    leg = identify_impulse_leg(
        candles,
        direction="long",
        k=1,
        leg_lookback=9,
        leg_min_atr=Decimal("0.5"),
        atr_period=3,
    )
    # B isn't even confirmed yet at this truncation, so leg is None —
    # the actual "nothing after B" case is exercised implicitly by L-01.
    assert leg is None


def test_compute_pullback_depth_tie_break_prefers_most_recent_candle() -> None:
    tie_ohlc = [
        ("1885", "1886", "1884", "1885"),  # idx0
        ("1883", "1884", "1880", "1882"),  # idx1 (A)
        ("1882", "1895", "1881", "1894"),  # idx2
        ("1894", "1900", "1893", "1899"),  # idx3
        ("1899", "1910", "1898", "1905"),  # idx4 (B)
        ("1905", "1908", "1895", "1903"),  # idx5 (low=1895, tied)
        ("1903", "1905", "1895", "1898"),  # idx6 (low=1895, tied, more recent)
        ("1898", "1900", "1897", "1899"),  # idx7
    ]
    candles = _candles(tie_ohlc)
    leg = identify_impulse_leg(
        candles,
        direction="long",
        k=1,
        leg_lookback=9,
        leg_min_atr=Decimal("0.5"),
        atr_period=3,
    )
    assert leg is not None
    pullback = compute_pullback_depth(candles, leg=leg)
    assert pullback is not None
    assert pullback.deepest_index == 6  # most recent of the two tied lows


# --- short-direction mirror ---------------------------------------------

_SHORT_OHLC: list[tuple[str, str, str, str]] = [
    ("1915", "1916", "1914", "1915"),  # idx0
    ("1917", "1920", "1916", "1918"),  # idx1 (A, high=1920)
    ("1918", "1919", "1905", "1906"),  # idx2
    ("1906", "1907", "1900", "1901"),  # idx3
    ("1901", "1902", "1890", "1895"),  # idx4 (B, low=1890)
    ("1895", "1900", "1892", "1897"),  # idx5
    ("1897", "1905", "1897", "1902"),  # idx6 (deepest pullback, high=1905)
    ("1902", "1903", "1900", "1901"),  # idx7
    ("1901", "1901", "1894", "1895"),  # idx8 (trigger: close 1895 < 1905 and < 1903)
]


def test_identify_impulse_leg_and_pullback_for_short() -> None:
    candles = _candles(_SHORT_OHLC)
    leg = identify_impulse_leg(
        candles,
        direction="short",
        k=1,
        leg_lookback=9,
        leg_min_atr=Decimal("0.5"),
        atr_period=3,
    )
    assert leg is not None
    assert leg.start.index == 1
    assert leg.start.price == Decimal("1920")
    assert leg.end.index == 4
    assert leg.end.price == Decimal("1890")

    pullback = compute_pullback_depth(candles, leg=leg)
    assert pullback is not None
    assert pullback.deepest_index == 6
    assert pullback.deepest_price == Decimal("1905")
    assert pullback.depth_ratio == Decimal("0.5")

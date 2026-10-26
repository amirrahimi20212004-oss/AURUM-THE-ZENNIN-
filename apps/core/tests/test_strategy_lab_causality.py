"""Look-ahead safeguards: delete the future and nothing about the past
may change. Applied to every indicator, the regime engine and every
signal generator (the T-LOOKAHEAD technique `test_market_view.py` uses
for the live platform)."""

from __future__ import annotations

import math
from dataclasses import replace

import numpy as np
import pytest

from aurum_core.strategy_lab import indicators as ind
from aurum_core.strategy_lab.data.bars import BarSeries
from aurum_core.strategy_lab.regime.features import compute_regimes
from aurum_core.strategy_lab.strategies import GENERATORS, StrategyContext
from aurum_core.strategy_lab.synthetic import SyntheticSpec, synthetic_bars

FULL = synthetic_bars(
    SyntheticSpec(days=40, timeframe_seconds=300, seed=5, persistence=0.1)
)
CUTS = (2500, 5000, 7300)


def _same(a: np.ndarray, b: np.ndarray) -> bool:
    return bool(np.array_equal(a[: len(b)], b, equal_nan=True))


def _series_fns() -> dict[str, object]:
    return {
        "sma": lambda b: ind.sma(b.close, 20),
        "ema": lambda b: ind.ema(b.close, 20),
        "wilder": lambda b: ind.wilder(b.close, 14),
        "atr": lambda b: ind.atr(b, 14),
        "rsi": lambda b: ind.rsi(b.close, 14),
        "roc": lambda b: ind.roc(b.close, 2),
        "stoch_k": lambda b: ind.stochastic(b)[0],
        "stoch_d": lambda b: ind.stochastic(b)[1],
        "cci": lambda b: ind.cci(b, 20),
        "macd": lambda b: ind.macd(b.close)[0],
        "macd_signal": lambda b: ind.macd(b.close)[1],
        "adx": lambda b: ind.adx(b)[2],
        "plus_di": lambda b: ind.adx(b)[0],
        "bollinger_low": lambda b: ind.bollinger(b.close)[0],
        "ichimoku_a": lambda b: ind.ichimoku_cloud(b)[0],
        "ichimoku_b": lambda b: ind.ichimoku_cloud(b)[1],
        "zscore": lambda b: ind.zscore(b.close, 50),
        "efficiency": lambda b: ind.efficiency_ratio(b.close, 48),
        "realised_vol": lambda b: ind.realised_vol(b.close, 48),
        "pct": lambda b: ind.expanding_percentile(ind.realised_vol(b.close, 48), 200),
        "vwap": lambda b: ind.session_vwap(
            b, (b.open_ns // (86_400 * 10**9)).astype(np.int64)
        )[0],
    }


@pytest.mark.parametrize("name", sorted(_series_fns()))
def test_indicator_is_causal(name: str) -> None:
    fn = _series_fns()[name]
    full = fn(FULL)  # type: ignore[operator]
    for cut in CUTS:
        assert _same(full, fn(FULL.slice(0, cut))), f"{name} changed when bars after {cut} were removed"  # type: ignore[operator]


def test_regime_features_and_labels_are_causal() -> None:
    full = compute_regimes(StrategyContext(FULL))
    for cut in CUTS:
        part = compute_regimes(StrategyContext(FULL.slice(0, cut)))
        for key, values in part.numeric.items():
            assert _same(full.numeric[key], values), key
        for axis, codes in part.codes.items():
            assert np.array_equal(full.codes[axis][:cut], codes), axis


SYMBOL_FOR = {"orb_conditional": "NQ"}
"""Generators defined for one instrument get bars labelled as it."""


def _signals(bars: BarSeries, gid: str) -> set[tuple[object, ...]]:
    gen = GENERATORS[gid]
    if gid in SYMBOL_FOR:
        bars = replace(bars, instrument=SYMBOL_FOR[gid])
    ctx = StrategyContext(bars)
    # Decide on the final bar too, so a one-bar peek meets a missing future.
    ctx.decide_on_last_bar = True
    ss = gen.fn(ctx, gen.resolve({}))
    return {
        (
            s.decision_index,
            s.direction,
            s.entry_type,
            s.entry_price,
            s.stop_price,
            s.target_price,
            s.valid_bars,
            tuple((k, round(v, 9)) for k, v in s.annotations if math.isfinite(v)),
        )
        for s in ss.signals
    }


SKIP = {"random_entry"}  # its draw size depends on the pool size by design
GENERATOR_IDS = sorted(
    g for g, spec in GENERATORS.items() if g not in SKIP and not spec.requires_aux
)


@pytest.mark.parametrize("gid", GENERATOR_IDS)
def test_generator_never_reads_the_future(gid: str) -> None:
    full = _signals(FULL, gid)
    for cut in CUTS:
        part = _signals(FULL.slice(0, cut), gid)
        # Every decision up to and including the truncated series' last bar.
        expected = {s for s in full if int(s[0]) < cut}  # type: ignore[call-overload]
        got = {s for s in part if int(s[0]) < cut}  # type: ignore[call-overload]
        assert (
            got == expected
        ), f"{gid}: signals before bar {cut} changed when later bars were removed"


def test_lead_lag_uses_only_aligned_past_values() -> None:
    other = synthetic_bars(SyntheticSpec(days=40, timeframe_seconds=300, seed=9))
    gen = GENERATORS["lead_lag"]
    cut = 5000
    full_ctx = StrategyContext(FULL, aux={"leader": other})
    part_ctx = StrategyContext(FULL.slice(0, cut), aux={"leader": other.slice(0, cut)})
    full_ctx.decide_on_last_bar = part_ctx.decide_on_last_bar = True
    full = gen.fn(full_ctx, gen.resolve({}))
    part = gen.fn(part_ctx, gen.resolve({}))
    f = {
        (s.decision_index, s.direction) for s in full.signals if s.decision_index < cut
    }
    p = {
        (s.decision_index, s.direction) for s in part.signals if s.decision_index < cut
    }
    assert f == p


def test_the_lookahead_check_catches_a_one_bar_peek() -> None:
    """The check above must be able to fail: a generator that reads the
    next bar's close is caught."""
    from aurum_core.strategy_lab.engine.orders import Signal
    from aurum_core.strategy_lab.strategies.base import SignalSet, decision_indices

    def leaky(bars: BarSeries) -> set[int]:
        ctx = StrategyContext(bars)
        ctx.decide_on_last_bar = True
        c = bars.close
        nxt = np.r_[c[1:], np.nan]
        out = SignalSet()
        for i in decision_indices(ctx, nxt > c):
            out.signals.append(Signal(i, 1, "market", stop_price=float(c[i]) - 5))
        return {s.decision_index for s in out.signals}

    cut = 5000
    full = {i for i in leaky(FULL) if i < cut}
    part = leaky(FULL.slice(0, cut))
    assert full != part

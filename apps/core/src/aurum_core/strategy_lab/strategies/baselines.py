"""Controls (directive §21): random entry, always long/short, simple
momentum, simple mean reversion, no trade.

A control is only informative when matched to what it controls. Each
accepts `decision_bars` (the strategy's own decision indices) and
`stop_atr` (the strategy's median stop distance in ATR units); the
validation layer fills both from the strategy's run, so the control
differs from the strategy in exactly one thing — how the direction or
the timing was chosen.

Randomness: numpy's PCG64 bit generator, seeded explicitly. PCG64's
stream is documented as stable across platforms and numpy versions
for a given seed (ADR-0067 records why this, not `common.rng`, is used
for the lab's vectorised draws).
"""

from __future__ import annotations

import numpy as np

from aurum_core.strategy_lab.engine.orders import Signal
from aurum_core.strategy_lab.strategies.base import (
    Params,
    SignalSet,
    StrategyContext,
    register,
)

_BASE = {"decision_bars": None, "stop_atr": 1.5, "step": 12, "session": "any"}


def _decisions(ctx: StrategyContext, p: Params) -> list[int]:
    if p["decision_bars"] is not None:
        return [int(i) for i in p["decision_bars"] if ctx.can_decide(int(i))]
    sess = ctx.session_mask(p["session"])
    step = max(1, int(p["step"]))
    idx = np.flatnonzero(sess)
    return [int(i) for i in idx[::step] if ctx.can_decide(int(i))]


def _signals(
    ctx: StrategyContext,
    decisions: list[int],
    directions: list[int],
    stop_atr: float,
    tag: str,
) -> SignalSet:
    a = ctx.atr(14)
    c = ctx.bars.close
    out = SignalSet()
    for i, d in zip(decisions, directions, strict=True):
        if d == 0 or not np.isfinite(a[i]):
            continue
        out.signals.append(
            Signal(
                i, d, "market", stop_price=float(c[i] - d * stop_atr * a[i]), tag=tag
            )
        )
    return out


@register(
    "random_entry",
    version="1",
    defaults={
        **_BASE,
        "seed": 0,
        "n_trades": None,
        "long_share": 0.5,
        "eligible_bars": None,
    },
    description=(
        "BASE-01: `n_trades` decision bars drawn without replacement from the "
        "eligible bars (the strategy's session-filtered bars), directions drawn with "
        "P(long)=long_share. With decision_bars given, keeps the strategy's timing "
        "and randomises only direction."
    ),
)
def random_entry(ctx: StrategyContext, p: Params) -> SignalSet:
    rng = np.random.Generator(np.random.PCG64(int(p["seed"])))
    if p["decision_bars"] is not None:
        decisions = _decisions(ctx, p)
    else:
        if p["eligible_bars"] is not None:
            pool = np.asarray([i for i in p["eligible_bars"] if ctx.can_decide(int(i))])
        else:
            sess = ctx.session_mask(p["session"])
            pool = np.flatnonzero(sess)
            pool = pool[(pool >= ctx.decision_start) & (pool < ctx.last_decision)]
        count = min(
            len(pool), int(p["n_trades"] or max(1, len(pool) // max(1, int(p["step"]))))
        )
        decisions = (
            sorted(int(x) for x in rng.choice(pool, size=count, replace=False))
            if count
            else []
        )
    directions = [
        1 if u < float(p["long_share"]) else -1
        for u in rng.random(len(decisions)).tolist()
    ]
    return _signals(ctx, decisions, directions, float(p["stop_atr"]), "random")


@register("always_long", version="1", defaults=dict(_BASE), description="BASE-02.")
def always_long(ctx: StrategyContext, p: Params) -> SignalSet:
    d = _decisions(ctx, p)
    return _signals(ctx, d, [1] * len(d), float(p["stop_atr"]), "always_long")


@register("always_short", version="1", defaults=dict(_BASE), description="BASE-03.")
def always_short(ctx: StrategyContext, p: Params) -> SignalSet:
    d = _decisions(ctx, p)
    return _signals(ctx, d, [-1] * len(d), float(p["stop_atr"]), "always_short")


@register(
    "simple_momentum",
    version="1",
    defaults=dict(_BASE),
    description="BASE-04: sign of the last bar's change.",
)
def simple_momentum(ctx: StrategyContext, p: Params) -> SignalSet:
    d = _decisions(ctx, p)
    c = ctx.bars.close
    dirs = [int(np.sign(c[i] - c[i - 1])) if i > 0 else 0 for i in d]
    return _signals(ctx, d, dirs, float(p["stop_atr"]), "simple_momentum")


@register(
    "simple_mean_reversion",
    version="1",
    defaults=dict(_BASE),
    description="BASE-05: against the last bar.",
)
def simple_mean_reversion(ctx: StrategyContext, p: Params) -> SignalSet:
    d = _decisions(ctx, p)
    c = ctx.bars.close
    dirs = [-int(np.sign(c[i] - c[i - 1])) if i > 0 else 0 for i in d]
    return _signals(ctx, d, dirs, float(p["stop_atr"]), "simple_mean_reversion")


@register(
    "no_trade", version="1", defaults=dict(_BASE), description="BASE-06: never trades."
)
def no_trade(ctx: StrategyContext, p: Params) -> SignalSet:
    return SignalSet()

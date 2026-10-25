"""Funded-account compatibility (directive §24), downstream of
validation and never the reason a strategy is accepted.

There are **no built-in firm rules**: account rules change and differ
by firm and plan, so the caller supplies a verified `AccountRules`
(with its source and verification date). The evaluator bootstraps the
strategy's daily R (circular blocks, preserving loss clustering) into
many challenge attempts and estimates the pass and breach
probabilities.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass

import numpy as np


@dataclass(frozen=True, slots=True)
class AccountRules:
    firm: str
    plan: str
    source: str
    verified_on: str
    account_size: float
    profit_target_pct: float
    max_daily_loss_pct: float
    max_total_loss_pct: float
    trailing_drawdown: bool
    min_trading_days: int
    max_days: int | None
    consistency_max_day_share: float | None
    """Largest single day's share of total profit allowed (None = no rule)."""
    fee: float
    overnight_allowed: bool = True
    news_trading_allowed: bool = True

    def __post_init__(self) -> None:
        if not self.source.strip() or not self.verified_on.strip():
            raise ValueError("account rules need a source and a verification date")


def evaluate(
    daily_r: np.ndarray,
    rules: AccountRules,
    *,
    risk_per_trade_pct: float,
    n_paths: int = 5000,
    seed: int = 0,
    holds_overnight: bool = False,
    trades_news: bool = False,
) -> dict[str, object]:
    if holds_overnight and not rules.overnight_allowed:
        return {
            "compatible": False,
            "reason": "strategy holds overnight; plan forbids it",
            "rules": asdict(rules),
        }
    if trades_news and not rules.news_trading_allowed:
        return {
            "compatible": False,
            "reason": "strategy trades news; plan forbids it",
            "rules": asdict(rules),
        }
    if len(daily_r) < 20:
        return {
            "compatible": None,
            "reason": "fewer than 20 days of evidence",
            "rules": asdict(rules),
        }
    rng = np.random.Generator(np.random.PCG64(seed))
    horizon = rules.max_days or 60
    block = max(1, round(len(daily_r) ** (1 / 3)))
    passed = breached = 0
    days_to_pass: list[int] = []
    for _ in range(n_paths):
        starts = rng.integers(0, len(daily_r), size=horizon // block + 1)
        path = np.concatenate(
            [np.take(daily_r, range(s, s + block), mode="wrap") for s in starts]
        )[:horizon]
        pnl_pct = path * risk_per_trade_pct
        equity = 100.0 + np.cumsum(pnl_pct)
        peak = np.maximum.accumulate(np.r_[100.0, equity])[1:]
        base = peak if rules.trailing_drawdown else np.full(len(equity), 100.0)
        floor = base - rules.max_total_loss_pct
        outcome = None
        for d in range(horizon):
            if pnl_pct[d] <= -rules.max_daily_loss_pct or equity[d] <= floor[d]:
                outcome = "breach"
                break
            profit = equity[d] - 100.0
            if profit >= rules.profit_target_pct and d + 1 >= rules.min_trading_days:
                if rules.consistency_max_day_share is not None:
                    best = float(pnl_pct[: d + 1].max())
                    if profit > 0 and best / profit > rules.consistency_max_day_share:
                        continue
                outcome = "pass"
                days_to_pass.append(d + 1)
                break
        passed += outcome == "pass"
        breached += outcome == "breach"
    return {
        "compatible": True,
        "p_pass": round(passed / n_paths, 4),
        "p_breach": round(breached / n_paths, 4),
        "p_unresolved": round(1 - (passed + breached) / n_paths, 4),
        "median_days_to_pass": float(np.median(days_to_pass)) if days_to_pass else None,
        "expected_fee_cost_per_pass": (
            round(rules.fee / (passed / n_paths), 2) if passed else None
        ),
        "risk_per_trade_pct": risk_per_trade_pct,
        "block_length_days": block,
        "rules": asdict(rules),
        "note": "Bootstrap of historical daily R; not a forecast. Rules as supplied and verified by the caller.",
    }

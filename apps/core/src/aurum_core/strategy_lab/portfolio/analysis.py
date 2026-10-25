"""Portfolio and capital analysis (directive §23-§24), downstream of
validation.

`analyse` refuses candidates whose research status is not PROMISING or
VALIDATED unless `exploratory=True`, in which case every output carries
an EXPLORATORY banner: diversification statistics over unvalidated
strategies describe noise.

Risk-per-trade scenarios (0.25%-1.0%) are research scenarios, not
recommended live risk. Strategy-level diversification is not assumed to
be portfolio independence: correlation is measured on daily R, and
time-overlap of open positions is reported beside it.
"""

from __future__ import annotations

import json
import math
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np

RISK_SCENARIOS = (0.0025, 0.005, 0.0075, 0.01)
NS_PER_DAY = 86_400 * 1_000_000_000


class PortfolioGovernanceError(RuntimeError):
    pass


@dataclass(frozen=True, slots=True)
class StrategyTrades:
    name: str
    status: str
    entry_ns: np.ndarray
    exit_ns: np.ndarray
    r: np.ndarray


def load_trades(name: str, status: str, artifact: Path) -> StrategyTrades:
    raw = json.loads(artifact.read_text(encoding="utf-8"))
    return StrategyTrades(
        name,
        status,
        np.asarray(raw["entry_ns"], dtype=np.int64),
        np.asarray(raw["exit_ns"], dtype=np.int64),
        np.asarray(raw["r_net"], dtype=np.float64),
    )


def _daily(st: StrategyTrades, days: np.ndarray) -> np.ndarray:
    out = np.zeros(len(days))
    pos = {int(d): i for i, d in enumerate(days)}
    for e, r in zip((st.exit_ns // NS_PER_DAY).tolist(), st.r.tolist(), strict=True):
        if e in pos:
            out[pos[e]] += r
    return out


def equity_path(daily_r: np.ndarray, risk: float) -> dict[str, float]:
    """Fixed-fractional compounding: each R is `risk` of current equity."""
    equity = np.cumprod(1.0 + risk * daily_r)
    peak = np.maximum.accumulate(np.r_[1.0, equity])
    dd = 1.0 - np.r_[1.0, equity] / peak
    years = max(len(daily_r) / 252.0, 1e-9)
    final = float(equity[-1]) if len(equity) else 1.0
    return {
        "final_equity_multiple": round(final, 4),
        "max_drawdown_pct": round(100 * float(dd.max()), 3),
        "worst_day_pct": (
            round(100 * float((risk * daily_r).min()), 3) if len(daily_r) else 0.0
        ),
        "annualised_return_pct": (
            round(100 * (final ** (1 / years) - 1), 3) if final > 0 else -100.0
        ),
    }


def analyse(
    strategies: list[StrategyTrades], *, exploratory: bool = False
) -> dict[str, Any]:
    weak = [s.name for s in strategies if s.status not in ("PROMISING", "VALIDATED")]
    if weak and not exploratory:
        raise PortfolioGovernanceError(
            f"portfolio analysis is downstream of validation; not PROMISING/VALIDATED: {weak}. "
            "Pass exploratory=True to compute it anyway, labelled EXPLORATORY."
        )
    first = min(int(s.entry_ns.min()) for s in strategies if len(s.r)) // NS_PER_DAY
    last = max(int(s.exit_ns.max()) for s in strategies if len(s.r)) // NS_PER_DAY
    days = np.arange(first, last + 1)
    days = days[((days + 3) % 7) < 5]
    daily = np.column_stack([_daily(s, days) for s in strategies])
    names = [s.name for s in strategies]
    with np.errstate(invalid="ignore", divide="ignore"):
        corr = np.corrcoef(daily.T) if daily.shape[1] > 1 else np.ones((1, 1))
    overlap: dict[str, float] = {}
    for i, a in enumerate(strategies):
        for j in range(i + 1, len(strategies)):
            b = strategies[j]
            total = float((a.exit_ns - a.entry_ns).sum())
            shared = 0.0
            for s0, e0 in zip(a.entry_ns.tolist(), a.exit_ns.tolist(), strict=True):
                lo = np.maximum(b.entry_ns, s0)
                hi = np.minimum(b.exit_ns, e0)
                shared += float(np.clip(hi - lo, 0, None).sum())
            overlap[f"{a.name}|{b.name}"] = (
                round(shared / total, 4) if total > 0 else 0.0
            )
    combined = daily.sum(axis=1)
    contribution = {n: float(daily[:, k].sum()) for k, n in enumerate(names)}
    total_r = float(combined.sum())
    return {
        "banner": (
            "EXPLORATORY — includes unvalidated strategies"
            if weak
            else "validated candidates only"
        ),
        "strategies": names,
        "days": len(days),
        "daily_r_correlation": {
            f"{names[i]}|{names[j]}": (
                None if math.isnan(corr[i, j]) else round(float(corr[i, j]), 4)
            )
            for i in range(len(names))
            for j in range(i + 1, len(names))
        },
        "position_time_overlap": overlap,
        "contribution_r": contribution,
        "concentration_max_share": (
            round(
                max(abs(v) for v in contribution.values()) / max(abs(total_r), 1e-9), 4
            )
            if contribution
            else None
        ),
        "combined_total_r": total_r,
        "risk_scenarios": {
            f"{100 * r:g}%": equity_path(combined, r) for r in RISK_SCENARIOS
        },
        "note": "Risk scenarios are research scenarios, not recommended live risk.",
    }

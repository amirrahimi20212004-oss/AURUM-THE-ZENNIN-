"""Two-leg spread simulator for QUANT-02 (NQ/ES, gold/silver).

Correlation is not a strategy. This tests whether a *tradeable* spread
mean-reverts after costs on both legs:

* hedge ratio beta_t = rolling OLS slope of log A on log B over the
  `lookback` bars ending at t (data <= t only), frozen at entry;
* spread_t = log A_t - alpha_t - beta_t log B_t (the window's own
  regression residual); z_t = spread_t / the window's residual
  standard deviation;
* decisions at bar closes, executions at the **next bar's open on both
  legs** (market orders, so there is no intrabar ordering ambiguity —
  conservative and optimistic bounds coincide);
* P&L per unit of A notional: s x [(A_x/A_e - 1) - beta (B_x/B_e - 1)],
  less both legs' half-spread, slippage and commission at entry and exit;
* R = P&L / (stop_z - entry_z) x spread standard deviation at entry, so
  "-1R" means the spread moved against the trade by the stop distance.

Bars are aligned on identical open times; a bar missing on either leg
is simply not tradeable (never forward-filled).
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

from aurum_core.strategy_lab.data.bars import BarSeries, FloatArray
from aurum_core.strategy_lab.engine.orders import CostModel
from aurum_core.strategy_lab.engine.simulator import SimulationResult, Trade


@dataclass(frozen=True, slots=True)
class PairsParams:
    lookback: int = 500
    """Regression window; the z-score is the residual over its in-window
    standard deviation."""
    entry_z: float = 2.0
    exit_z: float = 0.5
    stop_z: float = 4.0
    max_hold_bars: int = 288


def rolling_regression(
    y: FloatArray, x: FloatArray, window: int
) -> tuple[FloatArray, FloatArray, FloatArray]:
    """OLS of y on x (with intercept) over the `window` bars ending at
    each t: returns (alpha_t, beta_t, residual standard deviation_t),
    NaN until the window is 90% populated. Uses data <= t only."""
    ok = np.isfinite(y) & np.isfinite(x)
    ys, xs = np.where(ok, y, 0.0), np.where(ok, x, 0.0)

    def roll(a: np.ndarray) -> np.ndarray:
        c = np.cumsum(a)
        c[window:] = c[window:] - c[:-window].copy()
        return c

    n = roll(ok.astype(np.float64))
    sx, sy = roll(xs), roll(ys)
    sxx, syy, sxy = roll(xs * xs), roll(ys * ys), roll(xs * ys)
    with np.errstate(invalid="ignore", divide="ignore"):
        mx, my = sx / n, sy / n
        var_x = sxx / n - mx * mx
        var_y = syy / n - my * my
        cov = sxy / n - mx * my
        beta = cov / var_x
        alpha = my - beta * mx
        resid_var = np.maximum(var_y - beta * cov, 0.0)
    valid = (n >= window * 0.9) & (var_x > 0)
    nan = np.full(len(y), np.nan)
    return (
        np.where(valid, alpha, nan),
        np.where(valid, beta, nan),
        np.where(valid, np.sqrt(resid_var), nan),
    )


def align(a: BarSeries, b: BarSeries) -> tuple[np.ndarray, np.ndarray]:
    """Indices into a and b of bars sharing an open time."""
    common, ia, ib = np.intersect1d(a.open_ns, b.open_ns, return_indices=True)
    del common
    return ia, ib


def simulate_pairs(
    a: BarSeries,
    b: BarSeries,
    p: PairsParams,
    cost_a: CostModel,
    cost_b: CostModel,
    *,
    decision_start_ns: int,
    end_ns: int,
    forced_entries: dict[int, int] | None = None,
) -> tuple[SimulationResult, FloatArray]:
    """Returns the simulation and the z-score series (aligned bars).
    `forced_entries` ({aligned bar index: direction}) replaces the
    z-threshold entry rule — used by the random-entry control, which
    keeps every exit rule identical."""
    ia, ib = align(a, b)
    ao, ac = a.open[ia], a.close[ia]
    bo, bc = b.open[ib], b.close[ib]
    t = a.open_ns[ia]
    la, lb = np.log(ac), np.log(bc)
    # The spread is the regression residual with the window's own
    # intercept: without it, a moving beta leaks (1 - beta_t) x log A —
    # the price *level* — into the spread and swamps any reversion.
    alpha, beta, sd = rolling_regression(la, lb, p.lookback)
    spread = la - alpha - beta * lb
    with np.errstate(invalid="ignore", divide="ignore"):
        z = spread / sd
    z[~np.isfinite(z)] = np.nan

    result = SimulationResult(
        cost_model=f"{cost_a.name}+{cost_b.name}",
        exit_policy=f"pairs z{p.entry_z}/{p.exit_z}/{p.stop_z} H{p.max_hold_bars}",
        frictionless=cost_a.is_frictionless and cost_b.is_frictionless,
    )

    def leg_cost(cost: CostModel, price: float) -> float:
        per_side = 0.5 * cost.spread + cost.slippage_per_side + cost.commission_per_side
        return per_side * cost.multiplier / price

    n = len(t)
    i = 0
    start = int(np.searchsorted(t, decision_start_ns, side="left"))
    stop_index = int(np.searchsorted(t, end_ns, side="left"))
    i = max(start, 1)
    while i < min(n, stop_index) - 1:
        zi = z[i]
        if forced_entries is not None:
            if i not in forced_entries or not math.isfinite(zi):
                i += 1
                continue
            s = forced_entries[i]
        else:
            if not math.isfinite(zi) or abs(zi) < p.entry_z:
                i += 1
                continue
            s = -1 if zi > 0 else 1  # z high: short the spread
        result.n_signals += 1
        f = i + 1
        bi = float(beta[i])
        risk = (p.stop_z - p.entry_z) * float(sd[i])
        if not (risk > 0 and math.isfinite(bi)):
            result.n_rejected_geometry += 1
            i += 1
            continue
        ea, eb = float(ao[f]), float(bo[f])
        exit_k = None
        reason = "data_ended"
        for k in range(f, min(n, stop_index)):
            zk = z[k]
            if k - f >= p.max_hold_bars:
                exit_k, reason = k, "time"
                break
            if math.isfinite(zk) and abs(zk) <= p.exit_z:
                exit_k, reason = k + 1, "signal_exit"
                break
            if math.isfinite(zk) and s * zk <= -p.stop_z:
                exit_k, reason = k + 1, "stop"
                break
        if exit_k is None or exit_k >= min(n, stop_index):
            result.n_data_ended += 1
            break
        xa, xb = float(ao[exit_k]), float(bo[exit_k])
        gross = s * ((xa / ea - 1.0) - bi * (xb / eb - 1.0))
        costs = (
            leg_cost(cost_a, ea)
            + leg_cost(cost_a, xa)
            + abs(bi) * (leg_cost(cost_b, eb) + leg_cost(cost_b, xb))
        )
        r_gross = gross / risk
        r_net = (gross - costs) / risk
        result.trades.append(
            Trade(
                signal_number=len(result.trades),
                decision_index=int(ia[i]),
                direction=s,
                tag="pairs",
                fill_index=int(ia[f]),
                entry_ns=int(t[f]),
                entry_price=float(spread[i]),
                initial_stop=float("nan"),
                risk=risk,
                exit_index=int(ia[exit_k]),
                exit_ns=int(t[exit_k]),
                exit_price=float("nan"),
                exit_reason=reason,
                r_net=r_net,
                r_optimistic=r_net,
                r_gross=r_gross,
                ambiguous=False,
                holding_bars=exit_k - f,
                mae_r=float("nan"),
                mfe_r=float("nan"),
            )
        )
        i = exit_k
    return result, z

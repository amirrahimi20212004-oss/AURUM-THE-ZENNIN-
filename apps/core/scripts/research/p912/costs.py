"""P912 cost accounting — one convention, stated once.

Units
-----
* bp of PRICE: 1 bp = price x 1e-4 in price points. P911's scenarios are
  quoted this way (round-trip spread "rt_bp", stop slippage "stop_bp").
* For a CFD position, notional = price x contract size x lots, so a cost
  of k bp of price equals k bp of NOTIONAL as well (same ratio). The two
  only differ if a cost is charged per lot rather than per price, e.g. a
  fixed commission -- converted explicitly below.
* Money: cost_ccy = points x point_value x lots (FTMO US500.cash and
  US100.cash: contract size 1, point value 1 account-currency unit per
  lot, P910 symbol table), converted to account currency at `fx`.
* R: the trade's initial monetary risk = |entry fill - stop| x point
  value x lots. Cost in R = cost_ccy / risk_ccy; lots cancel, so cost in
  R = cost_points / stop_points for price-type costs.
* % of initial risk = 100 x cost in R.

A round trip pays ONE spread (half on entry, half on exit), never two;
commission is counted once per round trip as published; slippage is
measured against the executable side (ask for buys, bid for sells), so
it never includes the spread.
"""

from __future__ import annotations

from dataclasses import dataclass


def bp_to_points(bp: float, price: float) -> float:
    return bp * 1e-4 * price


def points_to_bp(points: float, price: float) -> float:
    return points / price * 1e4


def points_to_r(points: float, stop_points: float) -> float:
    if stop_points <= 0:
        raise ValueError("stop distance must be positive")
    return points / stop_points


@dataclass(frozen=True)
class Fill:
    """One executed demo fill as recorded from the terminal."""
    side: str                 # "buy" or "sell"
    price: float              # actual fill price
    bid: float | None         # quote at the order time (None = UNKNOWN)
    ask: float | None
    intended: float | None    # executable price expected at submission


def spread_points(f: Fill) -> float | None:
    if f.bid is None or f.ask is None:
        return None
    if f.ask < f.bid:
        raise ValueError("ask below bid")
    return f.ask - f.bid


def slippage_points(f: Fill) -> float | None:
    """Adverse slippage vs the executable side quoted at submission
    (positive = worse). Never includes the spread."""
    ref = f.intended
    if ref is None:
        if f.bid is None or f.ask is None:
            return None
        ref = f.ask if f.side == "buy" else f.bid
    return (f.price - ref) if f.side == "buy" else (ref - f.price)


@dataclass(frozen=True)
class RoundTrip:
    entry: Fill
    exit: Fill
    lots: float
    point_value: float        # account ccy per point per lot (pre-fx)
    fx: float                 # instrument ccy -> account ccy
    commission_ccy: float     # as charged for the round trip, account ccy
    stop_points: float        # |intended entry - stop| at submission
    stop_exit: bool = False   # exit was a stop fill


def breakdown(rt: RoundTrip) -> dict:
    """Separate cost components; any UNKNOWN component makes the total
    UNKNOWN (never zero)."""
    se, sx = spread_points(rt.entry), spread_points(rt.exit)
    le, lx = slippage_points(rt.entry), slippage_points(rt.exit)
    half = None if se is None or sx is None else se / 2 + sx / 2
    unit = rt.point_value * rt.lots * rt.fx
    out = {
        "spread_points": half,
        "entry_slippage_points": le,
        "exit_slippage_points": None if rt.stop_exit else lx,
        "stop_slippage_points": lx if rt.stop_exit else 0.0,
        "commission_ccy": rt.commission_ccy,
    }
    parts = [half, le, lx]
    if any(p is None for p in parts):
        out.update(total_points=None, total_ccy=None, total_bp=None, total_r=None,
                   status="UNKNOWN")
        return out
    pts = half + le + lx
    ccy = pts * unit + rt.commission_ccy
    mid = (rt.entry.bid + rt.entry.ask) / 2
    out.update(total_points=pts + (rt.commission_ccy / unit if unit else 0.0),
               total_ccy=ccy,
               total_bp=points_to_bp(pts + (rt.commission_ccy / unit if unit else 0.0), mid),
               total_r=ccy / (rt.stop_points * unit), status="MEASURED")
    return out

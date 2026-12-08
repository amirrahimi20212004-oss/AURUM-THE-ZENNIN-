"""Execution simulation and clock-gated outcome evaluation (M-R1).

Overnight trade, decided at T = RTH close + 2 s (16:00:02 ET):
  entry  = close of the 16:00 ET bar (completes 16:01:00, i.e. after the order's arrival) +/- (1 tick + half spread)
  exit   = open of the next RTH session's 09:30 bar -/+ (1 tick + half spread)   [market-on-open style]
  fee    = $4.50 RT ($5.50 stress, +1 extra tick per fill)
  roll   = entry and exit bars must share an instrument_id, otherwise the trade is void
Assumptions that cannot be validated from 1-min bars (no bid/ask, no queue, no auction imbalance) are listed in
EXECUTION_ASSUMPTIONS and copied into every evaluation record.
"""
from __future__ import annotations

import math

from scipy import stats

from pit_store import NS, FutureAccessError, StoreView

EXECUTION_ASSUMPTIONS = [
    "fills at 1-min bar prices with a modelled spread (bars have no bid/ask)",
    "entry at the 16:00 bar close: assumes post-RTH liquidity comparable to RTH (unvalidated)",
    "exit at the 09:30 opening print: assumes the opening auction fills a 1-lot at the open +/- costs (unvalidated)",
    "spread from Stage A RTH decision-time measurements; overnight/opening spreads may be wider (unvalidated)",
    "no stop: overnight gap risk is carried in full",
]


class OutcomeNotYetAvailable(PermissionError):
    pass


def exit_time(next_t0: int) -> int:
    return next_t0 + 60 * NS + NS            # 09:30 bar becomes available at 09:31:01


def simulate(v: StoreView, decision: dict) -> dict:
    """Fill a decision using bars available at v.as_of only. Raises if the outcome is not yet observable."""
    t0 = decision["session_t0"]
    nxt = decision["next_t0"]
    if v.as_of < exit_time(nxt):
        raise OutcomeNotYetAvailable("exit bar not yet available")
    try:
        ie = v.bar_index(t0 + 390 * 60 * NS)
        ix = v.bar_index(nxt)
        ic = v.bar_index(t0 + 389 * 60 * NS)
    except FutureAccessError as e:
        raise OutcomeNotYetAvailable(str(e))
    b = v.bars
    if ie < 0 or ix < 0 or ic < 0:
        return dict(status="NO_BARS")
    if b.instrument_id[ie] != b.instrument_id[ix]:
        return dict(status="VOID_ROLL")
    c = decision["forecast"]["cost"]
    cs = decision["forecast"].get("cost_stress", c)
    raw_entry, raw_exit, ref_close = float(b.close[ie]), float(b.open[ix]), float(b.close[ic])
    out = dict(status="OK", entry_bar_close=raw_entry, exit_bar_open=raw_exit, rth_close=ref_close,
               realized_logret_rth_close_to_open=math.log(raw_exit / ref_close))
    for name, cc in (("base", c), ("stress", cs)):
        res = {}
        for dname, dr in (("long", 1), ("short", -1)):
            e = raw_entry + dr * (cc["half_spread_pts"] + cc["slippage_pts_per_fill"])
            x = raw_exit - dr * (cc["half_spread_pts"] + cc["slippage_pts_per_fill"])
            gross = dr * (raw_exit - raw_entry)
            res[dname] = dict(entry=e, exit=x, gross_pts=gross, net_pts=dr * (x - e) - cc["fee_pts"])
        out[name] = res
    return out


def evaluate(v: StoreView, decision: dict) -> dict:
    fill = simulate(v, decision)
    fc = decision["forecast"]
    rec = dict(decision_id=decision["record_hash"], session=decision["session"], fill=fill,
               execution_assumptions=EXECUTION_ASSUMPTIONS)
    if fill["status"] != "OK" or fc.get("status") != "OK":
        rec["scores"] = None
        return rec
    r = fill["realized_logret_rth_close_to_open"]
    mu, sd = fc["mu_logret"], fc["sd_logret"]
    rec["scores"] = dict(z=(r - mu) / sd, pit=float(stats.norm.cdf(r, mu, sd)),
                         inside_90=bool(fc["q05"] <= r <= fc["q95"]),
                         log_score_normal=float(stats.norm.logpdf(r, mu, sd)),
                         brier_p_up=float((fc["p_up"] - (1.0 if r > 0 else 0.0)) ** 2),
                         realized_up=bool(r > 0))
    dirn = decision["decision"]["direction"]
    side = "long" if dirn > 0 else "short"
    rec["pnl"] = dict(action=decision["decision"]["action"],
                      net_pts_base=fill["base"][side]["net_pts"] if dirn else 0.0,
                      net_pts_stress=fill["stress"][side]["net_pts"] if dirn else 0.0,
                      gross_pts=fill["base"][side]["gross_pts"] if dirn else 0.0,
                      usd_base_NQ=(fill["base"][side]["net_pts"] * 20.0) if dirn else 0.0,
                      usd_base_MNQ=(fill["base"][side]["net_pts"] * 2.0) if dirn else 0.0,
                      counterfactual_long_net_pts=fill["base"]["long"]["net_pts"],
                      counterfactual_short_net_pts=fill["base"]["short"]["net_pts"])
    return rec

"""P823 Q0, Q1 — the execution leakage identity.

MAKING Q0 A TEST RATHER THAN A TAUTOLOGY
----------------------------------------
Write the obvious decomposition and it closes for free:

    net = (real_exit - real_entry)*dir/stop - spread
    gross = (ideal_exit - ideal_entry)*dir/stop
    entry_slip = (real_entry - ideal_entry)*dir/stop
    exit_slip  = (ideal_exit - real_exit)*dir/stop

    gross - entry_slip - exit_slip - spread == net

The ideal prices cancel algebraically, so the residual is zero no
matter what the tape says. Reporting that as "the identity closes"
would be theatre; P822 got a real test out of its chain only because
the links were measured on different populations.

So the identity that is actually tested here is the one between
ASSUMED and MEASURED cost. P822 priced execution with two constants:
a spread of 0.01513 R and a stop gap of 0.01013 R, the second scaled
from a single 0.0152 R figure at a one-times stop. P823 replaces both
with per-trade measurements from the one-second tape and asks whether
the assumed total was right, and if not, which term was wrong and by
how much. That difference is a number the tape can refute.

The decomposition also carries three terms P822's accounting had no
row for at all, which is why the two totals need not agree:

  target overrun   a CREDIT, not a cost. A target is a resting limit
                   order; it fills at its level or not at all, and the
                   second where it is touched often trades through it.
                   Every cost-only accounting silently drops this.
  missed fill      a limit entry that never filled. Its outcome is
                   zero, and it belongs in the denominator: dropping
                   unfilled attempts is how passive entry is made to
                   look free.
  opportunity      what the declined sessions did, measured rather
                   than assumed to be zero.
"""

from __future__ import annotations

from math import sqrt

# What P822 charged per trade, for the comparison this module exists
# to make. Both are in R at a 1.5x-range stop.
P822_SPREAD_R = 0.01513
P822_STOP_GAP_R = 0.01013
P822_TOTAL_R = P822_SPREAD_R + P822_STOP_GAP_R

COMPONENTS = ("spread", "entry_slip", "stop_slip", "target_credit",
              "missed_fill", "delay")


def r_of(px_from: float, px_to: float, direction: int,
         stop_px: float) -> float:
    """Price difference in R, signed so that positive favours the trade."""
    return (px_to - px_from) * direction / stop_px


def delay_gap(ideal_net: float, real_net: float, named: dict) -> dict:
    """The across-policy comparison, where the residual means something.

    The within-trade identity above closes algebraically, so its zero
    residual tests the arithmetic and nothing else. The economics live
    in a different comparison: the idealised policy P822 modelled,
    against the realised policy at a given latency. Entering a second
    late does not merely cost the fill difference -- it puts the stop
    and the target around a DIFFERENT price, so the trade takes a
    different route through the session and can resolve the other way
    entirely. That path effect is what the named per-order terms
    cannot reach, and it is reported here rather than absorbed.
    """
    explained = sum(named.values())
    gap = ideal_net - real_net
    return {"ideal_net": ideal_net, "real_net": real_net, "gap": gap,
            "named": named, "explained": explained,
            "path_effect": gap - explained,
            "share_explained": (explained / gap) if gap else None}


def decompose(*, ideal_entry: float, real_entry: float,
              ideal_exit: float, real_exit: float, direction: int,
              stop_px: float, spread_px: float | None) -> dict:
    """One trade, taken apart. All terms are costs except the credit."""
    gross = r_of(ideal_entry, ideal_exit, direction, stop_px)
    net_px = r_of(real_entry, real_exit, direction, stop_px)
    sp = 0.0 if spread_px is None else spread_px / stop_px
    # Both slips are signed as COSTS: positive means execution took
    # money. Entry costs when the fill is worse than the level; exit
    # costs when the fill is worse than the barrier.
    entry_slip = r_of(ideal_entry, real_entry, direction, stop_px)
    exit_slip = r_of(real_exit, ideal_exit, direction, stop_px)
    return {
        "gross": gross,
        "entry_slip": entry_slip,
        "exit_slip": exit_slip,
        "spread": sp,
        "spread_measurable": spread_px is not None,
        "net": net_px - sp,
        "residual": (net_px - sp) - (gross - entry_slip - exit_slip - sp),
    }


def mean_t(v) -> dict:
    n = len(v)
    if n < 2:
        return {"n": n, "mean": None, "t": None}
    m = sum(v) / n
    sd = sqrt(sum((x - m) ** 2 for x in v) / (n - 1))
    se = sd / sqrt(n)
    return {"n": n, "mean": m, "sd": sd, "se": se,
            "t": (m / se) if se > 0 else None, "total": m * n}


def quantiles(v, qs=(0.01, 0.05, 0.25, 0.50, 0.75, 0.95, 0.99)) -> dict:
    """Distributions, because Q2 and Q3 asked for them and not averages."""
    if not v:
        return {}
    s = sorted(v)
    n = len(s)
    out = {f"p{int(q*100):02d}": s[min(n - 1, int(q * n))] for q in qs}
    out["min"], out["max"] = s[0], s[-1]
    out["mean"] = sum(s) / n
    out["n"] = n
    return out


def versus_p822(measured: dict) -> dict:
    """The comparison that makes Q0 falsifiable.

    `measured` carries the per-trade means of the measured components.
    The verdict is whether P822's two constants were too generous or
    too harsh, and which one carried the error.
    """
    m_spread = measured.get("spread", 0.0)
    m_stop = measured.get("stop_slip", 0.0)
    m_total = m_spread + m_stop
    return {
        "assumed": {"spread": P822_SPREAD_R, "stop_gap": P822_STOP_GAP_R,
                    "total": P822_TOTAL_R},
        "measured": {"spread": m_spread, "stop_slip": m_stop,
                     "total": m_total},
        "error": {"spread": m_spread - P822_SPREAD_R,
                  "stop_gap": m_stop - P822_STOP_GAP_R,
                  "total": m_total - P822_TOTAL_R},
        "measured_share_of_assumed":
            (m_total / P822_TOTAL_R) if P822_TOTAL_R else None,
        "verdict":
            "P822 OVERSTATED execution cost" if m_total < P822_TOTAL_R
            else "P822 UNDERSTATED execution cost",
    }

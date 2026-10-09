"""P912 Phase 2 — the exact break-even cost of P911's H1, by re-simulation.

P911 reported "break-even ~2.4 x the base scenario", computed as
gross/(gross - base) under the assumption that cost in R scales linearly.
That is a multiple of a TWO-part scenario (1.0 bp round-trip spread +
0.5 bp stop slippage), not "2.4 bp of round trip". Here every H1 trade
is re-simulated with P911's unchanged rules and execution model while
the round-trip cost is varied, and the pooled mean is solved for zero
by bisection, under two slippage conventions:
    A  stop slippage = 0           (cost = spread only)
    B  stop slippage = rt_bp / 2   (P911's base ratio, 0.5 : 1.0)
Also reports the bp -> R conversion factor per trade.
Writes docs/evidence/p912/breakeven.json.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve()
sys.path.insert(0, str(HERE.parents[1] / "p911"))
import rules as RL  # noqa: E402, N812
import run as RUN  # noqa: E402, N812
import sim as S  # noqa: E402, N812

OUT = HERE.parents[5] / "docs" / "evidence" / "p912" / "breakeven.json"
OUT_REPAIRED = OUT.with_name("breakeven_repaired.json")
REPAIRED = "--repaired" in sys.argv     # 01-preregistration B: sessions with no filled minute


def trades_for(period):
    out = []
    for pair in RUN.PRIMARY:
        ss = RUN.load(pair, period)
        if REPAIRED:
            ss = [s for s in ss if s.filled == 0]
        for s in ss:
            t = RL.open_drift(s)
            if t is not None:
                out.append((s, t))
    return out


def mean_r(tr, rt_bp, slip_ratio):
    tot = 0.0
    for s, t in tr:
        p = s.o[t.entry_bar]
        half = rt_bp * 1e-4 * p / 2
        slip = slip_ratio * rt_bp * 1e-4 * p
        tot += S.resolve(s, t, half, slip)["r"]
    return tot / len(tr)


def solve(tr, slip_ratio, lo=0.0, hi=20.0):
    if mean_r(tr, lo, slip_ratio) <= 0:
        return 0.0
    for _ in range(40):
        mid = (lo + hi) / 2
        if mean_r(tr, mid, slip_ratio) > 0:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def main():
    sets = {p: trades_for(p) for p in ("discovery", "validation", "holdout")}
    sets["disc_val"] = sets["discovery"] + sets["validation"]
    sets["all"] = sets["disc_val"] + sets["holdout"]
    out = {}
    for name in ("disc_val", "holdout", "all"):
        tr = sets[name]
        f = [1e-4 * s.o[t.entry_bar] / t.stop_dist for s, t in tr]   # R per bp of price
        f.sort()
        out[name] = {
            "n": len(tr),
            "R_per_bp_mean": sum(f) / len(f), "R_per_bp_median": f[len(f) // 2],
            "R_per_bp_p10_p90": [f[len(f) // 10], f[9 * len(f) // 10]],
            "gross_mean_R": mean_r(tr, 0.0, 0.0),
            "base_mean_R_check": mean_r(tr, 1.0, 0.5),
            "breakeven_rt_bp_spread_only": solve(tr, 0.0),
            "breakeven_rt_bp_with_half_stop_slip": solve(tr, 0.5),
        }
        print(name, {k: (round(v, 4) if isinstance(v, float) else v) for k, v in out[name].items()}, flush=True)
    out["p911_linear_multiple_all_periods"] = 2.366
    out["sessions"] = "repaired (filled == 0)" if REPAIRED else "P911 as committed"
    if REPAIRED:
        out["BE_frozen_rule_bp"] = out["disc_val"]["breakeven_rt_bp_with_half_stop_slip"]
    (OUT_REPAIRED if REPAIRED else OUT).write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()

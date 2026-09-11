"""M84 Phase 5 — execution audit. Assume perfect prediction; inject M77 costs.

Every input is a MEASURED number from M76/M77/M83, never a vendor figure or a
theoretical spread. The question answered is: how good would a signal have to
be to merely break even -- not to be profitable, to break even.
"""

import pathlib
import sys

# the M83 scripts hold the shared statistical primitives and the workdir
# resolution; importing them keeps one definition of `spearman` rather than
# a second copy that could silently diverge from the one that produced M83.
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "m83"))
import json
import math

from lib import SC as _SC

SC = _SC

# ---- measured inputs -------------------------------------------------------
FRICTION = 0.25  # CONFIGURED, NOT MEASURED: spread 0.15 + 2 x slippage 0.05.
# DOC-11 section 5/11 gives CostModel no defaults and defers the real magnitudes
# to B-03 (no bid/ask series exists). What M77 measured is stop OVERSHOOT, an
# intra-bar path property -- not broker friction. See M85 Phase 5.
WIN_R = 1.750  # M77: realised payoff on winners (designed 2.0)
LOSS_R = 1.193  # M77: realised payoff on losers (designed 1.0) -- overshoot tax
ATR_MEDIAN = 1.0629  # M83: median ATR over the clean corpus
E_Z_DECILE = 1.7549  # E[z | z above the 90th percentile of a standard normal]
OBSERVED_WIN_RATE = 0.292  # M76: Trend Pullback
OBSERVED_EXPECTANCY_R = -0.335  # M76: Trend Pullback, CI wholly below zero

# sd of the ATR-normalised forward outcome, by horizon (EDC-01 Phase 1, n=243,690)
SD_Y = {1: 0.7627, 3: 1.3381, 6: 1.9412, 12: 2.8428, 24: 4.2437, 72: 7.7663}
# best contamination-free IC actually measured (M81 h=1/h=72, M83 h=3/h=12)
OBSERVED_IC = {1: 0.0093, 3: 0.0136, 6: None, 12: 0.0112, 24: None, 72: 0.0080}

out = {
    "inputs": {
        "friction": FRICTION,
        "win_R": WIN_R,
        "loss_R": LOSS_R,
        "atr_median": ATR_MEDIAN,
        "e_z_decile": E_Z_DECILE,
    }
}

# ---- required win rate -----------------------------------------------------
be_win = LOSS_R / (WIN_R + LOSS_R)
be_win_designed = 1.0 / (2.0 + 1.0)
out["win_rate"] = {
    "break_even_realised": be_win,
    "break_even_designed": be_win_designed,
    "observed": OBSERVED_WIN_RATE,
    "gap_pp": 100 * (be_win - OBSERVED_WIN_RATE),
}
print("=== REQUIRED WIN RATE ===")
print(f"  designed payoff 2.0:1.0  -> break-even {100*be_win_designed:.2f}%")
print(f"  realised payoff {WIN_R}:{LOSS_R} -> break-even {100*be_win:.2f}%")
print(f"  observed (Trend Pullback)         {100*OBSERVED_WIN_RATE:.2f}%")
print(
    f"  shortfall                         {100*(be_win-OBSERVED_WIN_RATE):.2f} percentage points"
)

# ---- required expectancy ---------------------------------------------------
out["expectancy"] = {
    "break_even_R": 0.0,
    "observed_R": OBSERVED_EXPECTANCY_R,
    "improvement_required_R": -OBSERVED_EXPECTANCY_R,
}
print("\n=== REQUIRED EXPECTANCY ===")
print("  break-even                         +0.000R (by definition)")
print(f"  observed                           {OBSERVED_EXPECTANCY_R:+.3f}R")
print(f"  improvement required               {-OBSERVED_EXPECTANCY_R:+.3f}R per trade")

# ---- required IC -----------------------------------------------------------
# Trading the extreme decile of a signal with rank-IC r yields, per observation:
#   E[move] = r x sd(y) x E[z | decile] x ATR_median   (price units)
# Break-even sets E[move] = FRICTION.
print("\n=== REQUIRED IC (decile trading, break-even only) ===")
print(
    f"  {'h':>3} {'minutes':>8} {'sd(y)':>8} {'req IC':>9} {'observed':>9} {'shortfall':>10}"
)
ic_rows = {}
for h, sd in SD_Y.items():
    req = FRICTION / (sd * E_Z_DECILE * ATR_MEDIAN)
    obs = OBSERVED_IC[h]
    ratio = (req / obs) if obs else None
    ic_rows[h] = {
        "minutes": h * 5,
        "sd_y": sd,
        "required_ic": req,
        "observed_ic": obs,
        "shortfall_x": ratio,
    }
    print(
        f"  {h:>3} {h*5:>8} {sd:>8.4f} {req:>9.5f} "
        f"{(f'{obs:.5f}' if obs else 'n/a'):>9} "
        f"{(f'{ratio:.1f}x' if ratio else 'n/a'):>10}"
    )
out["required_ic"] = ic_rows

# ---- how many standard errors away is break-even? --------------------------
# SE of a rank correlation at sample size n is ~1/sqrt(n).
print("\n=== DISTANCE TO BREAK-EVEN, IN STANDARD ERRORS ===")
N = 243676
se = 1 / math.sqrt(N)
print(f"  n = {N:,}  ->  SE(IC) ~ {se:.5f}")
sigma_rows = {}
for h in (1, 3, 12, 72):
    obs, req = OBSERVED_IC[h], ic_rows[h]["required_ic"]
    sig = (req - obs) / se
    sigma_rows[h] = sig
    print(
        f"  h={h:>2} ({h*5:>3}min): observed {obs:.5f}, required {req:.5f} "
        f"-> {sig:.1f} standard errors away"
    )
out["sigma_to_break_even"] = sigma_rows

# ---- variance explained ----------------------------------------------------
print("\n=== VARIANCE EXPLAINED ===")
for h in (1, 3, 12, 72):
    obs, req = OBSERVED_IC[h], ic_rows[h]["required_ic"]
    print(
        f"  h={h:>2}: observed IC^2 = {100*obs**2:.4f}%   "
        f"required IC^2 = {100*req**2:.2f}%   "
        f"ratio {req**2/obs**2:,.0f}x"
    )
out["variance"] = {
    h: {
        "observed_pct": 100 * OBSERVED_IC[h] ** 2,
        "required_pct": 100 * ic_rows[h]["required_ic"] ** 2,
    }
    for h in (1, 3, 12, 72)
}

with open(f"{SC}/m84_execution.json", "w") as fh:
    json.dump(out, fh, indent=1)
print("\nEXECUTION AUDIT COMPLETE")

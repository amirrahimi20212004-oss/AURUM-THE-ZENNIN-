"""M90 Section 7 — what the measured spread does to Aurum's break-even.

M77 measured a realised payoff of +1.750R / -1.193R, giving a break-even win
rate of 40.54%. Those R-multiples are NET of the cost model the backtest
applied, which used a configured round-trip friction of 0.25 price units.

If true friction is higher, every realised R was overstated: the extra cost was
never charged. This recomputes break-even with the shortfall charged, and shows
the sensitivity to the one input that is itself uncertain -- the risk unit.
"""

from __future__ import annotations

import json
import os

WORK = os.environ["WORK"]

WIN_R = 1.750  # M77 realised, net of configured friction
LOSS_R = 1.193  # M77 realised, net of configured friction
OBSERVED_WIN_RATE = 0.292  # M76 Trend Pullback
ASSUMED_FRICTION = 0.25  # DOC-11 CostModel configuration, never measured
ATR_MEDIAN = 1.0629  # M83, clean corpus


def break_even(win_r: float, loss_r: float) -> float:
    return loss_r / (win_r + loss_r)


def main() -> None:
    with open(f"{WORK}/m90_XAUUSD_spread.json") as fh:
        s = json.load(fh)
    measured_med = s["overall"]["median"]
    measured_p95 = s["overall"]["p95"]

    print("=== SECTION 7 — EXECUTION MODEL IMPACT ===\n")
    print(f"  configured round-trip friction : {ASSUMED_FRICTION:.4f}")
    print(f"  MEASURED median spread         : {measured_med:.4f}")
    print(f"  MEASURED p95 spread            : {measured_p95:.4f}")
    print(f"  understatement at the median   : {measured_med/ASSUMED_FRICTION:.2f}x\n")

    base = break_even(WIN_R, LOSS_R)
    print(f"  M77 break-even (as published)  : {100*base:.2f}%")
    print(f"  observed win rate              : {100*OBSERVED_WIN_RATE:.2f}%")
    print(f"  published shortfall            : {100*(base-OBSERVED_WIN_RATE):.2f} pp\n")

    # The risk unit converts a price-unit cost shortfall into R. It is not
    # directly recorded, so it is swept rather than assumed.
    print("  Risk unit is not recorded in M77, so it is swept rather than assumed.")
    print("  Charging the unpaid friction shortfall to every trade:\n")
    print(
        f"  {'risk unit':>12} {'stop (ATR)':>11} | "
        f"{'break-even @ median':>20} {'@ p95':>10} {'shortfall vs 29.2%':>19}"
    )
    rows = {}
    for mult in (0.5, 1.0, 1.5, 2.0, 3.0):
        risk_px = mult * ATR_MEDIAN
        out = {}
        for label, spread in (("median", measured_med), ("p95", measured_p95)):
            gap_px = spread - ASSUMED_FRICTION
            gap_r = gap_px / risk_px
            be = break_even(WIN_R - gap_r, LOSS_R + gap_r)
            out[label] = be
        rows[mult] = {"risk_px": risk_px, **out}
        print(
            f"  {risk_px:>12.4f} {mult:>10.1f}x | {100*out['median']:>19.2f}% "
            f"{100*out['p95']:>9.2f}% {100*(out['median']-OBSERVED_WIN_RATE):>18.2f} pp"
        )

    print("\n  Interpretation: the risk unit only changes HOW MUCH worse it gets.")
    print("  At every plausible stop distance the break-even requirement rises,")
    print("  and it was already above the observed win rate before this correction.")

    # expectancy distortion at the published win rate
    print("\n  Expectancy distortion at the observed 29.2% win rate:")
    for mult in (1.0, 2.0):
        risk_px = mult * ATR_MEDIAN
        gap_r = (measured_med - ASSUMED_FRICTION) / risk_px
        pub = OBSERVED_WIN_RATE * WIN_R - (1 - OBSERVED_WIN_RATE) * LOSS_R
        cor = OBSERVED_WIN_RATE * (WIN_R - gap_r) - (1 - OBSERVED_WIN_RATE) * (
            LOSS_R + gap_r
        )
        print(
            f"    stop={mult:.1f} ATR: published {pub:+.3f}R -> corrected {cor:+.3f}R "
            f"(worse by {pub-cor:.3f}R = {100*(pub-cor)/abs(pub):.1f}%)"
        )

    with open(f"{WORK}/m90_execution_impact.json", "w") as fh:
        json.dump(
            {
                "assumed": ASSUMED_FRICTION,
                "measured_median": measured_med,
                "measured_p95": measured_p95,
                "base_break_even": base,
                "sweep": rows,
            },
            fh,
            indent=1,
        )
    print("\nEXECUTION IMPACT COMPLETE")


if __name__ == "__main__":
    main()

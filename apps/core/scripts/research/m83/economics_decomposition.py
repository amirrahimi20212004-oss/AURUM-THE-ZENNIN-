"""M83 Phase 7 addendum: separate the feature's edge from the session's drift.

The most favourable economic reading in the programme is XAU/USD, New York,
h=12, bottom decile of `distance_from_prev_low`. This script shows how much
of it is the New York session drift that M82 already measured, and how much
the feature itself contributes. Requires `m83_cross.json` (phases_cross.py)
and `m82_sess.json` (the M82 cross-asset session run).
"""

import json

from lib import SC

FRICTION = 0.25  # M77 measured: spread 0.15 + 2 x slippage 0.05, XAU/USD fills

with open(f"{SC}/m83_cross.json") as fh:
    p7 = json.load(fh)["phases"]["7_economics"]
with open(f"{SC}/m82_sess.json") as fh:
    sess = json.load(fh)

ny_base = sess["XAU/USD"]["sessions"]["new_york"]["mean"]
corpus_base = sess["XAU/USD"]["base"]
row = p7["XAU/USD|new_york|12"]
atr = row["atr_median"]
total = row["mean_y_bottom_decile_atr"]
feature = total - ny_base


def line(label: str, value_atr: float) -> None:
    px = value_atr * atr
    print(
        f"  {label:34} {value_atr:+.5f} ATR = {px:+.5f} px -> {FRICTION / abs(px):6.2f}x"
    )


print(f"XAU/USD median ATR (clean corpus): {atr:.6f} price units")
print("M82's economic audit used 0.969; the larger value here flatters the edge.\n")
print("XAU/USD, New York, h=12, bottom decile of distance_from_prev_low:")
line("total bottom-decile drift", total)
line("- of which New York session drift", ny_base)
line("- feature's own contribution", feature)
line("(New York excess over corpus)", ny_base - corpus_base)
print(
    f"\nThe feature contributes {100 * feature / total:.0f}% of the total; "
    f"the session contributes {100 * ny_base / total:.0f}%."
)

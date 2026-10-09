"""M84 Phase 6 — research efficiency, and what more data could do.

Two questions answered with arithmetic rather than assertion:
  (a) how much history would the long-horizon cells need to become measurable?
  (b) what would another 1,000,000 states change?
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
YEARS = 3.5  # 2021-01-01 .. 2024-07-01

# ---- corpus actually analysed ---------------------------------------------
CORPORA = {
    "XAU/USD 5m (clean, M81)": 243676,
    "EUR/USD 5m (clean, M83)": 262950,
    "NAS100 5m (clean, M83)": 67056,
    "XAU/USD 15m": 81258,
    "XAU/USD 1h": 19319,
    "XAU/USD 4h": 3170,
}
CONTAMINATED = 243690  # EDC-01's first pass, superseded by M81

clean = sum(CORPORA.values())
print("=== STATES ANALYSED ===")
for k, v in CORPORA.items():
    print(f"  {k:28} {v:>9,}")
print(f"  {'clean total':28} {clean:>9,}")
print(f"  {'+ EDC-01 contaminated pass':28} {CONTAMINATED:>9,}")
print(f"  {'grand total':28} {clean + CONTAMINATED:>9,}")
print(f"  {'state x horizon labels (x6)':28} {clean*6:>9,}")

# ---- how much history would each long-horizon cell need? -------------------
# A block-permutation ceiling scales as 1/sqrt(n). To reach a target ratio
# |IC|/ceiling, n must grow by (current_ratio_target)^2.
CELLS = {
    #  tf      n     |IC|    ceiling  bars/year
    "15m h=72": (81258, 0.00995, 0.01181, 81258 / YEARS),
    "1h  h=24": (19319, 0.01278, 0.01814, 19319 / YEARS),
    "1h  h=72": (19319, 0.00547, 0.02282, 19319 / YEARS),
    "4h  h=6 ": (3170, 0.01473, 0.04435, 3170 / YEARS),
    "4h  h=12": (3170, 0.02283, 0.04658, 3170 / YEARS),
    "4h  h=72": (3170, 0.02068, 0.05218, 3170 / YEARS),
}
print("\n=== HISTORY REQUIRED FOR A LONG-HORIZON CELL TO BECOME MEASURABLE ===")
print("  target: |IC| = 2x its own block-permutation ceiling")
print(
    f"  {'cell':10} {'n now':>8} {'|IC|/ceil':>10} {'n needed':>11} {'years needed':>13}"
)
hist = {}
for cell, (n, ic, ceil, per_year) in CELLS.items():
    now = ic / ceil
    growth = (2.0 / now) ** 2  # ceiling falls as 1/sqrt(n)
    n_need = n * growth
    yrs = n_need / per_year
    hist[cell] = {"n": n, "ratio_now": now, "n_needed": n_need, "years_needed": yrs}
    print(f"  {cell:10} {n:>8,} {now:>10.2f}x {n_need:>11,.0f} {yrs:>12,.0f}y")

# ---- what would another 1,000,000 states change? --------------------------
print("\n=== WHAT ANOTHER 1,000,000 STATES WOULD CHANGE ===")
N_NOW, N_EXTRA = 243676, 1000000
REQ = {1: 0.17200, 3: 0.09808, 12: 0.04654, 72: 0.01721}
OBS = {1: 0.00836, 3: 0.01359, 12: 0.01124, 72: 0.00801}
print(
    f"  {'h':>3} {'observed':>9} {'required':>9} {'SE now':>8} {'SE after':>9} "
    f"{'sigma now':>10} {'sigma after':>12}"
)
sig = {}
for h in (1, 3, 12, 72):
    se_now = 1 / math.sqrt(N_NOW)
    se_aft = 1 / math.sqrt(N_NOW + N_EXTRA)
    s_now = (REQ[h] - OBS[h]) / se_now
    s_aft = (REQ[h] - OBS[h]) / se_aft
    sig[h] = {"sigma_now": s_now, "sigma_after": s_aft}
    print(
        f"  {h:>3} {OBS[h]:>9.5f} {REQ[h]:>9.5f} {se_now:>8.5f} {se_aft:>9.5f} "
        f"{s_now:>9.1f} SE {s_aft:>11.1f} SE"
    )
print("\n  More states move every cell FURTHER from break-even in sigma terms,")
print("  because they shrink the error bar around an effect that is too small.")

with open(f"{SC}/m84_efficiency.json", "w") as fh:
    json.dump(
        {
            "corpora": CORPORA,
            "contaminated": CONTAMINATED,
            "clean_total": clean,
            "history_required": hist,
            "sigma": sig,
        },
        fh,
        indent=1,
    )
print("\nEFFICIENCY AUDIT COMPLETE")

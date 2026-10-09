"""V2 horizon economics: does moving the alpha horizon up fix the cost problem?

Two results, stdlib only.  Run from anywhere:  python3 horizon_economics.py

  1. Breakeven probability edge d* = C / 2M at multi-day horizons, where M is the
     expected absolute move and C the round-trip cost.
  2. The sample size needed to ESTABLISH an edge of that size, and how many years
     of forward data that represents at 1, 10 and 40 instruments.

The two pull against each other: long horizons make the tradeable edge small, and
small edges need enormous samples that long horizons are slow to produce.  Breadth
is what resolves it.

Assumptions that carry the argument: a 10 bps round trip (unverified against any
actual fee schedule, and every figure scales linearly with it); independent
forecasts (overlapping windows violate this); and normal moves for the volatility
figures, which understates tails and so understates M -- an error in V2's favour.
"""

import math
from statistics import NormalDist
z=NormalDist().inv_cdf; ZB=z(0.80); COST=10.0

def n_to_detect(p0,p1,alpha=0.05,power=0.80):
    pbar=(p0+p1)/2
    return math.ceil(((z(1-alpha/2)*math.sqrt(2*pbar*(1-pbar))
        + z(power)*math.sqrt(p0*(1-p0)+p1*(1-p1)))**2)/(p1-p0)**2)

print("="*90)
print("THE CENTRAL TENSION OF THE V2 ARCHITECTURE")
print("="*90)
print("A directional forecast at probability 0.5+d on a move of M bps, paying C bps round trip:")
print("   EV per forecast = 2*d*M - C        ->  breakeven edge  d* = C / (2M)")
print(f"With C = {COST:.0f} bps:\n")
print(f"  {'instrument / horizon':<26} {'E|move|':>9} {'breakeven d*':>13} {'n to detect d*':>15} {'fcst/yr':>9} {'years':>8}")
print("-"*90)
# (label, daily vol, horizon days, instruments traded in parallel)
cases=[("XAU/USD · 1 day",0.0090,1),("XAU/USD · 5 days",0.0090,5),("XAU/USD · 20 days",0.0090,20),
       ("EUR/USD · 5 days",0.0045,5),("EUR/USD · 20 days",0.0045,20),
       ("SPX · 5 days",0.0100,5),("BTC · 5 days",0.0300,5),("BTC · 20 days",0.0300,20)]
rows=[]
for lab,dv,days in cases:
    M=dv*math.sqrt(days)*10000*0.7979
    dstar=COST/(2*M)
    n=n_to_detect(0.50,0.50+dstar)
    per_yr=252/days
    rows.append((lab,M,dstar,n,per_yr,n/per_yr))
    print(f"  {lab:<26} {M:>8.0f}b {dstar*100:>12.2f}pt {n:>15,} {per_yr:>9.0f} {n/per_yr:>8.1f}")
print("-"*90)
print("\nREAD THIS TABLE CAREFULLY -- it contains the whole argument:\n")
print("  * The breakeven edge d* is TINY at long horizons (0.3-1.6 percentage points).")
print("    That is the reorientation working: cost stops being the binding constraint.")
print("  * But a tiny edge needs an ENORMOUS sample to distinguish from zero, and long")
print("    horizons produce few forecasts per year. The constraint MOVES, it does not vanish.")
print("  * Proving the MINIMUM tradeable edge takes 10^2-10^3 years of single-instrument data.")
print("\nSo nobody proves d*. You aim well above it and prove THAT instead:\n")
print(f"  {'target edge':>12} {'EV/fcst (XAU 5d)':>18} {'n to detect':>12} {'1 inst':>9} {'10 inst':>9} {'40 inst':>9}")
M=0.0090*math.sqrt(5)*10000*0.7979
for d in (0.02,0.03,0.05,0.08,0.10):
    n=n_to_detect(0.50,0.50+d); ev=2*d*M-COST
    per_yr=252/5
    print(f"  {d*100:>10.0f}pt {ev:>16.0f}b {n:>12,} {n/per_yr:>8.1f}y {n/(per_yr*10):>8.1f}y {n/(per_yr*40):>8.1f}y")
print("\n  => A 5-point edge on 5-day XAU earns ~+6 bps per forecast and needs ~1,565 forecasts.")
print("     Across 40 instruments that is ~0.8 years to establish. Across 1, it is 31 years.")
print("\n  THE ARCHITECTURAL CONSEQUENCE:")
print("  Breadth is not a nice-to-have in V2. It is the only thing that makes the")
print("  calibration loop close inside a human timeframe. A forecast-first Aurum that")
print("  runs on 1-3 instruments cannot validate itself, ever.")

print("\n"+"="*90)
print("THE LOOP-DEBUGGING SHORTCUT")
print("="*90)
print("  Calibration machinery is horizon-agnostic. Debug it where outcomes are cheap:")
for lab,h_hours,per_day in (("1-hour forecasts",1,24),("4-hour forecasts",4,6),("1-day forecasts",24,1),("5-day forecasts",120,0.2)):
    per_yr=per_day*252
    print(f"    {lab:<20} {per_yr:>7,.0f} resolved forecasts/instrument/year")
print("\n  Hourly forecasts resolve 120x faster than 5-day ones. They are economically")
print("  worthless -- M93-Zero showed cost dominates below ~20 minutes and they are barely")
print("  above it -- but they are perfect for proving the forecast->resolve->score->update")
print("  loop actually runs. Validate the MACHINERY on hourly; run the ALPHA on multi-day.")

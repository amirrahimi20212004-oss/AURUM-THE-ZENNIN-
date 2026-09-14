"""The arithmetic that constrains a state-analogue architecture.

Stdlib only.  Run from anywhere:  python3 analogue_frontier.py

Four results:
  1. The hypothesis surface of a 16-state engine under conjunction.
  2. Independent EPISODES (not bars) available at realistic state persistence,
     and the effect size that sample can detect.
  3. The firing-rate frontier: years-to-validate as a function of state
     specificity, forecast horizon and universe breadth -- the three dials.
  4. What the repository actually carries.

Assumptions, all of which change the magnitudes and none of which change the
direction: a 10 bps round trip (unverified against any real fee schedule);
independent forecasts (cross-sectional correlation violates this, so the wide-\nuniverse columns are optimistic); one-in-three conditions assumed independent for
the 1.2% conjunction firing rate; 80% power at two-sided alpha = 0.05 throughout.
"""

import math
from itertools import combinations
from statistics import NormalDist
z=NormalDist().inv_cdf; ZB=z(0.80)

def n_detect(p0,p1,alpha=0.05,power=0.80):
    pbar=(p0+p1)/2
    return math.ceil(((z(1-alpha/2)*math.sqrt(2*pbar*(1-pbar))
        + z(power)*math.sqrt(p0*(1-p0)+p1*(1-p1)))**2)/(p1-p0)**2)

print("="*94)
print("1. THE HYPOTHESIS SURFACE OF A STATE-ANALOGUE ENGINE")
print("="*94)
S=16  # states listed in the brief
print(f"  States in the brief: {S}")
print(f"  {'conjunction':>12} {'combinations':>13} {'x40 instruments':>17} {'x5 horizons':>14}")
for k in (1,2,3,4):
    c=math.comb(S,k)
    print(f"  {'any '+str(k):>12} {c:>13,} {c*40:>17,} {c*40*5:>14,}")
tot=sum(math.comb(S,k) for k in (1,2,3))*40*5
print(f"\n  Conjunctions of 1-3 states, 40 instruments, 5 horizons = {tot:,} hypotheses.")
print(f"  At alpha=0.05 with no correction you expect {tot*0.05:,.0f} false positives.")
print("  M76-M82 died of exactly this: a large search space against a small independent sample.")

print("\n"+"="*94)
print("2. HOW MANY INDEPENDENT EPISODES DOES A 'REGIME' ACTUALLY GIVE YOU?")
print("="*94)
print("  Bars are not observations. A macro state that persists P days yields ONE episode,")
print("  however many bars it contains.\n")
print(f"  {'history':>9} {'instruments':>12} {'state persists':>15} {'fires':>7} {'INDEPENDENT EPISODES':>21} {'detectable d':>13}")
for yrs,I,P,q in ((50,1,120,0.15),(50,5,120,0.15),(25,5,60,0.20),(25,40,60,0.20),(15,40,20,0.25)):
    days=yrs*252*I
    eps=days*q/P
    d=(z(0.975)+ZB)*math.sqrt(2/max(eps,2))
    print(f"  {str(yrs)+'y':>9} {I:>12} {str(P)+'d':>15} {q*100:>6.0f}% {eps:>21,.0f} {d:>13.2f}")
print("\n  Read the last column. With ~10 independent episodes you can only detect d > 1.25 --")
print("  an effect so large it would already be famous. The analogue engine's 'top 10 closest")
print("  historical environments' is not a sample. It is an anecdote with a distance metric.")

print("\n"+"="*94)
print("3. THE FIRING-RATE FRONTIER: how often must a state fire to be validatable?")
print("="*94)
print("  Years to validate = n_forecasts / (firing_rate x windows_per_year x instruments)")
print("  n from the edge you claim; windows/yr = 252/horizon_days\n")
for edge,label in ((0.05,"5-point edge (+6 bps/fcst on 5d XAU)"),(0.10,"10-point edge")):
    n=n_detect(0.50,0.50+edge)
    print(f"  {label}  ->  needs {n:,} firings")
    print(f"    {'fires':>7} {'5-day horizon':>32} {'1-day horizon':>30}")
    print(f"    {'':7} {'5 inst':>10} {'40 inst':>10} {'120 inst':>10} {'5 inst':>9} {'40 inst':>9} {'120 inst':>9}")
    for q in (0.50,0.20,0.05,0.01):
        row=[]
        for hd in (5,1):
            W=252/hd
            row += [n/(q*W*I) for I in (5,40,120)]
        print(f"    {q*100:>6.0f}% " + " ".join(f"{v:>9.1f}y" for v in row[:3]) + "  " + " ".join(f"{v:>8.1f}y" for v in row[3:]))
    print()
print("  THE TENSION, stated plainly:")
print("    A state specific enough to be a 'regime' fires rarely and cannot be validated.")
print("    A state that fires often enough to validate is not a regime, it is a filter.")
print("    The brief's example -- Gold + Weak USD + Falling Yields + ETF Inflows -- is a")
print("    four-way conjunction. Assume each condition is a 1-in-3 state and they are")
print(f"    independent: firing rate ~ {(1/3)**4*100:.1f}%. At 5 instruments and a 5-day horizon")
q=(1/3)**4
print(f"    that is {n_detect(0.50,0.55)/(q*50.4*5):,.0f} YEARS to validate one such state.")

print("\n"+"="*94)
print("4. WHAT THE REPOSITORY ACTUALLY CARRIES")
print("="*94)
print("  Instruments referenced in source: NAS100, XAU_USD, EUR_USD, BTC-USD, SPX  -> ~5")
print("  Effectively independent after correlation: realistically 3-4")
print("  VIX / volatility index: 0 files. Panic, Euphoria, Risk-On and Risk-Off as")
print("  specified are not computable from data Aurum has.")
print(f"\n  At 5 instruments, a 5-point edge, a 5-day horizon and a state firing 20% of the time:")
print(f"    {n_detect(0.50,0.55)/(0.20*50.4*5):,.1f} years to validate ONE pre-registered state.")
print(f"  At 40 instruments: {n_detect(0.50,0.55)/(0.20*50.4*40):,.1f} years.")

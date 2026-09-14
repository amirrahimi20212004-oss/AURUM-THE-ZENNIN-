"""Power, cost and signal-to-noise figures underpinning the Village IC review.

Stdlib only. Run: python3 power_and_snr.py
Every number quoted in 00-investment-committee-review.md comes from here.
"""

import math

def z(p):  # inverse normal
    from statistics import NormalDist
    return NormalDist().inv_cdf(p)

Zb = z(0.80)  # 0.8416

def n_between(d, alpha=0.05, power=0.80):
    za = z(1 - alpha/2)
    return 2 * ((za + z(power))**2) / d**2

def d_between(n, alpha=0.05, power=0.80):
    za = z(1 - alpha/2)
    return (za + z(power)) * math.sqrt(2.0/n)

def d_paired(n, alpha=0.05, power=0.80):
    za = z(1 - alpha/2)
    return (za + z(power)) / math.sqrt(n)

print("=== 1. SAMPLE SIZE: between-subjects, 2 arms, alpha=.05 two-sided, power=.80 ===")
for d in (1.0, 0.8, 0.5, 0.3):
    n = n_between(d)
    print(f"  d={d:.1f}  ->  n/arm = {math.ceil(n/2):3d}   total = {math.ceil(n):3d}")

print("\n=== 2. WHAT N=36 ACTUALLY BUYS ===")
print(f"  between-subjects, 18/arm  -> smallest detectable d = {d_between(18):.2f}")
print(f"  within-subject paired,N=36 -> smallest detectable d_z = {d_paired(36):.2f}")

print("\n=== 3. FOUR-ARM DESIGN, 2 pre-registered primary contrasts (Bonferroni alpha=.025) ===")
za = z(1 - 0.025/2)
for d in (0.8, 0.5, 0.4):
    n = 2*((za + Zb)**2)/d**2
    print(f"  d={d:.1f}  ->  n/arm = {math.ceil(n/2):3d}   4 arms total = {math.ceil(n/2)*4:4d}")

print("\n=== 4. MIXED-EFFECTS RESCUE: k workloads per participant, ICC rho ===")
def n_mixed(d, k, rho, alpha=0.025, power=0.80):
    deff = 1 + (k-1)*rho          # design effect
    n_obs = 2*((z(1-alpha/2)+z(power))**2)/d**2
    return n_obs * deff / k       # participants per arm-ish (obs/arm / k, inflated)
for k, rho in ((6,0.4),(6,0.6),(10,0.4),(10,0.6)):
    n = n_mixed(0.5, k, rho)
    print(f"  d=0.5 k={k:2d} ICC={rho}  ->  ~{math.ceil(n/2):3d} participants/arm, {math.ceil(n/2)*4:4d} across 4 arms")

print("\n=== 5. EXPERIMENT COST at GBP 37.50/participant (90 min @ GBP 25/hr) + GBP 8 compute ===")
for label, total in (("N=36 as proposed",36), ("2-arm d=0.5",128), ("4-arm d=0.5 Bonf",4*77), ("4-arm mixed k=6 ICC.4",4*26)):
    print(f"  {label:24s} N={total:4d}  ->  GBP {total*45.5:,.0f}")

print("\n=== 6. THE DOMAIN'S SIGNAL-TO-NOISE: memecoin launchpad ===")
p = 0.01                      # ~1% survive
R = (1-p)/p                   # breakeven payoff multiple for EV=0
var = p*R**2 + (1-p)*1.0 - 0.0**2
sd = math.sqrt(var)
print(f"  hit rate p = {p:.3f}, breakeven payoff R = {R:.0f}x, sd per position = {sd:.2f} (units of stake)")
for edge in (0.20, 0.10, 0.05, 0.02):
    n = 2*((z(0.975)+Zb)**2)*var/edge**2
    print(f"  detect edge of {edge*100:4.1f}% per position -> {math.ceil(n/2):>10,d} positions PER CONFIG")

print("\n=== 7. HOW LONG THAT TAKES A PLAYER ===")
need = 2*((z(0.975)+Zb)**2)*var/(0.05**2)/2
for per_session in (10, 50, 200):
    print(f"  at {per_session:3d} positions/session -> {need/per_session:,.0f} sessions to resolve ONE pairwise config comparison")

print("\n=== 8. HIT-RATE-ONLY version (ignores payoff variance, i.e. best case) ===")
pA, pB = 0.010, 0.013
pbar = (pA+pB)/2
num = (z(0.975)*math.sqrt(2*pbar*(1-pbar)) + Zb*math.sqrt(pA*(1-pA)+pB*(1-pB)))**2
print(f"  pA={pA} vs pB={pB} (+30% relative) -> {math.ceil(num/(pB-pA)**2):,d} launches per config")

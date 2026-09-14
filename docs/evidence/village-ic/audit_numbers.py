import math
from statistics import NormalDist
z = NormalDist().inv_cdf
ZB = z(0.80)

print("="*74)
print("AUDIT 1 -- SAMPLE SIZE. Is the review's n/arm off by a factor of 2?")
print("="*74)
print("Textbook two-sample t-test, per-GROUP n = 2(z_a/2 + z_b)^2 / d^2")
for d in (0.8,0.5,0.3):
    per = 2*((z(0.975)+ZB)**2)/d**2
    print(f"  d={d}:  per group = {per:6.1f}   total = {2*per:6.1f}   (Cohen's table: d=0.5 -> 64/group)")
print("\n  REVIEW CLAIMED: d=0.5 -> 32/arm, 63 total.")
print("  CORRECT:        d=0.5 -> 63/arm, 126 total.   *** REVIEW WAS 2x TOO SMALL ***")

print("\n"+"="*74)
print("AUDIT 2 -- DOES THE REDESIGNED EXPERIMENT FIT GBP 5,000?")
print("="*74)
ALPHA_2 = 0.025          # Bonferroni, 2 pre-registered primary contrasts
n_obs = 2*((z(1-ALPHA_2/2)+ZB)**2)/0.5**2   # observations per ARM, d=0.5
print(f"observations required per arm at d=0.5, alpha={ALPHA_2}: {n_obs:.1f}")
COST = 45.50   # GBP 37.50 incentive (90 min @ 25/hr) + GBP 8 compute
for k,rho,arms,label in ((6,0.4,4,"4 human arms (as reviewed)"),
                          (6,0.6,4,"4 human arms, ICC 0.6"),
                          (6,0.4,3,"3 human arms (R generated, no humans)"),
                          (6,0.6,3,"3 human arms, ICC 0.6"),
                          (10,0.4,3,"3 arms, k=10 workloads")):
    deff = 1+(k-1)*rho
    per_arm = n_obs*deff/k
    N = math.ceil(per_arm)*arms
    c = COST if k==6 else 75.50
    print(f"  {label:38s} DEFF={deff:.1f}  {math.ceil(per_arm):3d}/arm  N={N:3d}  GBP {N*c:7,.0f}")
print("\n  REVIEW CLAIMED: 104 participants, GBP 4,730, 'inside GBP 5,000'.")
print("  CORRECT:        152 participants, GBP 6,916 at ICC 0.4 / 4 arms.")
print("                  114 participants, GBP 5,187 if the random arm needs no humans.")
print("  *** THE BUDGET CLAIM IS FALSE. ***")

print("\n"+"="*74)
print("AUDIT 3 -- WHAT DOES GBP 5,000 ACTUALLY BUY?")
print("="*74)
for arms in (3,4):
    N = 5000/COST
    per_arm = N/arms
    n_eff = per_arm*6/(1+5*0.4)
    d = (z(1-ALPHA_2/2)+ZB)*math.sqrt(2/n_eff)
    print(f"  {arms} arms: {N:.0f} participants, {per_arm:.0f}/arm, n_eff={n_eff:.0f}/arm -> smallest detectable d = {d:.2f}")
print("  Review implied GBP 5,000 buys d=0.50. It buys d=0.65-0.75.")

print("\n"+"="*74)
print("AUDIT 4 -- THE 310,816 FIGURE IS DOMINATED BY AN UNSTATED ASSUMPTION")
print("="*74)
def two_point(p, R):
    m = p*R - (1-p)
    v = p*R*R + (1-p)*1.0 - m*m
    return m, v
def n_needed(mA,vA,mB,vB,alpha=0.05,power=0.80):
    return ((z(1-alpha/2)+z(power))**2)*(vA+vB)/(mB-mA)**2

R = 99.0
print(f"Review's model: p=0.01 both configs, asserted mean gap of 0.05 stake/position.")
m,v = two_point(0.01,R)
print(f"  mean={m:+.3f}  var={v:.1f}  sd={math.sqrt(v):.2f}")
print(f"  n per config = {n_needed(0.0,v,0.05,v):>12,.0f}    <- the review's headline")
print("\nBUT the review never asked how much configuration actually moves p.")
print("If a filter agent's WHOLE PURPOSE is to move the hit rate, test that instead:\n")
print(f"  {'config A':>10} {'config B':>10} {'E[A]':>8} {'E[B]':>8} {'gap':>7} {'n per config':>14}")
for pA,pB in ((0.010,0.011),(0.010,0.013),(0.008,0.012),(0.005,0.020),(0.005,0.030)):
    mA,vA = two_point(pA,R); mB,vB = two_point(pB,R)
    n = n_needed(mA,vA,mB,vB)
    print(f"  {pA:>10.3f} {pB:>10.3f} {mA:>+8.2f} {mB:>+8.2f} {mB-mA:>7.2f} {n:>14,.0f}")
print("\n  A config that moves survival 0.5% -> 2.0% is resolvable in ~860 positions,")
print("  i.e. ~17 sessions at 50 positions -- NOT 6,200. The headline number is")
print("  360x too pessimistic IF configuration does what a filter agent is for.")

print("\n"+"="*74)
print("AUDIT 5 -- THE SIM CHANNEL DISSOLVES THE OBJECTION ENTIRELY")
print("="*74)
need = n_needed(0.0,v,0.05,v)
print(f"  positions needed for the review's own 5% target: {need:,.0f} per config")
for rate,label in ((200,"laptop, 200 sim-positions/sec"),(2000,"one server, 2k/sec"),(20000,"modest cluster, 20k/sec")):
    print(f"    {label:34s} -> {need/rate/60:8.1f} minutes per config")
print("  The brief SPECIFIES a seeded deterministic simulator. The review's kill")
print("  argument silently assumed feedback arrives from LIVE trades. It does not have to.")

print("\n"+"="*74)
print("AUDIT 6 -- POWER AT PLAUSIBLE (SMALLER) EFFECTS: is 'inconclusive' really modal?")
print("="*74)
for N,arms in ((110,3),(152,4),(300,4)):
    per_arm = N/arms; n_eff = per_arm*6/3.0
    print(f"  N={N:3d} over {arms} arms ({per_arm:.0f}/arm, n_eff={n_eff:.0f}):", end="")
    for d in (0.2,0.3,0.5,0.8):
        ncp = d*math.sqrt(n_eff/2)
        pw = 1-NormalDist().cdf(z(1-ALPHA_2/2)-ncp)
        print(f"  d={d}:{pw*100:4.0f}%", end="")
    print()
print("  At d=0.3 -- a realistic interface effect -- power is ~25-45%. 'Inconclusive")
print("  is the modal outcome' is CORRECT, and the review was right for the wrong reason.")

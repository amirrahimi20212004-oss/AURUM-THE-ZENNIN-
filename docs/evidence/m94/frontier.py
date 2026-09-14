import json, math
d=json.load(open('docs/evidence/m93zero/m93zero-result.json'))
print("="*84); print("AUDIT A -- IS THE POWER-LAW FIT MISSPECIFIED?  (local exponent by horizon)"); print("="*84)
for p,v in d.items():
    hs=sorted((float(h),hv['perfect_foresight_bps']) for h,hv in v['horizons'].items())
    print(f"  {p}:", end="")
    for i in range(len(hs)-1):
        (h1,p1),(h2,p2)=hs[i],hs[i+1]
        print(f"  {h1:g}-{h2:g}s:{math.log(p2/p1)/math.log(h2/h1):.2f}", end="")
    print()
print("\n  The local exponent RISES with horizon in all three. A single global power law")
print("  understates PF at long horizons, so the published 'minimum viable horizon' is")
print("  biased HIGH -- i.e. biased AGAINST the programme. Direction matters.\n")
print(f"  {'instrument':10s} {'published':>12s} {'refit from top':>16s}")
pub={'BTC-USD':30.2,'ETH-USD':38.7,'DOGE-USD':22.3}
for p,v in d.items():
    hs=sorted((float(h),hv['perfect_foresight_bps']) for h,hv in v['horizons'].items())
    (h1,p1),(h2,p2)=hs[-2],hs[-1]
    b=math.log(p2/p1)/math.log(h2/h1); a=p2/h2**b
    print(f"  {p:10s} {pub[p]:>10.1f} min {(10.0/a)**(1/b)/60:>14.1f} min")
print("\n  BUT NOTHING BEYOND 300 s WAS MEASURED. Both figures are extrapolation.")

print("\n"+"="*84); print("AUDIT B -- THE MARGIN x CAPACITY FRONTIER (the actual remaining question)"); print("="*84)
print("  gross/day = notional_day x capture x margin_bps x 1e-4\n")
print(f"  {'instrument':10s} {'margin bps':>11s} {'notional/day':>14s} {'gross @5%':>11s} {'gross @20%':>11s} {'gross @100%':>12s}")
doge_notional=155527/(43/(60*24))     # $155,527 in 43 min
for p,v in d.items():
    hs=v['spread_bps']['median']/2
    m=max(hs-hv['aggressor_markout_bps'] for hv in v['horizons'].values())
    # notional: only DOGE was reported; scale BTC/ETH by trade count as an ORDER-OF-MAGNITUDE placeholder
    if p=='DOGE-USD': nd=doge_notional; tag=''
    else: nd=float('nan'); tag=' (not reported)'
    if nd==nd:
        print(f"  {p:10s} {m:>+11.3f} {nd:>14,.0f} {nd*0.05*m*1e-4:>10.2f}$ {nd*0.20*m*1e-4:>10.2f}$ {nd*1.0*m*1e-4:>11.2f}$")
    else:
        print(f"  {p:10s} {m:>+11.3f} {'--'+tag:>14s} {'n/a':>11s} {'n/a':>11s} {'n/a':>12s}")

print("\n  NOTIONAL REQUIRED to clear a gross floor, at various margins and capture rates:")
print(f"  {'floor/day':>10s} {'capture':>8s} {'@0.5 bps':>14s} {'@1 bps':>14s} {'@3 bps':>14s}")
for floor in (100,1000):
    for cap in (0.05,0.20):
        row=[floor/(cap*m*1e-4) for m in (0.5,1.0,3.0)]
        print(f"  {'$'+str(floor):>10s} {cap*100:>7.0f}% " + " ".join(f"{x:>13,.0f}$" for x in row))
print("\n  DOGE measured: margin 0.93 bps, notional $5.2M/day -> $24/day at 5% capture.")
print("  To clear $100/day at 5% capture you need ~$22M/day of flow WITH a positive margin.")
print("  Margin comes from WIDE spreads (illiquidity); capacity comes from FLOW (liquidity).")
print("  Whether any instrument holds both is the one remaining economic question,")
print("  and it has been measured on n=3 instruments for 43 minutes.")

print("\n"+"="*84); print("AUDIT C -- WHAT THE FEE ASSUMPTION IS WORTH"); print("="*84)
print("  Every headline ratio scales LINEARLY with the assumed round-trip fee.")
print("  The audit's own gate G1 demands 'a written fee schedule for its own account'.")
print("  That was never obtained. Sensitivity of DOGE's best maker margin (+0.93 bps gross):\n")
for fee in (0.0,0.25,0.5,1.0,2.0,10.0,40.0):
    net=0.9286-fee
    print(f"    maker fee {fee:>5.2f} bps -> net {net:>+7.3f} bps   {'VIABLE' if net>0 else 'dead'}")
print("\n  The entire positive result survives only for maker fees below ~0.93 bps.")
print("  ONE HOUR of reading a fee schedule decides whether the 24-hour test is worth running.")

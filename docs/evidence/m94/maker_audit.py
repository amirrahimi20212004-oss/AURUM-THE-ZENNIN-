import json, math
d=json.load(open('docs/evidence/m93zero/m93zero-result.json'))
print("M93-ZERO RE-ANALYSIS -- THE PASSIVE SIDE, WHICH THE ORIGINAL NEVER COMPUTED")
print("="*86)
print("Aggressor markout (m) is the mid-move in the taker's favour after their fill.")
print("It is zero-sum against the maker, so per filled order:")
print("   taker gross = m - halfspread       maker gross = halfspread - m")
print("The published analysis compared perfect foresight to TAKER round-trip fees only.\n")
for p,v in d.items():
    hs=v['spread_bps']['median']/2.0
    print(f"--- {p}  (median spread {v['spread_bps']['median']:.5f} bps, half {hs:.5f}, "
          f"{v['trades']:,} trades in {v['window_seconds']/60:.0f} min) ---")
    print(f"  {'h(s)':>6} {'markout':>9} {'stderr':>8} {'maker gross':>12} {'t-stat':>8} {'verdict':>22}")
    for h,hv in v['horizons'].items():
        m=hv['aggressor_markout_bps']; se=hv['markout_stderr_bps']
        mg=hs-m; t=mg/se if se else float('nan')
        verdict = "POSITIVE gross" if mg>0 and t>2 else ("negative" if mg<0 else "indeterminate")
        print(f"  {h:>6} {m:>9.4f} {se:>8.4f} {mg:>+12.4f} {t:>8.2f} {verdict:>22}")
    print()
print("="*86)
print("FEE REALITY CHECK -- what maker fee the gross margin can survive")
print("="*86)
for p,v in d.items():
    hs=v['spread_bps']['median']/2.0
    best=max((hs-hv['aggressor_markout_bps'], h) for h,hv in v['horizons'].items())
    print(f"  {p:9s} best gross {best[0]:+.4f} bps (at h={best[1]}s).  "
          f"Coinbase retail maker ~40 bps -> {'SURVIVES' if best[0]>40 else 'DIES'}; "
          f"top-tier maker 0 bps -> {'SURVIVES' if best[0]>0 else 'DIES'}")
print()
print("="*86)
print("HORIZON EXTRAPOLATION -- where does perfect foresight cross a 10bp round trip?")
print("="*86)
for p,v in d.items():
    hs_=sorted(((float(h),hv['perfect_foresight_bps']) for h,hv in v['horizons'].items()))
    (h1,p1),(h2,p2)=hs_[-2],hs_[-1]
    b=math.log(p2/p1)/math.log(h2/h1); a=p2/h2**b
    cross=(10.0/a)**(1/b)
    print(f"  {p:9s} PF ~ {a:.4f}*h^{b:.3f}   ->  crosses 10 bps at h = {cross:,.0f} s = {cross/60:,.1f} min")
print("\n  The rest of the programme studied horizons of 15 min to 6 hours (3-72 five-minute bars).")
print("  M93-Zero measured 0.5-300 s. These are different regimes.")

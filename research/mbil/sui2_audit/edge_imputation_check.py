"""SUI-2 spec integrity audit, Area 1 edge case E3 (read-only; synthetic minutes only, no market data).

Uses the FROZEN SUI-1 generator and loader unchanged. Bar 2's first 5 minutes are missing; its observed minutes are
shifted up 0.5% (a level change while data is missing). Compares the observed-only bar with the frozen loader's bar.
Run from the repo root: python3 -I research/mbil/sui2_audit/edge_imputation_check.py
"""
import sys
import numpy as np

sys.path.insert(0, "research/mbil")
from sui1 import synth as SY, sessions as SS  # noqa: E402
from sui1.bars30 import bars30  # noqa: E402

s = SY.scenario(SY.rng_for(99, 50), np.ones(13))[-1]
o, h, l, c = (s[k].copy() for k in "ohlc")
for arr in (o, h, l, c):
    arr[65:90] *= 1.005
df = SY.minute_frame(dict(s, o=o, h=h, l=l, c=c), set(range(60, 65)))
df["tday"] = df.ts.dt.tz_convert("America/New_York").dt.tz_localize(None).dt.normalize()
(_, sess), = SS.build_sessions(df).items()
B = bars30(dict(sess, date=s["date"]))
print("bar 2 imputed minutes:", int(B["n_imp"][2]), " basic_ok:", bool(B["basic_ok"][2]))
print(f"ln(H/L): observed-only {np.log(h[65:90].max() / l[65:90].min()):.5f}  frozen loader {np.log(B['H'][2] / B['L'][2]):.5f}")
print(f"r:       observed-only {np.log(c[89] / o[65]):.5f}  frozen loader {np.log(B['C'][2] / B['O'][2]):.5f}")

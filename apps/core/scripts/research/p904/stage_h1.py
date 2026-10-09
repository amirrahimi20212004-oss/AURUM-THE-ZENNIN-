# ruff: noqa: SIM115
"""P904 — H1 diagnostics for the scorecard (cannot change its verdict).

Friction: the registered hurdle has no H1 form (engine returns False),
so the predicted-direction 5-session return of the SPY-TLT spread, and
of the SPY leg alone, is set against two legs' measured close-window
spreads. Dose: quintiles of |MTD SPY-TLT| across months.
"""
import json
import math
import pickle
import sys
from pathlib import Path

sys.path.insert(0, "apps/core/scripts/research/p904")
import engine as E  # noqa: N812

SCRATCH = Path("/tmp/claude-0/-home-user-AURUM-THE-ZENNIN-/"
               "d7f259bd-ec65-5fec-8a7d-ef324817a537/scratchpad")
P = pickle.load(open(SCRATCH / "p904" / "panel.pkl", "rb"))
S1 = pickle.load(open(SCRATCH / "p904" / "stage_null.pkl", "rb"))
v = E.View(P["panel"])
FULL = ("discovery", "validation", "holdout")
rows = []
for d in v.days("SPY", FULL):
    if not v.x("SPY", d, "me_a") or d not in v.idx["TLT"]:
        continue
    ma, mb = E._mtd(v, "SPY", d), E._mtd(v, "TLT", d)
    ya, yb = v.y("SPY", d, "y5"), v.y("TLT", d, "y5")
    if None in (ma, mb, ya, yb):
        continue
    rows.append((d, ma - mb, ya, yb))


def mt(a):
    m = sum(a) / len(a)
    sd = math.sqrt(sum((z - m) ** 2 for z in a) / (len(a) - 1))
    return m, m / (sd / math.sqrt(len(a)))


spread_trade = [1e4 * (-1 if x > 0 else 1) * (ya - yb) for _, x, ya, yb in rows]
spy_leg = [1e4 * (-1 if x > 0 else 1) * ya for _, x, ya, _ in rows]
c_two = S1["spreads"]["SPY"] + S1["spreads"]["TLT"]
c_one = S1["spreads"]["SPY"]
out = {"months": len(rows)}
for nm, a, c in (("spread SPY-TLT", spread_trade, c_two), ("SPY leg", spy_leg, c_one)):
    m, t = mt(a)
    out[nm] = {"gross_bp": round(m, 2), "t": round(t, 3), "cost_bp": round(c, 3),
               "net_bp": round(m - c, 2), "net_2x_bp": round(m - 2 * c, 2)}
    print(f"{nm:16s} gross {m:+.2f} bp per month-end window (t {t:+.2f}), "
          f"cost {c:.3f} bp, net {m - c:+.2f}")
xs = sorted(abs(x) for _, x, _, _ in rows)
cut = [xs[int(len(xs) * k / 5)] for k in range(1, 5)]
q = {}
for (_, x, _ya, _yb), s in zip(rows, spread_trade, strict=True):
    k = sum(1 for c in cut if abs(x) >= c)
    q.setdefault(k, []).append(s)
out["dose_quintiles_bp"] = {k: round(sum(a) / len(a), 2) for k, a in sorted(q.items())}
print("dose, quintiles of |MTD SPY-TLT| (full-sample cuts, descriptive):",
      out["dose_quintiles_bp"])
json.dump(out, open("docs/evidence/p904/stage3_h1.json", "w"), indent=1)

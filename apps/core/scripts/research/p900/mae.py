# ruff: noqa: SIM115
"""P900 — the intraday adverse excursion of every ES 30-minute trade.

Rebuilds the incumbent's trades exactly as P834's grid runner did and
records, for each, the worst adverse excursion in R between entry and
exit -- the entry bar's adverse extreme included, as P828's
conservative convention charges it.
"""
import pickle
import statistics as st
import sys

sys.path.insert(0, 'apps/core/scripts/research/p834')
import grid as G  # noqa: N812

CF, E818 = G.CF, G.E818
sess = G.sessions_for("ES.F", 30)
tick = E818.tick_size(sess)
nb, last = G.OR_BARS_5M[30], G.LAST_BAR_5M
rows = []
for s in sess:
    if len(s.h) <= nb:
        continue
    hi, lo, w, vol, _ = CF.or_stats(s, nb)
    if w <= 0:
        continue
    ent = CF.entry_of(s, nb, last, "immediate", tick)
    if ent is None:
        continue
    bi, fill, d = ent
    if fill <= 0:
        continue
    risk = CF.risk_of("or", G.STOP_MULT, w, vol, 0.0, fill, d, hi, lo, tick)
    if risk is None or risk <= 0:
        continue
    p = CF.Path(s, bi, fill, d, last)
    got = CF.evaluate(p, risk, "target", G.TARGET_R)
    if got is None:
        continue
    r, why, xi = got
    adv = 0.0
    for j in range(xi + 1):
        a = (fill - p.l[j]) if d > 0 else (p.h[j] - fill)
        adv = max(adv, a)
    mae = min(adv / risk, 1.0)
    rows.append({"day": s.day, "r": r, "why": why, "mae": mae,
                 "stop_bp": 1e4 * risk / fill})
print(len(rows), "trades rebuilt")
win = [x["mae"] for x in rows if x["r"] > 0]
print("winners", len(win), "MAE quantiles (R):",
      [round(q, 3) for q in st.quantiles(win, n=10)])
for th in (0.25, 0.33, 0.5, 0.67, 0.75):
    print(f"  share of winners whose MAE reaches {th:.2f} R: "
          f"{sum(1 for m in win if m >= th)/len(win):.3f}")
pickle.dump(rows, open("/tmp/claude-0/-home-user-AURUM-THE-ZENNIN-/"
                       "d7f259bd-ec65-5fec-8a7d-ef324817a537/scratchpad/"
                       "p900_es30_mae.pkl", "wb"))

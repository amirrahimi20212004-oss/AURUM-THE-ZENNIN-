# ruff: noqa: SIM115
"""P904 — the close-window spread, measured before any cell is read.

AMENDMENT_1 D8: P833 did not retain its raw afternoon tape, so the
registered close-window spread is re-fetched. For every primary,
control and transfer instrument, the one-second tape 15:25-16:00 ET is
fetched for the 40 most recent sessions in Aurum's 5-minute tape, and
P831's Roll estimator is applied over non-overlapping 5-minute windows
from 15:30 to 16:00, median per session, median across sessions.

Measures FRICTION only. No return is computed here.
"""
import pickle
import statistics as st
import sys
import time
from datetime import UTC, datetime, timedelta
from pathlib import Path

sys.path.insert(0, "apps/core/scripts/research/p804")
sys.path.insert(0, "apps/core/scripts/research/p831")
sys.path.insert(0, "apps/core/scripts/research/p834")
import data as D  # noqa: N812
import friction as F  # noqa: N812
import grid as G  # noqa: N812

REPO = Path("/home/user/AURUM-THE-ZENNIN-")
SCRATCH = Path("/tmp/claude-0/-home-user-AURUM-THE-ZENNIN-/"
               "d7f259bd-ec65-5fec-8a7d-ef324817a537/scratchpad")
OUT = SCRATCH / "p904"
EPOCH = datetime(1970, 1, 1, tzinfo=UTC)
SYMS = ("ES.F", "NQ.F", "SPY", "QQQ", "IWM", "DIA",
        "GC.F", "SI.F", "GLD", "SLV", "TLT",
        "US2000/USD", "US30/USD", "SPX500/USD", "NAS100/USD")
SESSIONS = 40
LO, HI = 6 * 3600, 6 * 3600 + 30 * 60          # 15:30-16:00 after the bell


def parse(ts):
    t = str(ts)[:19].replace("T", " ")
    return int((datetime.strptime(t, "%Y-%m-%d %H:%M:%S")
                .replace(tzinfo=UTC) - EPOCH).total_seconds())


def fetch_close(key, symbol, day):
    off = F.et_offset(day)
    # 15:25 ET in UTC: 15:25 - off
    start = datetime.strptime(f"{day} 15:25:00", "%Y-%m-%d %H:%M:%S") \
        .replace(tzinfo=UTC) - timedelta(seconds=off)
    end = start + timedelta(minutes=36)
    el, c, seen, cursor = [], [], -1, start
    while cursor < end:
        page = D._request(key, "/candles", {
            "symbol": symbol, "timeframe": "1s",
            "start": cursor.strftime("%Y-%m-%dT%H:%M:%S"),
            "end": end.strftime("%Y-%m-%dT%H:%M:%S"),
            "order": "asc", "limit": "5000"})
        if not page:
            break
        for r in page:
            s = parse(r["ts"])
            if s <= seen:
                continue
            seen = s
            el.append((s + off) % 86400 - F.BELL)
            c.append(float(r["close"]))
        if len(page) < 5000:
            break
        cursor = EPOCH + timedelta(seconds=seen + 1)
    return el, c


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    key = D.api_key(REPO / "apps" / "core" / ".env")
    res, raw = {}, {}
    t0 = time.time()
    for sym in SYMS:
        days = [s.day for s in G.sessions_for(sym, 30)][-SESSIONS:]
        per_session, prices = [], []
        for day in days:
            try:
                el, c = fetch_close(key, sym, day)
            except Exception as exc:
                print(f"  {sym} {day} failed {type(exc).__name__}",
                      flush=True)
                continue
            raw[(sym, day)] = (el, c)
            a, b = F.slice_at(el, LO, HI)
            if b - a < 120:
                continue
            w = F.window_spread(c[a:b], 0, b - a)
            if w.get("ran"):
                per_session.append(w["spread"])
                prices.append(st.median(c[a:b]))
        if per_session:
            sp = st.median(per_session)
            px = st.median(prices)
            res[sym] = {"spread_px": sp, "spread_bp": 1e4 * sp / px,
                        "sessions": len(per_session),
                        "days": (days[0], days[-1])}
            print(f"{sym:12s} {len(per_session):2d} sessions  close-window "
                  f"spread {1e4 * sp / px:.4f} bp  ({time.time()-t0:.0f}s)",
                  flush=True)
        else:
            res[sym] = None
            print(f"{sym:12s} unmeasurable ({time.time()-t0:.0f}s)",
                  flush=True)
        pickle.dump({"result": res}, open(OUT / "closespread.pkl", "wb"))
    pickle.dump({"result": res, "raw": raw},
                open(OUT / "closespread.pkl", "wb"), protocol=5)


if __name__ == "__main__":
    main()

# ruff: noqa: SIM115
"""P904 — the session panel. One record per instrument-session.

Prices at the registered window boundaries are read from the 5-minute
tape by clock, never by guess: bar k covers minute 570+5k to 575+5k, so
the price AT a boundary T is the close of the bar ending at T. A
boundary price is shared by the window ending there and the window
starting there; no bar's high, low or close enters two windows
otherwise (P903 SEPARATION; AMENDMENT_1 D6 removes the one shared price
the reversal test had).

Forcing variables are known before the target starts:
  * |r(day)| trailing quintile: rank among the previous 250 sessions;
  * dsigma: from closes up to t-1 (AMENDMENT_1 clarification);
  * MA flips: signals at the close of t-1.
Nothing here relates a predictor to a target.
"""
import math
import pickle
import sys
from bisect import bisect_left
from datetime import date
from pathlib import Path

sys.path.insert(0, "apps/core/scripts/research/p834")
import grid as G  # noqa: N812

SCRATCH = Path("/tmp/claude-0/-home-user-AURUM-THE-ZENNIN-/"
               "d7f259bd-ec65-5fec-8a7d-ef324817a537/scratchpad")
OUT = SCRATCH / "p904"
PRIMARY = ("ES.F", "NQ.F", "SPY", "QQQ", "IWM", "DIA")
CONTROLS = ("GC.F", "SI.F", "GLD", "SLV", "TLT")
TRANSFER = ("US2000/USD", "US30/USD", "SPX500/USD", "NAS100/USD")
ALL = PRIMARY + CONTROLS + TRANSFER
LOOKBACK = 250


def at(minutes, closes, t):
    """Close of the bar ending at clock minute t (bar starting t-step)."""
    step = minutes[1] - minutes[0]
    i = bisect_left(minutes, t - step)
    if i < len(minutes) and minutes[i] == t - step:
        return closes[i]
    return None


def lr(a, b):
    return math.log(b / a) if a and b and a > 0 and b > 0 else None


def trailing_q(hist, x):
    if len(hist) < 60:
        return None
    return min(4, int(5 * sum(1 for y in hist if y < x) / len(hist)))


def third_friday(y, m):
    d = date(y, m, 1)
    first_fri = 1 + (4 - d.weekday()) % 7
    return date(y, m, first_fri + 14).isoformat()


def build(sym, step):
    sess = G.sessions_for(sym, 1 if step == 1 else 30)
    rows = []
    for s in sess:
        m, c = list(s.minute), list(s.c)
        o0 = s.o[0]
        p = {t: at(m, c, t) for t in (600, 690, 720, 900, 930, 955, 960)}
        if None in (p[930], p[960], p[900]) or o0 <= 0:
            continue
        rec = {
            "day": s.day, "weekday": date.fromisoformat(s.day).weekday(),
            "o0": o0, "close": p[960],
            "hi": max(s.h), "lo": min(s.l),
            "r_day": lr(o0, p[930]), "r_close": lr(p[930], p[960]),
            "x_pre": lr(o0, p[900]), "r_pre": lr(p[900], p[930]),
            "x_mid": lr(o0, p[690]), "r_mid": lr(p[690], p[720]),
            "r_c2": lr(p[930], p[955]), "p1000": p[600],
        }
        if s.v is not None and len(s.v) == len(c):
            vt = sum(s.v)
            vc = sum(v for mm, v in zip(m, s.v, strict=True) if mm >= 930)
            rec["vshare"] = vc / vt if vt > 0 else None
        rows.append(rec)
    # cross-session quantities, in tape order
    hist_abs, closes = [], []
    sig20 = []
    for i, r in enumerate(rows):
        r["q_abs"] = (trailing_q(hist_abs, abs(r["r_day"]))
                      if r["r_day"] is not None else None)
        if r["r_day"] is not None:
            hist_abs.append(abs(r["r_day"]))
            if len(hist_abs) > LOOKBACK:
                del hist_abs[0]
        # next-session quantities (consecutive sessions only)
        nxt = rows[i + 1] if i + 1 < len(rows) else None
        gap = ((date.fromisoformat(nxt["day"]) - date.fromisoformat(r["day"])).days
               if nxt else 99)
        r["r_next"] = (lr(r["close"], nxt["p1000"])
                       if nxt and gap <= 4 else None)
        prev = rows[i - 1] if i > 0 else None
        pgap = ((date.fromisoformat(r["day"]) - date.fromisoformat(prev["day"])).days
                if prev else 99)
        r["r_cc"] = lr(prev["close"], r["close"]) if prev and pgap <= 4 else None
        closes.append(r["close"])
        # forward close-to-close returns from this close
        for k in (4, 5):
            j = i + k
            r[f"y{k}"] = lr(r["close"], rows[j]["close"]) if j < len(rows) else None
        # realised vol at close i from 20 returns ending at i
        if i >= 20:
            rets = [math.log(closes[j] / closes[j - 1]) for j in range(i - 19, i + 1)]
            mu = sum(rets) / 20
            sig20.append(math.sqrt(sum((x - mu) ** 2 for x in rets) / 19))
        else:
            sig20.append(None)
    for i, r in enumerate(rows):
        # dsigma known at close i-1: sig20(i-1) - sig20(i-2)
        a = sig20[i - 1] if i >= 1 else None
        b = sig20[i - 2] if i >= 2 else None
        ds = (a - b) if a is not None and b is not None else None
        r["dsig_raw"] = ds
    for i, r in enumerate(rows):
        ds = r["dsig_raw"]
        h = [x for x in (rr["dsig_raw"] for rr in rows[max(0, i - LOOKBACK):i])
             if x is not None]
        if ds is None or len(h) < 60:
            r["dsig"] = None
            r["q_dsig"] = None
            continue
        mu = sum(h) / len(h)
        sd = math.sqrt(sum((x - mu) ** 2 for x in h) / (len(h) - 1))
        r["dsig"] = ds / sd if sd > 0 else None
        ah = [abs(x) for x in h]
        r["q_dsig"] = min(4, int(5 * sum(1 for y in ah if y < abs(ds)) / len(ah)))
    # MA flips at close i-1 (signal_k(t) = sign(C_t - MA_k(t)))
    sigs = []
    for i in range(len(rows)):
        cur = {}
        for k in (20, 50, 100, 200):
            if i + 1 >= k:
                ma = sum(closes[i - k + 1:i + 1]) / k
                cur[k] = 1 if closes[i] > ma else -1
        sigs.append(cur)
    for i, r in enumerate(rows):
        net = None
        if i >= 2:
            a, b = sigs[i - 1], sigs[i - 2]
            ks = [k for k in (20, 50, 100, 200) if k in a and k in b]
            if len(ks) == 4:
                net = sum(a[k] for k in ks if a[k] != b[k])
        r["net_flip"] = net
        r["net_flip_lag5"] = rows[i - 5]["net_flip"] if i >= 5 and "net_flip" in rows[i - 5] else None
    # calendar: month-end and expiry, on this instrument's own sessions
    by_month = {}
    for i, r in enumerate(rows):
        by_month.setdefault(r["day"][:7], []).append(i)
    for idx in by_month.values():
        last = idx[-1]
        for i in idx:
            rows[i]["me_a"] = 1 if i == last - 5 else 0     # window close T-5 -> close T-1
            rows[i]["me_b"] = 1 if i == last - 1 else 0     # T-1 -> 3rd next
        ym = rows[idx[0]]["day"][:7]
        y, mo = int(ym[:4]), int(ym[5:])
        tf = third_friday(y, mo)
        exp_i = max((i for i in idx if rows[i]["day"] <= tf), default=None)
        q = mo in (3, 6, 9, 12)
        for i in idx:
            rows[i]["quarter_month"] = 1 if q else 0
            rows[i]["year_end"] = 1 if mo == 12 else 0
        if exp_i is None:
            continue
        rows[exp_i]["expiry"] = 1
        for j in range(max(0, exp_i - 4), exp_i + 1):
            rows[j]["cycle"] = "before"
        for j in range(exp_i + 1, min(len(rows), exp_i + 6)):
            rows[j]["cycle"] = "after"
        # I1(a): expiry Friday and the Thursday before (sessions)
        rows[exp_i]["pin"] = 1
        if exp_i >= 1:
            rows[exp_i - 1]["pin"] = 1
        # I1(b): window from the close 5 sessions before expiry
        if exp_i >= 5:
            rows[exp_i - 5]["exp_week"] = 1
    for r in rows:
        r["range"] = math.log(r["hi"] / r["lo"]) if r["lo"] > 0 else None
        r.setdefault("expiry", 0)
        r.setdefault("pin", 0)
        r.setdefault("exp_week", 0)
        r.setdefault("cycle", None)
    return rows


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    panel = {}
    for sym in ALL:
        panel[sym] = build(sym, 5)
        print(f"{sym:12s} {len(panel[sym]):5d} sessions "
              f"{panel[sym][0]['day']} -> {panel[sym][-1]['day']}", flush=True)
    res = {}
    for sym in ("ES.F", "NQ.F"):
        res[sym] = build(sym, 1)
        print(f"{sym:12s} 1-minute {len(res[sym]):5d} sessions", flush=True)
    pickle.dump({"panel": panel, "panel_1m": res},
                open(OUT / "panel.pkl", "wb"), protocol=5)


if __name__ == "__main__":
    main()

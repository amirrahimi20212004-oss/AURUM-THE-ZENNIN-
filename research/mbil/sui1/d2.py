"""SUI-1 D2 evaluation library (SUI1_D2_EXECUTION_SPEC.md). Pure functions over FROZEN engine outputs; never imported
by the engine / state / transition modules. No definition, threshold or metric is changed here."""
from __future__ import annotations

import math
from collections import Counter, defaultdict

import numpy as np

from . import engine as EN
from . import retro as RT
from .availability import RecordStore, SideStore
from .sessions import BC, eval_times_ns, is_included

TYPES = ("C->E", "B->D")
STATUSES = ("CONFIRMED", "FAILED_REVERTED", "FAILED_OTHER", "CENSORED")
SEED = 20261119


def _child(i: int) -> np.random.Generator:
    return np.random.default_rng(np.random.SeedSequence(SEED).spawn(i + 1)[i])


# ------------------------------------------------------------------ sessions
def session_list(df) -> list[dict]:
    S = BC.build_sessions(df)
    out = []
    for d in sorted(S):
        out.append(dict(S[d], date=d))
    return out


def evaluation_set(sessions: list[dict]) -> tuple[set, dict]:
    """Included sessions with >= 20 prior included sessions; plus exclusion counts."""
    inc_seen, ev, reasons = 0, set(), Counter()
    for s in sessions:
        lab = str(s["date"].date())
        if s["n_bars"] < 380:
            reasons["short_session"] += 1
        elif s["multi_contract"]:
            reasons["intra_session_contract_change"] += 1
        elif inc_seen < 20:
            reasons["no_baseline"] += 1
        else:
            ev.add(lab)
        if is_included(s):
            inc_seen += 1
    return ev, dict(total=len(sessions), included=sum(is_included(s) for s in sessions), evaluation=len(ev), **reasons)


def vol_strata(sessions: list[dict]) -> dict:
    S = {s["date"]: s for s in sessions}
    days = sorted(S)
    inc = {d: is_included(S[d]) for d in days}
    U = BC.vol_units(S, days, inc)
    hist, out = [], {}
    for d in days:
        if not inc[d] or d not in U:
            out[str(d.date())] = "insufficient"
            continue
        u30 = U[d][0]
        if len(hist) >= 250:
            ratio = u30 / float(np.median(hist[-250:]))
            out[str(d.date())] = "low" if ratio < 0.80 else ("high" if ratio > 1.25 else "normal")
        else:
            out[str(d.date())] = "insufficient"
        hist.append(u30)
    return out


# ------------------------------------------------------------------ metrics
def candidates(recs: list[dict], ev: set) -> list[dict]:
    term = {r["candidate_id"]: r for r in recs if r["kind"] == "TRANSITION" and r["version"] == 1}
    out = []
    for r in recs:
        if r["kind"] == "TRANSITION" and r["version"] == 0 and r["session"] in ev:
            t = term.get(r["candidate_id"])
            out.append(dict(id=r["candidate_id"], type=r["type"], session=r["session"], t1=r["t1_b"], sign=r["sign"],
                            status=t["status"] if t else "NO_TERMINAL", t2=t["b"] if t else None,
                            duration=t.get("duration") if t else None))
    return out


def per_session_changes(recs: list[dict], ev: set) -> dict:
    by = defaultdict(list)
    for r in recs:
        if r["kind"] == "STATE" and r["session"] in ev:
            by[r["session"]].append(r)
    out = {}
    for s, st in by.items():
        st.sort(key=lambda r: r["b"])
        row = {}
        for dim in ("vol_change", "directionality"):
            for kind in ("confirmed", "raw"):
                row[f"{dim}_{kind}"] = sum(st[b][f"{dim}_{kind}"] != st[b - 1][f"{dim}_{kind}"] for b in range(1, len(st)))
        out[s] = row
    return out


def resample_counts(n: int, rng, B: int = 10_000) -> np.ndarray:
    """B x n session-resample count matrix (each row: n draws with replacement)."""
    return rng.multinomial(n, np.full(n, 1.0 / n), size=B).astype(np.int32)


def boot_ci(num: np.ndarray, den: np.ndarray | None, cnt: np.ndarray, scale: float = 1.0):
    """Percentile CI of sum(num)/sum(den) (or mean(num) if den is None) over the shared session resamples `cnt`."""
    n = len(num)
    if n == 0:
        return None
    sn = cnt @ num
    sd = cnt @ den if den is not None else np.full(cnt.shape[0], n)
    with np.errstate(invalid="ignore", divide="ignore"):
        v = sn / sd * scale
    v = v[np.isfinite(v)]
    return [float(np.quantile(v, 0.025)), float(np.quantile(v, 0.975))] if len(v) else None


def cell_metrics(cands: list[dict], changes: dict, ev: set, t0: dict, typ: str, cnt: np.ndarray) -> dict:
    sess = sorted(ev)
    idx = {s: i for i, s in enumerate(sess)}
    n = len(sess)
    c = [x for x in cands if x["type"] == typ]
    st = Counter(x["status"] for x in c)
    conf = np.zeros(n)
    resolved = np.zeros(n)
    rev = np.zeros(n)
    lat_sum, lat_n = np.zeros(n), np.zeros(n)
    d_ok, d_n = np.zeros(n), np.zeros(n)
    delays = []
    for x in c:
        i = idx[x["session"]]
        if x["status"] in ("CONFIRMED", "FAILED_REVERTED", "FAILED_OTHER"):
            resolved[i] += 1
        if x["status"] == "FAILED_REVERTED":
            rev[i] += 1
        if x["status"] == "CONFIRMED":
            conf[i] += 1
            lat_sum[i] += x["duration"]
            lat_n[i] += 1
            t = t0.get(x["id"])
            if t is not None:
                dl = x["t1"] - t
                delays.append(dl)
                d_n[i] += 1
                d_ok[i] += dl <= 2
    dim = "vol_change" if typ == "C->E" else "directionality"
    chg = np.array([changes.get(s, {}).get(f"{dim}_confirmed", 0) for s in sess], float)
    chg_raw = np.array([changes.get(s, {}).get(f"{dim}_raw", 0) for s in sess], float)
    lat = [x["duration"] for x in c if x["status"] == "CONFIRMED"]
    n_conf = int(st.get("CONFIRMED", 0))
    m6_med = float(np.median(delays)) if delays else None
    m6_share = float(np.mean(np.array(delays) <= 2)) if delays else None
    return dict(
        sessions=n, candidates=len(c), status_counts={k: int(st.get(k, 0)) for k in STATUSES + ("NO_TERMINAL",)},
        per_100_sessions={k: 100 * st.get(k, 0) / n for k in STATUSES},
        M2_confirmation_rate=(n_conf / resolved.sum() if resolved.sum() else None),
        M2_ci=boot_ci(conf, resolved, cnt=cnt),
        M3_false_alarms_per_100=100 * rev.sum() / n, M3_ci=boot_ci(rev, None, cnt=cnt, scale=100),
        M4_confirmed_changes_per_session=float(chg.mean()), M4_ci=boot_ci(chg, None, cnt=cnt),
        M4_raw_changes_per_session=float(chg_raw.mean()),
        M5_latency_mean=(float(np.mean(lat)) if lat else None), M5_latency_median=(float(np.median(lat)) if lat else None),
        M5_latency_dist={str(k): int(v) for k, v in sorted(Counter(lat).items())}, M5_ci=boot_ci(lat_sum, lat_n, cnt=cnt),
        M6_delay_n=len(delays), M6_t0_na=n_conf - len(delays), M6_median=m6_med, M6_share_le2=m6_share,
        M6_share_ci=boot_ci(d_ok, d_n, cnt=cnt),
        M6_dist={str(k): int(v) for k, v in sorted(Counter(delays).items())},
        F2_sufficient=n_conf >= 100,
        F4_pass=(None if n_conf < 100 or m6_med is None else bool(m6_med <= 2 and m6_share >= 0.50)))


def by_year(cands, ev):
    out = defaultdict(lambda: defaultdict(Counter))
    nsess = Counter(s[:4] for s in ev)
    for x in cands:
        out[x["type"]][x["session"][:4]][x["status"]] += 1
    return {t: {y: dict(sessions=nsess[y], **{k: int(v[k]) for k in STATUSES}) for y, v in sorted(ys.items())}
            for t, ys in out.items()}


def by_stratum(cands, strata):
    out = defaultdict(lambda: defaultdict(Counter))
    for x in cands:
        out[x["type"]][strata.get(x["session"], "insufficient")][x["status"]] += 1
    return {t: {k: dict(v) for k, v in d.items()} for t, d in out.items()}


def quality(recs, ev):
    st = [r for r in recs if r["kind"] == "STATE" and r["session"] in ev]
    n = len(st)
    return dict(evaluations=n, low_quality=sum("LOW_QUALITY" in r["quality_flags"] for r in st) / n,
                invalid_bar=sum(not r["valid"] for r in st) / n)


def signals(recs, ev):
    out = defaultdict(Counter)
    for r in recs:
        if r["kind"] == "SIGNAL" and r["session"] in ev:
            out[r["type"]][r["disposition"]] += 1
    return {k: dict(v) for k, v in out.items()}


def reversions(recs, cands, ev):
    out = {}
    for t in TYPES:
        rv = [r for r in recs if r["kind"] == "REVERSION" and r["type"] == t and r["session"] in ev]
        nc = sum(1 for x in cands if x["type"] == t and x["status"] == "CONFIRMED")
        d = [r["delay"] for r in rv]
        out[t] = dict(count=len(rv), share_of_confirmed=(len(rv) / nc if nc else None),
                      delay_median=(float(np.median(d)) if d else None))
    return out


def t1_by_bar(cands):
    out = defaultdict(Counter)
    for x in cands:
        out[x["type"]][x["t1"]] += 1
    return {t: {str(b): int(c[b]) for b in range(13)} for t, c in out.items()}


# ------------------------------------------------------------------ F1 truncation
def mask_after(sess: dict, b: int) -> dict:
    s = dict(sess)
    cut = 30 * (b + 1)
    for k in ("o", "h", "l", "c"):
        a = np.array(s[k], dtype=float)
        a[cut:] = np.nan
        s[k] = a
    return s


def truncation_check(sessions: list[dict], full: list[dict], label: str, picks: list[int]) -> dict:
    avail = np.array([r["available_time"] for r in full], dtype=np.int64)
    mism, total, examples = 0, 0, []
    for i in picks:
        ts = eval_times_ns(sessions[i]["date"])
        for b in range(13):
            T = int(ts[b])
            tr = EN.run(sessions[:i] + [mask_after(sessions[i], b)], instrument="NQ", segment=label, upto=(i, b))
            n_full = int(np.searchsorted(avail, T, "right")) if np.all(np.diff(avail) >= 0) else int((avail <= T).sum())
            ok = len(tr) == n_full and tr == full[:n_full] and all(r["available_time"] <= T for r in tr)
            if not ok:
                from .availability import canon
                f = sorted(canon(r) for r in full if r["available_time"] <= T)
                ok = sorted(canon(r) for r in tr) == f and all(r["available_time"] <= T for r in tr)
            total += 1
            if not ok:
                mism += 1
                if len(examples) < 5:
                    examples.append(dict(session=str(sessions[i]["date"].date()), b=b, n_trunc=len(tr), n_full=n_full))
    return dict(truncations=total, mismatches=mism, examples=examples)


# ------------------------------------------------------------------ F6 leakage on real outputs
def mutation_check(sessions, label, recs, rng) -> dict:
    h1 = RecordStore("a").extend(recs).seal().content_hash()
    side_r, side_o = SideStore("retro"), SideStore("outcomes")
    n_retro = RT.compute(recs, side_r)
    for j in range(20):
        side_r.add(dict(kind="RETRO_T0", candidate_id=f"inj{j}", t0_b=int(rng.integers(0, 13)), label="INJECTED"))
        side_o.add(dict(kind="OUTCOME", value=float(rng.normal()), label="INJECTED"))
    h2 = RecordStore("b").extend(EN.run(sessions, instrument="NQ", segment=label)).seal().content_hash()
    last = max(r["available_time"] for r in recs)
    return dict(hash_identical=h1 == h2, retro_rows=n_retro, side_rows_visible_as_of_last=len(side_r.as_of(last)) + len(side_o.as_of(last)))


# ------------------------------------------------------------------ M8 agreement
def project(r: dict) -> str:
    """ADR v1.1 §2 projection of confirmed values + stability onto the governed taxonomy."""
    v, d = r["vol_change_confirmed"], r["directionality_confirmed"]
    if "transitioning" in (r["stability_vol_change"], r["stability_directionality"]):
        return "transition"
    if "insufficient_data" in (v, d):
        return "uncertain"
    if d in ("directional_up", "directional_down"):
        side = "bull" if d == "directional_up" else "bear"
        return f"{side}_expansion" if v == "expanding" else f"{side}_trend"
    if d == "balanced":
        return "compression" if v == "contracting" else "balanced_range"
    return "uncertain"


def governed_label(window: list[dict]) -> tuple[str, str]:
    import sys
    from datetime import datetime, timezone
    from decimal import Decimal
    from pathlib import Path
    root = Path(__file__).resolve().parents[3]
    for p in (root / "apps/core/src", root / "packages/contracts/src"):
        if str(p) not in sys.path:
            sys.path.insert(0, str(p))
    from aurum_contracts import Price
    from aurum_core.intelligence import features as GF
    from aurum_core.intelligence import regime as GR
    from aurum_core.marketdata.market_view import ServedCandle
    if len(window) < 600:
        return "uncertain", "INSUFFICIENT_HISTORY"
    w = window[-600:]
    if not all(r["valid"] and r["bar_o"] for r in w):
        return "uncertain", "INVALID_BAR_IN_WINDOW"
    t0 = datetime(2000, 1, 1, tzinfo=timezone.utc)
    px = lambda x: Price(mantissa=int(round(x * 1_000_000)), scale=6)  # noqa: E731
    cs = [ServedCandle(candle_id=f"{r['session']}:{r['b']}", instrument="NQ", timeframe="30m", open=px(r["bar_o"]),
                       high=px(r["bar_h"]), low=px(r["bar_l"]), close=px(r["bar_c"]), open_time=t0, close_time=t0) for r in w]
    feats = dict(true_range=GF.true_range(cs), atr=GF.average_true_range(cs, period=14),
                 rolling_range=GF.rolling_range(cs, lookback=20), ema_close=GF.ema_close(cs, period=50, burn_in_multiple=12))
    bad = [n for n, f in feats.items() if f.status != "OK"]
    if bad:
        return "uncertain", "INSUFFICIENT_DATA:" + ",".join(bad)
    dec = {n: f.value.to_decimal() for n, f in feats.items()}
    if dec["atr"] <= 0:
        return "uncertain", "ATR_NON_POSITIVE"
    raw = GR._classify_raw(GR._Inputs(close_price=GF._price_to_decimal(cs[-1].close), atr=dec["atr"],
                                      true_range=dec["true_range"], rolling_range=dec["rolling_range"],
                                      ema_close_1h=dec["ema_close"], rolling_data_availability=Decimal(1)))
    return str(raw.regime), "OK"


def m8(recs: list[dict], ev: set, rng, n: int = 2000) -> dict:
    st = [r for r in recs if r["kind"] == "STATE"]
    chain_pos = defaultdict(list)
    for j, r in enumerate(st):
        chain_pos[r["chain_id"]].append(j)
    pos_in_chain = {}
    for cid, js in chain_pos.items():
        for p, j in enumerate(js):
            pos_in_chain[j] = (cid, p)
    elig = [j for j, r in enumerate(st) if r["session"] in ev]
    pick = sorted(rng.choice(len(elig), size=min(n, len(elig)), replace=False))
    tab, reasons = Counter(), Counter()
    for k in pick:
        j = elig[k]
        cid, p = pos_in_chain[j]
        js = chain_pos[cid][max(0, p - 599):p + 1]
        g, why = governed_label([st[x] for x in js])
        reasons[why] += 1
        tab[(project(st[j]), g)] += 1
    total = sum(tab.values())
    both = {k: v for k, v in tab.items() if k[0] not in ("uncertain", "transition") and k[1] != "uncertain"}
    agree = sum(v for k, v in both.items() if k[0] == k[1])
    return dict(sampled=total, crosstab=[[a, b, c] for (a, b), c in sorted(tab.items())], governed_reasons=dict(reasons),
                agreement_where_both_labelled=(agree / sum(both.values()) if both else None),
                n_both_labelled=sum(both.values()), label="DIAGNOSTIC; governed engine applied to 30-min bars: UNVALIDATED adaptation")

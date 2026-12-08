"""SUI-2 v1.0: generator-level DERIVATION of synthetic expected results (written before any SUI-2 engine code exists).

This is a compact, engine-independent DERIVATION MODEL of the frozen SUI-2 rules (SUI2_PREREGISTRATION.md §2-§5),
run on bars produced by the FROZEN SUI-1 generator (sui1/synth.minutes, imported unchanged). It is not the SUI-2
engine; the future engine will be checked against these derived values. Synthetic only; no market data; runs under the
D1 isolation hook. Derivation seed 20261121 (gate seed reserved: 20261122; SUI-1 seeds 20261119/20 never reused).
Output: out_derivations/sui2_derivations.json (write-once).
"""
from __future__ import annotations

import json
import math
import sys
from collections import Counter
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from sui1 import guards as G  # noqa: E402
from sui1 import synth as SY  # noqa: E402  (frozen generator)

OUT = HERE / "out_derivations_v2"   # v2: owner decision C_DIR = 3 (run 1 with C_DIR = 6 preserved in out_derivations/)
SEED = 20261121
N13 = 13
LO, HI, DDIR, DBAL, FTHR = 0.70, 1.50, 2.0, 0.5, 2.0
C_VOL, C_DIR, SRC_WIN = 3, 3, 13   # owner decision 2026-11-19: directional window 3 (session-local state)


# ------------------------------------------------------------------ generator-level bars
def bars(rng, v_rows, mu_rows):
    m = SY.minutes(rng, v_rows, mu_rows)
    n = v_rows.shape[0]
    h = m["h"].reshape(n, N13, 30).max(2)
    lo = m["l"].reshape(n, N13, 30).min(2)
    o = m["o"].reshape(n, N13, 30)[:, :, 0]
    c = m["c"].reshape(n, N13, 30)[:, :, -1]
    return np.log(h / lo), np.log(c / o)


def make(rng, reps, scen_v, scen_mu=None, nbase=20):
    """reps replicates of (nbase null baseline sessions + scenario rows). Returns list of (rho rows, r rows, sd)."""
    scen_v = np.atleast_2d(scen_v)
    ns = scen_v.shape[0]
    scen_mu = np.zeros_like(scen_v) if scen_mu is None else np.atleast_2d(scen_mu)
    out = []
    chunk = max(1, 4000 // (nbase + ns))
    for start in range(0, reps, chunk):
        k = min(chunk, reps - start)
        v = np.tile(np.vstack([np.ones((nbase, N13)), scen_v]), (k, 1))
        mu = np.tile(np.vstack([np.zeros((nbase, N13)), scen_mu]), (k, 1))
        lr, r = bars(rng, v, mu)
        lr, r = lr.reshape(k, nbase + ns, N13), r.reshape(k, nbase + ns, N13)
        for j in range(k):
            rows = []
            for i in range(nbase, nbase + ns):
                med = np.median(lr[j, i - 20:i], axis=0)
                sd = r[j, i - 20:i].std(axis=0, ddof=1)
                rows.append((lr[j, i] / med, r[j, i], sd))
            out.append(rows)
    return out


# ------------------------------------------------------------------ derivation model of the frozen rules
def raw_v(S):
    return "I" if S is None else ("C" if S <= LO else ("E" if S >= HI else "N"))


def raw_d(D):
    if D is None:
        return "I"
    return "U" if D >= DDIR else ("W" if D <= -DDIR else ("B" if abs(D) <= DBAL else "M"))


def confirm(raw):
    conf = []
    for b, x in enumerate(raw):
        conf.append("I" if b == 0 else (x if x == raw[b - 1] else conf[b - 1]))
    return conf


def session(rho, r, sd, w=4):
    """One session, session-local (prereg §2.3). Returns state arrays and lifecycle records."""
    S = [float(np.median(rho[b - w + 1:b + 1])) if b >= w - 1 else None for b in range(N13)]
    D = [float(r[b - 5:b + 1].sum() / math.sqrt((sd[b - 5:b + 1] ** 2).sum())) if b >= 5 else None for b in range(N13)]
    F = [float((r[b - 1] + r[b]) / math.sqrt(sd[b - 1] ** 2 + sd[b] ** 2)) if b >= 1 else None for b in range(N13)]
    rv, rd = [raw_v(x) for x in S], [raw_d(x) for x in D]
    cv, cd = confirm(rv), confirm(rd)
    recs = []
    fam = {"VOLUP": None, "VOLDOWN": None, "DIRON": None, "DIROFF": None}
    watch = []

    def emit(**k):
        recs.append(k)

    def ce_source(b):
        win = cv[max(0, b - SRC_WIN):b]
        js = [j for j, x in enumerate(win) if x == "C"]
        return bool(js) and "E" not in win[js[-1] + 1:]

    def bd_source(b):
        win = cd[max(0, b - SRC_WIN):b]
        js = [j for j, x in enumerate(win) if x == "B"]
        return bool(js) and not any(x in ("U", "W") for x in win[js[-1] + 1:])

    for b in range(N13):
        closed = set()
        # 2. decisions for open candidates
        for f, c in list(fam.items()):
            if c is None:
                continue
            t = c["type"]
            val = cv[b] if f in ("VOLUP", "VOLDOWN") else cd[b]
            hit = {"C->E": val == "E", "N->E": val == "E", "E->N": val in ("N", "C"),
                   "B->D": val == ("U" if c["sign"] > 0 else "W"), "D->B": val == "B"}[t]
            if hit:
                st = "CONFIRMED" if t != "E->N" else ("CONFIRMED_NEUTRAL" if val == "N" else "CONFIRMED_CONTRACTED")
            elif b == c["t1"] + c["C"]:
                if val == "I":
                    st = "CENSORED_DATA"
                elif t == "C->E":
                    st = {"N": "NORMALISED", "C": "FAILED_REVERTED"}[val]
                elif t == "N->E":
                    st = {"N": "FAILED_REVERTED", "C": "FAILED_CONTRACTED"}[val]
                elif t == "E->N":
                    st = "FAILED_REEXPANDED"
                elif t == "B->D":
                    st = {"B": "FAILED_REVERTED", "M": "NORMALISED"}.get(val, "OPPOSITE")
                else:
                    same = "U" if c["sign"] > 0 else "W"
                    st = "NORMALISED" if val == "M" else ("FAILED_RESUMED" if val == same else "REVERSED")
            else:
                continue
            emit(kind="T", type=t, t1=c["t1"], b=b, status=st, sign=c["sign"], late=c["late"], tclass=c.get("tclass"))
            if st.startswith("CONFIRMED"):
                watch.append(dict(c, t2=b))
            fam[f] = None
            closed.add(f)
        # 3. triggers
        vol_trig = rho[b] >= HI
        if vol_trig:
            if fam["VOLUP"] is not None or "VOLUP" in closed:
                emit(kind="S", fam="VOLUP", b=b, disp="SUPPRESSED_CANDIDATE_OPEN")
            elif b >= 1 and ce_source(b):
                fam["VOLUP"] = dict(type="C->E", t1=b, C=C_VOL, sign=0, late=b + C_VOL > 12)
                emit(kind="S", fam="VOLUP", b=b, disp="OPENED_C->E")
            elif b >= 1 and cv[b - 1] == "N":
                fam["VOLUP"] = dict(type="N->E", t1=b, C=C_VOL, sign=0, late=b + C_VOL > 12)
                emit(kind="S", fam="VOLUP", b=b, disp="OPENED_N->E")
            elif b >= 1 and cv[b - 1] == "E":
                emit(kind="S", fam="VOLUP", b=b, disp="IN_TARGET_STATE")
            else:
                emit(kind="S", fam="VOLUP", b=b, disp="NO_SOURCE")
        if b >= 1 and cv[b - 1] == "E" and rv[b] in ("N", "C"):
            if fam["VOLDOWN"] is not None or "VOLDOWN" in closed:
                emit(kind="S", fam="VOLDOWN", b=b, disp="SUPPRESSED_CANDIDATE_OPEN")
            else:
                fam["VOLDOWN"] = dict(type="E->N", t1=b, C=C_VOL, sign=0, late=b + C_VOL > 12)
                emit(kind="S", fam="VOLDOWN", b=b, disp="OPENED_E->N")
        if F[b] is not None and abs(F[b]) >= FTHR:
            if fam["DIRON"] is not None or "DIRON" in closed:
                emit(kind="S", fam="DIRON", b=b, disp="SUPPRESSED_CANDIDATE_OPEN")
            elif bd_source(b):
                fam["DIRON"] = dict(type="B->D", t1=b, C=C_DIR, sign=1 if F[b] > 0 else -1, late=b + C_DIR > 12)
                emit(kind="S", fam="DIRON", b=b, disp="OPENED_B->D")
            else:
                emit(kind="S", fam="DIRON", b=b, disp="NO_SOURCE")
        if b >= 1 and cd[b - 1] in ("U", "W") and F[b] is not None:
            s = 1 if cd[b - 1] == "U" else -1
            if s * F[b] <= 0:
                tclass = "OPPOSITE_MOVE" if s * F[b] <= -FTHR else "NO_CONTINUATION"
                if fam["DIROFF"] is not None or "DIROFF" in closed:
                    emit(kind="S", fam="DIROFF", b=b, disp="SUPPRESSED_CANDIDATE_OPEN", tclass=tclass)
                else:
                    fam["DIROFF"] = dict(type="D->B", t1=b, C=C_DIR, sign=s, late=b + C_DIR > 12, tclass=tclass)
                    emit(kind="S", fam="DIROFF", b=b, disp="OPENED_D->B", tclass=tclass)
        # 4. post-terminal events (first occurrence each)
        for wv in watch:
            if wv["t2"] >= b:
                continue
            t = wv["type"]
            val = cv[b] if t in ("C->E", "N->E", "E->N") else cd[b]
            src = {"C->E": "C", "N->E": "N", "E->N": "E", "B->D": "B", "D->B": wv["sign"] > 0 and "U" or "W"}[t]
            if val == src and not wv.get("rev"):
                wv["rev"] = True
                emit(kind="P", type=t, b=b, event="REVERTED_AFTER_CONFIRMATION")
            if t in ("C->E", "N->E") and val == "N" and not wv.get("norm"):
                wv["norm"] = True
                emit(kind="P", type=t, b=b, event="NORMALISED_AFTER_CONFIRMATION")
            if t == "B->D" and val == "M" and not wv.get("norm"):
                wv["norm"] = True
                emit(kind="P", type=t, b=b, event="NORMALISED_AFTER_CONFIRMATION")
        # 5. session end
        if b == 12:
            for f, c in fam.items():
                if c is not None:
                    emit(kind="T", type=c["type"], t1=c["t1"], b=12, status="CENSORED_SESSION_END", sign=c["sign"],
                         late=c["late"], tclass=c.get("tclass"))
                    fam[f] = None
    return dict(S=S, D=D, F=F, rv=rv, rd=rd, cv=cv, cd=cd, recs=recs)


def first_cand(out, fam_prefix, bmin=0):
    for r in out["recs"]:
        if r["kind"] == "S" and r["disp"].startswith("OPENED") and r["fam"] == fam_prefix and r["b"] >= bmin:
            return r
    return None


def terminal(out, t1, typ):
    for r in out["recs"]:
        if r["kind"] == "T" and r["t1"] == t1 and r["type"] == typ:
            return r
    return None


# ------------------------------------------------------------------ helpers
def share(x):
    x = np.asarray(x, float)
    return dict(p=float(x.mean()) if len(x) else None, n=int(len(x)))


def v_row(vals):
    return np.array(vals, float)


SIG_BAR = SY.bar_sigma(np.arange(N13))          # sigma * m_b * sqrt(30)


def drift(b_from, b_to, k):
    mu = np.zeros(N13)
    mu[b_from:b_to + 1] = k * SIG_BAR[b_from:b_to + 1] / 30
    return mu


# ------------------------------------------------------------------ scenarios
def scen_ce(rng, n, w=4):
    a, b_, c, lat = [], [], [], []
    for rows in make(rng, n, v_row([0.5] * 6 + [3] * 7)):
        o = session(*rows[0], w=w)
        a.append(o["cv"][5] == "C")
        fc = first_cand(o, "VOLUP")
        b_.append(fc is not None and fc["disp"] == "OPENED_C->E" and fc["b"] == 6)
        t = terminal(o, fc["b"], fc["disp"][7:]) if fc else None
        c.append(t is not None and t["status"] == "CONFIRMED")
        if t is not None and t["status"] == "CONFIRMED":
            lat.append(t["b"] - t["t1"])
    return dict(compression_at_b5=share(a), first_volup_ce_at_6=share(b_), confirmed=share(c),
                latency_median=(float(np.median(lat)) if lat else None))


def scen_ne(rng, n):
    a, b_ = [], []
    for rows in make(rng, n, v_row([1] * 6 + [3] * 7)):
        o = session(*rows[0])
        fc = first_cand(o, "VOLUP", 6)
        ok = fc is not None and fc["b"] == 6 and fc["disp"] == "OPENED_N->E"
        a.append(ok)
        t = terminal(o, 6, "N->E") if ok else None
        b_.append(t is not None and t["status"] == "CONFIRMED")
    return dict(first_volup_at_6_is_ne=share(a), ne_confirmed_given_ne_at_6=share([x for x, y in zip(b_, a) if y]))


def scen_spike_norm(rng, n):
    a, st = [], Counter()
    for rows in make(rng, n, v_row([0.5] * 6 + [5] + [1] * 6)):
        o = session(*rows[0])
        fc = first_cand(o, "VOLUP", 6)
        ok = fc is not None and fc["b"] == 6 and fc["disp"] == "OPENED_C->E"
        a.append(ok)
        if ok:
            st[terminal(o, 6, "C->E")["status"]] += 1
    tot = sum(st.values())
    return dict(ce_at_6=share(a), terminal_given_ce_at_6={k: v / tot for k, v in st.items()}, n_ce=tot)


def scen_en(rng, n):
    cond, a, b_ = 0, [], []
    for rows in make(rng, n, v_row([3] * 7 + [1] * 6)):
        o = session(*rows[0])
        if o["cv"][6] != "E":
            continue
        cond += 1
        fc = first_cand(o, "VOLDOWN", 7)
        ok = fc is not None and 7 <= fc["b"] <= 10
        a.append(ok)
        t = terminal(o, fc["b"], "E->N") if fc else None
        b_.append(t is not None and t["status"] in ("CONFIRMED_NEUTRAL", "CONFIRMED_CONTRACTED"))
    return dict(conditional_rate=cond / n, en_t1_in_7_10=share(a), en_confirmed=share(b_))


def scen_db(rng, n, second_drift):
    cond, a, st, tc = 0, [], Counter(), Counter()
    mu = drift(0, 6, 1.5) + drift(7, 12, second_drift)
    for rows in make(rng, n, np.ones(N13), mu):
        o = session(*rows[0])
        if o["cd"][6] != "U":
            continue
        cond += 1
        fc = first_cand(o, "DIROFF", 7)
        ok = fc is not None and 7 <= fc["b"] <= 9
        a.append(ok)
        if ok:
            st[terminal(o, fc["b"], "D->B")["status"]] += 1
            tc[fc["tclass"]] += 1
    tot = sum(st.values())
    return dict(conditional_rate=cond / n, db_t1_in_7_9_resolvable=share(a), terminal_given_resolvable={k: v / tot for k, v in st.items()},
                n_db=tot, trigger_class={k: v / tot for k, v in tc.items()})


def scen_bd(rng, n):
    cond, a, conf, sign = 0, [], [], []
    for rows in make(rng, n, np.ones(N13), drift(8, 12, 1.5)):
        o = session(*rows[0])
        win = o["cd"][max(0, 8 - SRC_WIN):8]
        js = [j for j, x in enumerate(win) if x == "B"]
        src = bool(js) and not any(x in ("U", "W") for x in win[js[-1] + 1:])
        blocked = any(r["kind"] == "S" and r["fam"] == "DIRON" and r["disp"] == "OPENED_B->D" and r["b"] < 8
                      and terminal(o, r["b"], "B->D")["b"] >= 8 for r in o["recs"])
        if not src or blocked:
            continue
        cond += 1
        fc = first_cand(o, "DIRON", 8)
        a.append(fc is not None and 8 <= fc["b"] <= 9)
        t = terminal(o, fc["b"], "B->D") if fc else None
        ok = t is not None and t["status"] == "CONFIRMED"
        conf.append(ok)
        if ok:
            sign.append(t["sign"] == 1)
    return dict(conditional_rate=cond / n, t1_in_8_9=share(a), confirmed=share(conf), sign_up=share(sign))


def scen_null(rng, reps, nsess, w=4):
    cnt = Counter()
    sess = 0
    for rows in make(rng, reps, np.ones((nsess, N13))):
        for rr in rows:
            o = session(*rr, w=w)
            sess += 1
            for r in o["recs"]:
                if r["kind"] == "T" and r["status"].startswith("CONFIRMED"):
                    cnt[r["type"]] += 1
    return dict(sessions=sess, confirmed_per_session={t: cnt[t] / sess for t in ("C->E", "N->E", "E->N", "B->D", "D->B")})


def scen_spike_w(rng, n, w):
    conf = []
    for rows in make(rng, n, v_row([0.5] * 7 + [5] + [0.5] * 5)):
        o = session(*rows[0], w=w)
        conf.append(any(r["kind"] == "T" and r["type"] in ("C->E", "N->E") and r["status"] == "CONFIRMED" for r in o["recs"]))
    return share(conf)


# ------------------------------------------------------------------ onset estimator (prereg §6)
PRE, POST, MINSEG = 8, 4, 3


def estimate(x):
    """x: 13 values on positions t1-8 .. t1+4. Returns (m*, interval min, interval max) with m the index of the first
    element of the second segment; segments >= 3 points; ties -> earliest; interval = {m: SSE <= SSE* + 3.84 s2}."""
    n = len(x)
    sse = {}
    for m in range(MINSEG, n - MINSEG + 1):
        a, c = x[:m], x[m:]
        sse[m] = float(((a - a.mean()) ** 2).sum() + ((c - c.mean()) ** 2).sum())
    ms = min(sse, key=lambda m: (sse[m], m))
    s2 = sse[ms] / (n - 2)
    I = [m for m in sse if sse[m] <= sse[ms] + 3.84 * s2]
    return ms, min(I), max(I)


def classify(d, width):
    if width > 3:
        return "AMBIGUOUS"
    return "EARLY" if d < 0 else ("ACCURATE" if d <= 2 else "LATE")


def scen_estimator(rng, n, kind):
    """Known onset at absolute position p = 13 + 3 (bar 3 of the second session) within two consecutive sessions;
    signal t1 = p + delta for delta in -2..5. Volatility: v 1 -> 3; direction: drift 0 -> 1.5 sigma_bar."""
    out = {}
    v = np.vstack([np.ones(N13), v_row([1] * 3 + [3] * 10)]) if kind == "vol" else np.ones((2, N13))
    mu = None if kind == "vol" else np.vstack([np.zeros(N13), drift(3, 12, 1.5)])
    data = make(rng, n, v, mu)
    p = 13 + 3
    for delta in range(-2, 6):
        t1 = p + delta
        cls, err, cover = Counter(), [], []
        for rows in data:
            if kind == "vol":
                x = np.concatenate([np.log(rows[0][0]), np.log(rows[1][0])])
            else:
                x = np.concatenate([rows[0][1] / rows[0][2], rows[1][1] / rows[1][2]])
            win = x[t1 - PRE:t1 + POST + 1]
            if len(win) != PRE + POST + 1:
                cls["NA_INCOMPLETE"] += 1
                continue
            ms, lo, hi = estimate(win)
            t0 = t1 - PRE + ms
            cls[classify(t1 - t0, hi - lo)] += 1
            err.append(abs(t0 - p) <= 1)
            cover.append(t1 - PRE + lo <= p <= t1 - PRE + hi)
        out[str(delta)] = dict(classes={k: v / n for k, v in cls.items()}, abs_err_le1=share(err), interval_coverage=share(cover))
    return out


# ------------------------------------------------------------------ M8 v2 computability (deterministic)
def m8_computability(n_sess=80, early_every=13, burn=600):
    valid_hist, comp, total = 0, 0, 0
    for i in range(n_sess):
        nvalid = 7 if (i + 1) % early_every == 0 else 13
        for b in range(13):
            if b < nvalid:
                valid_hist += 1
                if i >= 20:                       # evaluation-set sessions (baseline available)
                    total += 1
                    comp += valid_hist >= burn
    return dict(sessions=n_sess, early_close_every=early_every, evaluations=total, computable=comp,
                share=comp / total, first_computable_valid_bar=burn)


# ------------------------------------------------------------------ main
def main():
    if OUT.exists():
        raise SystemExit("write-once")
    G.frozen_hash_check()
    G.start_isolation()
    try:
        rng = np.random.default_rng(np.random.SeedSequence(SEED))
        N = 4000
        res = dict(seed=SEED, n_replicates=N)
        res["CE_onset_w4"] = scen_ce(rng, N)
        res["NE_onset"] = scen_ne(rng, N)
        res["CE_spike_normalisation"] = scen_spike_norm(rng, N)
        res["EN"] = scen_en(rng, N)
        res["DB_balance"] = scen_db(rng, N, 0.0)
        res["DB_reversal"] = scen_db(rng, N, -1.5)
        res["BD_onset"] = scen_bd(rng, N)
        res["null_w4"] = scen_null(rng, 1000, 40)
        variants = {}
        for w in (3, 4, 5):
            ce = res["CE_onset_w4"] if w == 4 else scen_ce(rng, N, w=w)
            nul = res["null_w4"] if w == 4 else scen_null(rng, 1000, 40, w=w)
            variants[str(w)] = dict(latency_median=ce["latency_median"], ce_confirmed=ce["confirmed"]["p"],
                                    null_volup_false_confirm=nul["confirmed_per_session"]["C->E"] + nul["confirmed_per_session"]["N->E"],
                                    spike_confirm=scen_spike_w(rng, N, w)["p"])
        ref = variants["4"]
        sel = {}
        for w in ("3", "5"):
            v = variants[w]
            sel[w] = bool(v["null_volup_false_confirm"] <= ref["null_volup_false_confirm"]
                          and v["latency_median"] <= ref["latency_median"] and v["spike_confirm"] <= ref["spike_confirm"])
        res["window_variants"] = dict(values=variants, adopt_if_rule_true=sel,
                                      decision=("keep w=4" if not any(sel.values()) else
                                                "variant satisfies the rule: owner approval required before adoption"))
        res["estimator_vol"] = scen_estimator(rng, 2000, "vol")
        res["estimator_dir"] = scen_estimator(rng, 2000, "dir")
        res["M8_computability"] = m8_computability()
    finally:
        viol = G.stop_isolation()
    res["data_isolation_violations"] = viol
    OUT.mkdir()
    (OUT / "sui2_derivations.json").write_text(json.dumps(res, indent=1) + "\n")
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()

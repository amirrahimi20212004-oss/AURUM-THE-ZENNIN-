"""SYN-1 ... SYN-10 (prereg v1.1 §4.2). Statistics exactly as preregistered; thresholds are constants here and in the
preregistration. Synthetic data only."""
from __future__ import annotations

import json

import numpy as np

from . import engine as EN
from . import guards as G
from . import retro as RT
from . import synth as SY
from .availability import RecordStore, SideStore, canon
from .sessions import build_sessions, eval_times_ns, is_included
from .transitions import BD, source_holds

SC = SY.WARMUP                              # scenario session index
N13 = 13


def _sess_label(ds, i):
    return str(ds[i].date())


def _row(vals):
    return np.array(vals, dtype=float)


def _state(recs, sess, b):
    for r in recs:
        if r["kind"] == "STATE" and r["session"] == sess and r["b"] == b:
            return r
    return None


def _cands(recs, typ, sess):
    return [r for r in recs if r["kind"] == "TRANSITION" and r["version"] == 0 and r["type"] == typ and r["session"] == sess]


def _terminal(recs, cid):
    for r in recs:
        if r["kind"] == "TRANSITION" and r["version"] == 1 and r["candidate_id"] == cid:
            return r
    return None


def _confirmed(recs, typ, sess, bmin=0, bmax=12):
    return [r for r in recs if r["kind"] == "TRANSITION" and r["status"] == "CONFIRMED" and r["type"] == typ
            and r["session"] == sess and bmin <= r["b"] <= bmax]


def _gate(gid, stats, checks):
    return dict(gate=gid, stats=stats, checks=checks, passed=bool(all(c["pass"] for c in checks)))


def _chk(name, value, op, thr):
    ok = {">=": value >= thr, "<=": value <= thr, "==": value == thr}[op]
    return dict(name=name, value=value, op=op, threshold=thr, **{"pass": bool(ok)})


def _runs(scen, n_rep, scen_v, scen_mu=None):
    ds = SY.dates(SY.WARMUP + np.atleast_2d(scen_v).shape[0])
    for rep in range(n_rep):
        rng = SY.rng_for(scen, rep)
        yield rep, ds, EN.run(SY.scenario(rng, scen_v, scen_mu))


V_SYN1 = _row([0.5] * 6 + [3] * 7)
V_SYN3 = _row([0.5] * 7 + [5] + [0.5] * 5)
V_SYN6 = _row([0.4 if b % 2 == 0 else 2.5 for b in range(N13)])
V_SYN7 = _row([0.5] * 11 + [3, 3])
MU_SYN4 = _row([0.0] * 6 + [1.5 * float(SY.bar_sigma(b)) / 30 for b in range(6, 13)])


def syn1(n=1000):
    a = bq = c = 0
    for _, ds, recs in _runs(1, n, V_SYN1):
        s = _sess_label(ds, SC)
        a += _state(recs, s, 5)["vol_change_confirmed"] == "contracting"
        cs = _cands(recs, "C->E", s)
        if cs and cs[0]["t1_b"] == 6:
            bq += 1
        if cs and (_terminal(recs, cs[0]["candidate_id"]) or {}).get("status") == "CONFIRMED":
            c += 1
    st = dict(n=n, compression_at_b5=a / n, t1_eq_6=bq / n, confirmed_first=c / n)
    return _gate("SYN-1", st, [_chk("(a) compression at b5", a / n, ">=", 0.95), _chk("(b) t1 == 6", bq / n, ">=", 0.95),
                              _chk("(c) first candidate CONFIRMED", c / n, ">=", 0.90)])


def _null(scen, n=200, n_sess=40):
    v = np.ones((n_sess, N13))
    conf_ce = conf_bd = contracting = evals = 0
    bd_late_sessions = 0
    for _, ds, recs in _runs(scen, n, v):
        labels = {_sess_label(ds, i) for i in range(SC, SC + n_sess)}
        for r in recs:
            if r.get("session") not in labels:
                continue
            if r["kind"] == "STATE":
                evals += 1
                contracting += r["vol_change_confirmed"] == "contracting"
            elif r["kind"] == "TRANSITION" and r["status"] == "CONFIRMED":
                if r["type"] == "C->E":
                    conf_ce += 1
                else:
                    conf_bd += 1
        for lab in labels:
            if _confirmed(recs, "B->D", lab, 6, 12):
                bd_late_sessions += 1
    return dict(n=n, sessions=n * n_sess, evaluations=evals, confirmed_ce=conf_ce, confirmed_bd=conf_bd,
                contracting_evals=contracting, bd_confirmed_b6_12_sessions=bd_late_sessions)


def syn2(n=200):
    s = _null(2, n)
    st = dict(s, ce_per_session=s["confirmed_ce"] / s["sessions"], contracting_share=s["contracting_evals"] / s["evaluations"])
    return _gate("SYN-2", st, [_chk("(a) confirmed C->E per session", st["ce_per_session"], "<=", 0.05),
                              _chk("(b) confirmed-contracting share", st["contracting_share"], "<=", 0.05)])


def syn3(n=1000):
    a = rev = conf_any = 0
    for _, ds, recs in _runs(3, n, V_SYN3):
        s = _sess_label(ds, SC)
        c7 = [c for c in _cands(recs, "C->E", s) if c["t1_b"] == 7]
        if c7:
            a += 1
            if (_terminal(recs, c7[0]["candidate_id"]) or {}).get("status") == "FAILED_REVERTED":
                rev += 1
        conf_any += bool(_confirmed(recs, "C->E", s))
    st = dict(n=n, candidate_at_7=a / n, reverted_given_candidate=(rev / a if a else 0.0), any_confirmed=conf_any / n)
    return _gate("SYN-3", st, [_chk("(a) candidate at t1=7", st["candidate_at_7"], ">=", 0.90),
                              _chk("(b) FAILED_REVERTED | candidate", st["reverted_given_candidate"], ">=", 0.90),
                              _chk("(c) any CONFIRMED", st["any_confirmed"], "<=", 0.05)])


def syn4(n=1000):
    cond = t1ok = conf = signok = late = 0
    for _, ds, recs in _runs(4, n, np.ones(N13), MU_SYN4):
        s = _sess_label(ds, SC)
        late += bool(_confirmed(recs, "B->D", s, 6, 12))
        st_recs = [r for r in recs if r["kind"] == "STATE"]
        k6 = next(j for j, r in enumerate(st_recs) if r["session"] == s and r["b"] == 6)
        chain = st_recs[k6]["chain_id"]
        prev = [r["directionality_confirmed"] for r in st_recs[:k6] if r["chain_id"] == chain]
        if not source_holds(prev, BD):
            continue
        blocked = False
        for c in _cands(recs, "B->D", s):
            if c["t1_b"] < 6:
                t = _terminal(recs, c["candidate_id"])
                if t is None or t["b"] >= 6:
                    blocked = True
        if blocked:
            continue
        cond += 1
        cs = [c for c in _cands(recs, "B->D", s) if c["t1_b"] >= 6]
        if not cs:
            continue
        c0 = cs[0]
        t1ok += 6 <= c0["t1_b"] <= 8
        term = _terminal(recs, c0["candidate_id"])
        if term is not None and term["status"] == "CONFIRMED":
            conf += 1
            signok += c0["sign"] == 1
    st = dict(n=n, conditional=cond, conditional_rate=cond / n, t1_in_6_8=(t1ok / cond if cond else 0.0),
              confirmed=(conf / cond if cond else 0.0), sign_correct=(signok / conf if conf else 0.0),
              rate4_confirmed_b6_12=late / n)
    return _gate("SYN-4", st, [_chk("(a) t1 in [6,8] | cond", st["t1_in_6_8"], ">=", 0.80),
                              _chk("(b) CONFIRMED | cond", st["confirmed"], ">=", 0.80),
                              _chk("(c) sign +1 | confirmed", st["sign_correct"], ">=", 0.99)]), st["rate4_confirmed_b6_12"]


def syn5(rate4, n=200):
    s = _null(5, n)
    rate0 = s["bd_confirmed_b6_12_sessions"] / s["sessions"]
    st = dict(s, bd_per_session=s["confirmed_bd"] / s["sessions"], rate0=rate0, rate4=rate4)
    chk_b = dict(name="(b) rate4 >= 5 x rate0", value=rate4, op=">=", threshold=5 * rate0,
                 **{"pass": bool(rate0 == 0 or rate4 >= 5 * rate0)})
    return _gate("SYN-5", st, [_chk("(a) confirmed B->D per session", st["bd_per_session"], "<=", 0.15), chk_b])


def syn6(n=1000):
    ok = 0
    worst = []
    for _, ds, recs in _runs(6, n, V_SYN6):
        s = _sess_label(ds, SC)
        st_ = [_state(recs, s, b) for b in range(N13)]
        cc = sum(st_[b]["vol_change_confirmed"] != st_[b - 1]["vol_change_confirmed"] for b in range(1, N13))
        rc = sum(st_[b]["vol_change_raw"] != st_[b - 1]["vol_change_raw"] for b in range(1, N13))
        if cc <= max(1, 0.5 * rc):
            ok += 1
        else:
            worst.append(dict(confirmed_changes=cc, raw_changes=rc))
    st = dict(n=n, replicates_ok=ok, failures=worst[:10])
    return _gate("SYN-6", st, [_chk("every replicate: confirmed <= max(1, 0.5 raw)", ok, "==", n)])


def syn7(n=1000):
    ok = 0
    for _, ds, recs in _runs(7, n, V_SYN7):
        s = _sess_label(ds, SC)
        c11 = [c for c in _cands(recs, "C->E", s) if c["t1_b"] == 11]
        good = bool(c11) and (_terminal(recs, c11[0]["candidate_id"]) or {}).get("status") == "CENSORED"
        good = good and not _confirmed(recs, "C->E", s)
        ok += good
    return _gate("SYN-7", dict(n=n, replicates_ok=ok), [_chk("every replicate: t1=11, CENSORED, none confirmed", ok, "==", n)])


def _syn8_sessions(rng):
    sess = SY.scenario(rng, np.ones(N13))
    drop = {0, 1, 2} | set(range(125, 131))
    df = SY.minute_frame(sess[SC], drop)
    df["tday"] = df.ts.dt.tz_convert("America/New_York").dt.tz_localize(None).dt.normalize()
    built = build_sessions(df)                       # FROZEN TPI session builder
    (tday, b), = built.items()
    b = dict(b, date=sess[SC]["date"])
    sess[SC] = b
    return sess


def syn8(n=200):
    ok = 0
    detail = []
    for rep in range(n):
        sess = _syn8_sessions(SY.rng_for(8, rep))
        recs = EN.run(sess)
        s = str(sess[SC]["date"].date())
        good = (sess[SC]["n_bars"] == 381 and is_included(sess[SC])
                and "LOW_QUALITY" in _state(recs, s, 4)["quality_flags"] and not _state(recs, s, 0)["valid"])
        valid = {(r["session"], r["b"]): r["valid"] for r in recs if r["kind"] == "STATE"}
        for r in recs:
            if r["kind"] == "SIGNAL" or (r["kind"] == "TRANSITION" and r["version"] == 0):
                if not valid[(r["session"], r["b"])]:
                    good = False
        ok += good
        if not good and len(detail) < 5:
            detail.append(rep)
    return _gate("SYN-8", dict(n=n, replicates_ok=ok, failing_reps=detail),
                 [_chk("every replicate: LOW_QUALITY b4, b0 invalid, none at invalid, 381 bars included", ok, "==", n)])


def _mask_after(sess, b):
    s = dict(sess)
    cut = 30 * (b + 1)
    for k in ("o", "h", "l", "c"):
        a = np.array(s[k], dtype=float)
        a[cut:] = np.nan
        s[k] = a
    return s


def syn9(n=50):
    mism = total = 0
    examples = []
    v = np.vstack([V_SYN1, np.ones(N13)])
    for rep in range(n):
        sess = SY.scenario(SY.rng_for(9, rep), v)
        full = EN.run(sess)
        store = RecordStore("syn9").extend(full).seal()
        for i in (SC, SC + 1):
            ts = eval_times_ns(sess[i]["date"])
            for b in range(N13):
                T = int(ts[b])
                trunc_sess = sess[:i] + [_mask_after(sess[i], b)]
                tr = EN.run(trunc_sess, upto=(i, b))
                a = sorted(canon(r) for r in tr)
                f = sorted(canon(r) for r in store.as_of(T))
                total += 1
                late = [r for r in tr if r["available_time"] > T]
                if a != f or late:
                    mism += 1
                    if len(examples) < 3:
                        examples.append(dict(rep=rep, session=i, b=b, n_trunc=len(a), n_full=len(f)))
    return _gate("SYN-9", dict(n=n, truncations=total, mismatches=mism, examples=examples),
                 [_chk("truncation mismatches", mism, "==", 0)])


def syn10(n=200):
    ok = 0
    retro_rows = 0
    asof_leaks = 0
    for rep in range(n):
        rng = SY.rng_for(10, rep)
        sess = SY.scenario(rng, V_SYN3)
        recs = EN.run(sess)
        h1 = RecordStore("a").extend(recs).seal().content_hash()
        side_retro, side_out = SideStore("retro"), SideStore("outcomes")
        retro_rows += RT.compute(recs, side_retro)
        for j in range(5):                           # injected arbitrary t0 values and future "outcomes"
            side_retro.add(dict(kind="RETRO_T0", candidate_id=f"inj{j}", t0_b=int(rng.integers(0, 13)), label="INJECTED"))
            side_out.add(dict(kind="OUTCOME", value=float(rng.normal()), label="INJECTED"))
        recs2 = EN.run(sess)
        h2 = RecordStore("b").extend(recs2).seal().content_hash()
        ok += h1 == h2
        last_T = max(r["available_time"] for r in recs)
        asof_leaks += len(side_retro.as_of(last_T)) + len(side_out.as_of(last_T))
    here = G.Path(G.__file__).resolve().parent
    viol = {m: G.allowlist_violations(here / f"{m}.py") for m in ("state", "transitions", "engine", "bars30")}
    nviol = sum(len(x) for x in viol.values())
    return _gate("SYN-10", dict(n=n, identical=ok, retro_rows=retro_rows, asof_retro_or_outcome_rows=asof_leaks,
                                allowlist_violations=viol),
                 [_chk("content hash identical (replicates)", ok, "==", n), _chk("AST allow-list violations", nviol, "==", 0),
                  _chk("as_of side-store rows before computation", asof_leaks, "==", 0)])


def run_all() -> dict:
    res = [syn1(), syn2(), syn3()]
    g4, rate4 = syn4()
    res += [g4, syn5(rate4), syn6(), syn7(), syn8(), syn9(), syn10()]
    return dict(gates=res, all_passed=all(g["passed"] for g in res))


if __name__ == "__main__":
    print(json.dumps(run_all(), indent=1, default=str))

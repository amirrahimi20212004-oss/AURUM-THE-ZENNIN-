"""SUI-1 v1.2 gate suite (SUI1_PREREGISTRATION_v1_2_SYNTHETIC_REVISION.md §3). Unchanged gates are the FROZEN v1.1
functions in gates.py (imported, not modified). Revised gates: SYN-3, SYN-4(a), SYN-6, SYN-7. Synthetic only."""
from __future__ import annotations

import json
import math
from pathlib import Path

from . import gates as V11
from . import state as ST

DERIV = json.loads((Path(__file__).resolve().parent / "out_v12_derivations/derivations.json").read_text())
Q_UP = DERIV["q_low"]["upper95"]
P4 = DERIV["syn4"]["p_t1_in_6_8"]
C3 = DERIV["syn3"]["allowance_c"]


def _allow(n, p, alpha=0.001):
    from scipy.stats import binom
    c = 0
    while binom.sf(c, n, p) > alpha:
        c += 1
    return c


def syn3_v12(n=1000):
    cand7 = any_conf = 0
    sub = {}
    for _, ds, recs in V11._runs(3, n, V11.V_SYN3):
        s = V11._sess_label(ds, V11.SC)
        c7 = [c for c in V11._cands(recs, "C->E", s) if c["t1_b"] == 7]
        if c7:
            cand7 += 1
            st = (V11._terminal(recs, c7[0]["candidate_id"]) or {}).get("status", "NONE")
            sub[st] = sub.get(st, 0) + 1
        any_conf += bool(V11._confirmed(recs, "C->E", s))
    st = dict(n=n, candidate_at_7=cand7 / n, replicates_with_confirmed_ce=any_conf, t1_7_terminal_subtypes=sub,
              allowance=C3)
    return V11._gate("SYN-3", st, [V11._chk("(a) candidate at t1=7", cand7 / n, ">=", 0.90),
                                  V11._chk("(b') replicates with any C->E CONFIRMED", any_conf, "<=", C3)])


def syn4_v12():
    g, rate4 = V11.syn4()
    st = g["stats"]
    nc = st["conditional"]
    thr = P4 - 3 * math.sqrt(P4 * (1 - P4) / nc) if nc else 1.0
    st = dict(st, derived_p=P4, threshold_a=thr)
    checks = [V11._chk("(a') t1 in [6,8] | cond >= derived threshold", st["t1_in_6_8"], ">=", thr)] + g["checks"][1:]
    return V11._gate("SYN-4", st, checks), rate4


CASES = [("NNENENEN", "INNNNNNN"), ("NNEE", "INNE"), ("NNENEE", "INNNNE"), ("NNEIEE", "INNNNE"), ("NNII", "INNI"),
         ("NNCECE", "INNNNN")]
_MAP = {"N": "neutral", "E": "expanding", "C": "contracting", "I": ST.INSUF}


def _confirm_seq(raw):
    conf, hist = [], []
    for x in raw:
        hist.append(x)
        conf.append(ST.confirm(hist, conf[-1] if conf else None))
    return conf


def syn6_v12(n=1000):
    viol_a = viol_b = checked = 0
    old_ok = 0
    for _, ds, recs in V11._runs(6, n, V11.V_SYN6):
        st = [r for r in recs if r["kind"] == "STATE"]
        key = {(r["session"], r["b"]): j for j, r in enumerate(st)}
        for j in range(1, len(st)):
            a, p = st[j], st[j - 1]
            if a["chain_id"] != p["chain_id"]:
                continue
            for dim in ("vol_change", "directionality"):
                if a[f"{dim}_confirmed"] != p[f"{dim}_confirmed"]:
                    checked += 1
                    if not (a[f"{dim}_raw"] == p[f"{dim}_raw"] == a[f"{dim}_confirmed"]):
                        viol_a += 1
        for r in recs:
            if r["kind"] == "TRANSITION" and r["status"] == "CONFIRMED":
                k = key[(r["session"], r["b"])]
                dim = "vol_change" if r["type"] == "C->E" else "directionality"
                val = st[k][f"{dim}_confirmed"]
                j = k                                    # most recent change point to the current confirmed value
                while j >= 1 and st[j - 1]["chain_id"] == st[k]["chain_id"] and st[j - 1][f"{dim}_confirmed"] == val:
                    j -= 1
                ok = (j >= 1 and st[j - 1]["chain_id"] == st[k]["chain_id"]
                      and st[j][f"{dim}_raw"] == st[j - 1][f"{dim}_raw"] == val)
                viol_b += not ok
        s = V11._sess_label(ds, V11.SC)
        sv = [V11._state(recs, s, b) for b in range(13)]
        cc = sum(sv[b]["vol_change_confirmed"] != sv[b - 1]["vol_change_confirmed"] for b in range(1, 13))
        rc = sum(sv[b]["vol_change_raw"] != sv[b - 1]["vol_change_raw"] for b in range(1, 13))
        old_ok += cc <= max(1, 0.5 * rc)
    seq_ok = sum("".join({v: k for k, v in _MAP.items()}[c] for c in _confirm_seq([_MAP[x] for x in raw])) == exp
                 for raw, exp in CASES)
    st = dict(n=n, confirmed_changes_checked=checked, violations_a=viol_a, violations_b=viol_b,
              constructed_cases_ok=seq_ok, constructed_cases=len(CASES), v11_statistic_replicates_ok=old_ok)
    return V11._gate("SYN-6", st, [V11._chk("(a') confirmed change implies raw_k == raw_k-1", viol_a, "==", 0),
                                  V11._chk("(b') CONFIRMED transition implies two qualifying evaluations", viol_b, "==", 0),
                                  V11._chk("(c') constructed sequences exact", seq_ok, "==", len(CASES))])


def _terminal_integrity(recs):
    """Every candidate: exactly one terminal; no CONFIRMED candidate also CENSORED; CENSORED only at b = 12."""
    bad = 0
    terms = {}
    for r in recs:
        if r["kind"] == "TRANSITION" and r["version"] == 1:
            terms.setdefault(r["candidate_id"], []).append(r)
            if r["status"] == "CENSORED" and r["b"] != 12:
                bad += 1
    for r in recs:
        if r["kind"] == "TRANSITION" and r["version"] == 0:
            t = terms.get(r["candidate_id"], [])
            if len(t) != 1:
                bad += 1
            elif t[0]["status"] == "CONFIRMED" and any(x["status"] == "CENSORED" for x in t):
                bad += 1
    return bad


def syn7_v12(n=1000):
    trig = viol = integ = conf_seen = 0
    for _, ds, recs in V11._runs(7, n, V11.V_SYN7):
        s = V11._sess_label(ds, V11.SC)
        integ += _terminal_integrity(recs)
        c11 = [c for c in V11._cands(recs, "C->E", s) if c["t1_b"] == 11]
        if not c11:
            continue
        trig += 1
        term = (V11._terminal(recs, c11[0]["candidate_id"]) or {}).get("status")
        if term != "CENSORED" or V11._confirmed(recs, "C->E", s):
            viol += 1
    for _, ds, recs in V11._runs(1, 1000, V11.V_SYN1):
        integ += _terminal_integrity(recs)
        conf_seen += sum(1 for r in recs if r["kind"] == "TRANSITION" and r["status"] == "CONFIRMED")
    c7 = _allow(trig, min(1.0, 14 * Q_UP)) if trig else 0
    st = dict(n=n, triggered=trig, trigger_rate=trig / n, violations_given_trigger=viol, allowance=c7,
              terminal_integrity_violations=integ, confirmed_candidates_checked_syn1=conf_seen)
    return V11._gate("SYN-7", st, [V11._chk("(a') violations | trigger", viol, "<=", c7),
                                  V11._chk("(b') terminal integrity (confirmed never censored)", integ, "==", 0)])


def run_all() -> dict:
    res = [V11.syn1(), V11.syn2(), syn3_v12()]
    g4, rate4 = syn4_v12()
    res += [g4, V11.syn5(rate4), syn6_v12(), syn7_v12(), V11.syn8(), V11.syn9(), V11.syn10()]
    return dict(prereg="v1.2", gates=res, all_passed=all(g["passed"] for g in res))

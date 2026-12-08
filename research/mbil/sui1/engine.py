"""SUI-1 engine: one causal pass over a segment's sessions -> state records, transition versions, signal events and
post-confirmation reversion events (prereg v1.1 §2). Imports only the allow-listed SUI-1 modules and numpy/stdlib.

Inclusion is post-hoc (ADR v1.1 G10): a session's own records never depend on its own inclusion; inclusion of EARLIER
sessions decides baselines and chains.
"""
from __future__ import annotations

import math

import numpy as np

from . import sessions as SS
from . import state as ST
from . import transitions as TR
from .bars30 import bars30

ENGINE_VERSION = "sui1-d1-engine-1.1"
LOW_Q_MIN = 5


def _f(x):
    if x is None:
        return None
    x = float(x)
    return None if not math.isfinite(x) else x


def run(sessions: list[dict], instrument: str = "SYN", segment: str = "SYN", upto: tuple | None = None) -> list[dict]:
    """sessions: dicts in build_sessions layout plus 'date'. upto=(i, b): stop after evaluation b of session i
    (causal truncation). Returns all records in emission order."""
    out: list[dict] = []
    chains = SS.chain_ids(sessions)
    prev_inc_bars: list[dict] = []
    cur_chain = None
    for i, s in enumerate(sessions):
        if upto is not None and i > upto[0]:
            break
        if chains[i] != cur_chain:
            cur_chain, pos = chains[i], 0
            hist, raw_v, raw_d, conf_v, conf_d = [], [], [], [], []
            trk = {TR.CE.name: TR.TypeTracker(TR.CE), TR.BD.name: TR.TypeTracker(TR.BD)}
        bars = bars30(s)
        base = ST.baseline(prev_inc_bars[-ST.BASELINE_N:])
        sess = str(np.datetime_as_string(np.datetime64(s["date"], "D")))
        times = SS.eval_times_ns(s["date"])
        b_last = upto[1] if (upto is not None and i == upto[0]) else SS.N_EVAL - 1
        common = dict(instrument=instrument, segment=segment, chain_id=int(cur_chain), engine=ENGINE_VERSION)
        for b in range(b_last + 1):
            t = int(times[b])
            valid, rho, r, sd = ST.bar_stats(bars, base, b)
            hist.append((valid, rho, r, sd))
            S, D, F = ST.window_S(hist), ST.window_D(hist), ST.window_F(hist)
            rv, rd = ST.raw_vol(S), ST.raw_dir(D)
            raw_v.append(rv)
            raw_d.append(rd)
            cv = ST.confirm(raw_v, conf_v[-1] if conf_v else None)
            cd = ST.confirm(raw_d, conf_d[-1] if conf_d else None)
            base_rec = dict(common, chain_pos=pos)
            ev_ce = trk[TR.CE.name].step(k_pos=pos, sess=sess, b=b, t_ns=t, conf_hist_prev=conf_v, conf_k=cv,
                                         trig_value=rho if valid else None, base_rec=base_rec)
            ev_bd = trk[TR.BD.name].step(k_pos=pos, sess=sess, b=b, t_ns=t, conf_hist_prev=conf_d, conf_k=cd,
                                         trig_value=F, base_rec=base_rec)
            conf_v.append(cv)
            conf_d.append(cd)
            flags = []
            if not base["has"]:
                flags.append("NO_BASELINE")
            if not valid:
                flags.append("INVALID_BAR")
            if bars["n_imp"][b] >= LOW_Q_MIN:
                flags.append("LOW_QUALITY")
            stab_v = "transitioning" if trk[TR.CE.name].is_open() else ("insufficient_data" if cv == ST.INSUF else "stable")
            stab_d = "transitioning" if trk[TR.BD.name].is_open() else ("insufficient_data" if cd == ST.INSUF else "stable")
            out.append(dict(common, kind="STATE", session=sess, b=b, chain_pos=pos, contract=str(s["contract"]),
                            event_time=t, available_time=t,
                            bar_o=_f(bars["O"][b]), bar_h=_f(bars["H"][b]), bar_l=_f(bars["L"][b]), bar_c=_f(bars["C"][b]),
                            bar_v=_f(bars["V"][b]), imputed_minutes=int(bars["n_imp"][b]),
                            leading_gap=bool(bars["leading_gap"][b]), valid=bool(valid),
                            rho=_f(rho), r=_f(r), sd_slot=_f(sd), S=_f(S), D=_f(D), F=_f(F),
                            vol_change_raw=rv, directionality_raw=rd, vol_change_confirmed=cv,
                            directionality_confirmed=cd, stability_vol_change=stab_v, stability_directionality=stab_d,
                            liquidity="unavailable", liquidity_reason="NO_ORDER_FLOW_SOURCE", quality_flags=flags))
            out.extend(ev_ce)
            out.extend(ev_bd)
            pos += 1
        if SS.is_included(s) and not (upto is not None and i == upto[0]):
            prev_inc_bars.append(bars)
    return out

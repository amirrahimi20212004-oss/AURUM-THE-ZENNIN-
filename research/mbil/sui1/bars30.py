"""30-minute RTH bars from a session's 1-minute arrays (layout of the frozen TPI build_sessions output).

ADR v1.1 §3: O = first minute's open, H = max high, L = min low, C = last minute's close, V = sum of volume.
A bar containing any leading-gap minute (NaN after build_sessions) is flagged leading_gap. imputed minutes counted.
"""
from __future__ import annotations

import numpy as np

N_EVAL, BAR_MIN = 13, 30


def bars30(sess: dict, n_eval: int = N_EVAL) -> dict:
    o, h, l, c, v = (np.asarray(sess[k], dtype=float) for k in ("o", "h", "l", "c", "v"))
    imp = np.asarray(sess["imp"], dtype=bool)
    mc = sess.get("minute_contract")
    first = None
    if mc is not None:
        for x in mc:
            if x is not None:
                first = str(x)
                break
    out = {k: np.full(N_EVAL, np.nan) for k in ("O", "H", "L", "C", "V")}
    out["n_imp"] = np.zeros(N_EVAL, dtype=int)
    out["leading_gap"] = np.ones(N_EVAL, dtype=bool)
    out["contract_ok"] = np.ones(N_EVAL, dtype=bool)
    for b in range(n_eval):
        sl = slice(BAR_MIN * b, BAR_MIN * (b + 1))
        cc, oo, hh, ll = c[sl], o[sl], h[sl], l[sl]
        gap = not (np.isfinite(cc).all() and np.isfinite(oo).all() and np.isfinite(hh).all() and np.isfinite(ll).all())
        out["leading_gap"][b] = gap
        out["n_imp"][b] = int(imp[sl].sum())
        if mc is not None and first is not None:
            out["contract_ok"][b] = all((x is not None and str(x) == first) for x in mc[sl])
        elif sess.get("multi_contract"):
            out["contract_ok"][b] = False            # per-minute contract unknown: conservative (D2 open item)
        if not gap:
            out["O"][b], out["H"][b], out["L"][b], out["C"][b] = oo[0], hh.max(), ll.min(), cc[-1]
            out["V"][b] = float(np.nansum(v[sl]))
    out["basic_ok"] = (~out["leading_gap"] & out["contract_ok"] & np.isfinite(out["O"]) & (out["O"] > 0)
                       & (out["C"] > 0) & (out["L"] > 0) & (out["H"] >= out["L"]))
    return out

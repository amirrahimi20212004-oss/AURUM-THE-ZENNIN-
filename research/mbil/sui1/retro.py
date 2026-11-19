"""Retrospective onset t0 (prereg v1.1 §2.4; RETROSPECTIVE). Reads finished engine records; writes ONLY to a SideStore.
Never imported by state / transitions / engine (AST allow-list)."""
from __future__ import annotations

import math

import numpy as np

HALF, MIN_BARS = 6, 8


def change_point(x: np.ndarray) -> int | None:
    """Single least-squares mean shift; each segment >= 2 points; ties -> earliest split. Returns the index of the
    first element of the second segment."""
    n = len(x)
    best, arg = None, None
    for m in range(2, n - 1):
        a, c = x[:m], x[m:]
        sse = float(((a - a.mean()) ** 2).sum() + ((c - c.mean()) ** 2).sum())
        if best is None or sse < best - 1e-15:
            best, arg = sse, m
    return arg


def compute(records: list[dict], store) -> int:
    st = {(r["session"], r["b"]): r for r in records if r["kind"] == "STATE"}
    n = 0
    for c in (r for r in records if r["kind"] == "TRANSITION" and r["status"] == "CANDIDATE"):
        sess, t1 = c["session"], c["t1_b"]
        idx, xs = [], []
        for b in range(max(0, t1 - HALF), min(12, t1 + HALF) + 1):
            s = st.get((sess, b))
            if s is None or not s["valid"]:
                continue
            if c["type"] == "C->E":
                if s["rho"] is None or s["rho"] <= 0:
                    continue
                xs.append(math.log(s["rho"]))
            else:
                xs.append(c["sign"] * s["r"] / s["sd_slot"])
            idx.append(b)
        row = dict(kind="RETRO_T0", candidate_id=c["candidate_id"], type=c["type"], session=sess, t1_b=t1,
                   label="RETROSPECTIVE")
        if len(xs) < MIN_BARS:
            row.update(t0_b=None, flag="RETRO_WINDOW_SHORT")
        else:
            m = change_point(np.array(xs))
            row.update(t0_b=int(idx[m]) if m is not None else None, flag=None)
        store.add(row)
        n += 1
    return n

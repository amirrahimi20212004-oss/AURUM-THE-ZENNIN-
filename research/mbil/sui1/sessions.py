"""Futures session and roll rules (GMI-1). Re-exports the FROZEN rules unchanged and adds the prereg v1.1 §2.0 inclusion,
chain and evaluation-time rules. No data access.

Frozen sources (pinned in FREEZE_RECORD_SUI1_PREREG_v1_1.json):
  research/joint/jdata.py                      trading_day, contract_expiry, calendar_front, front_minutes
  research/tpi/framework/build_catalogue.py    build_sessions (RTH arrays, imputation, leading gaps), guard
"""
from __future__ import annotations

import numpy as np

from .guards import BC

J = BC.J                                   # the frozen jdata module, as imported by the frozen loader
T = BC.T                                   # the frozen tpi_catalogue module

ET = "America/New_York"
RTH_START_MIN = 570                        # 09:30 ET
RTH_END_MIN = 960                          # 16:00 ET (exclusive)
N_RTH = 390
MIN_RTH_BARS = 380
BAR_MIN = 30
N_EVAL = 13
assert T.N_RTH == N_RTH

trading_day = J.trading_day                # 18:00 ET belongs to the next calendar day (frozen)
contract_expiry = J.contract_expiry        # third Friday of the contract month (frozen)
calendar_front = J.calendar_front          # nearest expiry on or after the trading day (frozen)
front_minutes = J.front_minutes
build_sessions = BC.build_sessions         # frozen RTH session builder


def is_included(sess: dict) -> bool:
    """Frozen TPI inclusion rule; post-hoc (known at session end), ADR v1.1 G10."""
    return bool(sess["n_bars"] >= MIN_RTH_BARS and not sess["multi_contract"])


def first_contract(sess: dict) -> str:
    mc = sess.get("minute_contract")
    if mc is not None:
        for x in mc:
            if x is not None:
                return str(x)
    return str(sess["contract"])


def chain_ids(sessions: list[dict]) -> list[int]:
    """Prereg v1.1 §2.0: s_i continues s_{i-1}'s chain iff s_{i-1} is included and s_i's first RTH contract equals
    s_{i-1}'s contract. Uses only information known at s_i's open."""
    ids, cid = [], 0
    for i, s in enumerate(sessions):
        if i > 0:
            p = sessions[i - 1]
            if not (is_included(p) and first_contract(s) == str(p["contract"])):
                cid += 1
        ids.append(cid)
    return ids


_EVAL_CACHE: dict = {}


def eval_times_ns(date) -> np.ndarray:
    """UTC ns of the 13 evaluation times (bar closes 10:00 ... 16:00 ET) of a session date (DST-aware)."""
    import pandas as pd
    key = str(pd.Timestamp(date).date())
    if key not in _EVAL_CACHE:
        base = pd.Timestamp(f"{key} 09:30", tz=ET)
        _EVAL_CACHE[key] = np.array([(base + pd.Timedelta(minutes=BAR_MIN * (b + 1))).tz_convert("UTC").value
                                     for b in range(N_EVAL)], dtype=np.int64)
    return _EVAL_CACHE[key]

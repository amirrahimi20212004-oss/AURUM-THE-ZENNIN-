"""Synthetic generator (prereg v1.1 §4.1). Deterministic given a numpy Generator. No market data."""
from __future__ import annotations

import numpy as np
import pandas as pd

SIGMA = 0.0004
SLOT_M = np.array([1.6, 1.2, 1.0, 0.9, 0.85, 0.8, 0.8, 0.8, 0.85, 0.9, 1.0, 1.2, 1.5])
N_MIN, N_SUB, N_BAR = 390, 6, 13
TICK = 0.25
START = 10_000.0
WARMUP = 25
MASTER_SEED = 20261119


def dates(n: int) -> list[pd.Timestamp]:
    return list(pd.bdate_range("2001-01-02", periods=n))


def rng_for(scenario: int, replicate: int) -> np.random.Generator:
    ss = np.random.SeedSequence(MASTER_SEED)
    return np.random.default_rng(ss.spawn(scenario + 1)[scenario].spawn(replicate + 1)[replicate])


def bar_sigma(b) -> np.ndarray:
    return SIGMA * SLOT_M[b] * np.sqrt(30)


def minutes(rng: np.random.Generator, v: np.ndarray, mu: np.ndarray, start: float = START) -> dict:
    """v, mu: (n_sessions, 13) per-bar multipliers and per-minute drift. Returns minute OHLC arrays (n_sessions, 390)."""
    ns = v.shape[0]
    slot = np.repeat(np.arange(N_BAR), 30)
    sd_min = SIGMA * SLOT_M[slot][None, :] * v[:, slot]
    mu_min = mu[:, slot]
    z = rng.standard_normal((ns, N_MIN, N_SUB))
    steps = z * (sd_min / np.sqrt(N_SUB))[:, :, None] + (mu_min / N_SUB)[:, :, None]
    flat = steps.reshape(-1)
    path = np.log(start) + np.cumsum(flat)
    path = path.reshape(ns, N_MIN, N_SUB)
    begin = np.concatenate([[np.log(start)], path.reshape(-1, N_SUB)[:-1, -1]]).reshape(ns, N_MIN)
    pts = np.concatenate([begin[:, :, None], path], axis=2)
    rnd = lambda x: np.round(np.exp(x) / TICK) * TICK  # noqa: E731
    return dict(o=rnd(begin), h=rnd(pts.max(axis=2)), l=rnd(pts.min(axis=2)), c=rnd(path[:, :, -1]))


def sessions_from_minutes(m: dict, ds: list) -> list[dict]:
    out = []
    for i, d in enumerate(ds):
        out.append(dict(date=d, o=m["o"][i].astype(float), h=m["h"][i].astype(float), l=m["l"][i].astype(float),
                        c=m["c"][i].astype(float), v=np.ones(N_MIN), imp=np.zeros(N_MIN, bool), on_h=np.nan,
                        on_l=np.nan, contract="SYN", n_bars=N_MIN, multi_contract=False))
    return out


def scenario(rng, scen_v: np.ndarray, scen_mu: np.ndarray | None = None) -> list[dict]:
    """WARMUP null sessions, then the scenario rows (n, 13)."""
    scen_v = np.atleast_2d(scen_v)
    n = WARMUP + scen_v.shape[0]
    v = np.ones((n, N_BAR))
    mu = np.zeros((n, N_BAR))
    v[WARMUP:] = scen_v
    if scen_mu is not None:
        mu[WARMUP:] = np.atleast_2d(scen_mu)
    return sessions_from_minutes(minutes(rng, v, mu), dates(n))


def minute_frame(sess: dict, drop: set[int]) -> pd.DataFrame:
    """Synthetic 1m UTC frame of one session (for the frozen build_sessions), minutes in `drop` omitted."""
    base = pd.Timestamp(f"{pd.Timestamp(sess['date']).date()} 09:30", tz="America/New_York")
    keep = [k for k in range(N_MIN) if k not in drop]
    ts = pd.DatetimeIndex([base + pd.Timedelta(minutes=k) for k in keep]).tz_convert("UTC")
    return pd.DataFrame(dict(ts=ts, open=sess["o"][keep], high=sess["h"][keep], low=sess["l"][keep],
                             close=sess["c"][keep], volume=sess["v"][keep], contract=sess["contract"]))

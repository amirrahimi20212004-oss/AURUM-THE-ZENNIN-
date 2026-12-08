"""Conditional performance evaluator.

Unit of inference is the SESSION (trades in one session are not independent); the unit of regime evidence is the
EPISODE (a run of eligible sessions on which the condition holds). Every result compares the conditional strategy
with the unconditional strategy, no trade, and matched-frequency control filters (circular shifts of the condition's
own label sequence: same frequency, same persistence, re-timed).
"""
from __future__ import annotations

import math
import sys

import numpy as np
import pandas as pd

from . import guard
from .store import STRESS_EXTRA_PTS

sys.path.insert(0, str(guard.ROOT / "research/market_intelligence/mr2"))
from mr2 import stationary_bootstrap_idx  # noqa: E402  (reused)

POINT_USD = 20.0
COVID_SHOCK = ("2020-02-01", "2020-06-30")


def holm(p: dict) -> dict:
    items = sorted((v, k) for k, v in p.items() if v == v)
    out, run, m = {}, 0.0, len(items)
    for i, (v, k) in enumerate(items):
        run = max(run, min(1.0, (m - i) * v))
        out[k] = run
    return out


def bh(p: dict) -> dict:
    items = sorted((v, k) for k, v in p.items() if v == v)
    m, out, run = len(items), {}, 1.0
    for i in range(m - 1, -1, -1):
        v, k = items[i]
        run = min(run, v * m / (i + 1))
        out[k] = run
    return out


def panel(trades: pd.DataFrame, eligible: pd.Index, value="net_pts"):
    """Per eligible session: (sum of value, trade count). Sessions without a trade contribute zeros."""
    g = trades.groupby("session_date")[value].agg(["sum", "size"]).reindex(eligible).fillna(0.0)
    return g["sum"].values.astype(float), g["size"].values.astype(float)


def episodes(mask: np.ndarray, gap_tol: int = 0, max_len: int = 20) -> np.ndarray:
    """Episode id per session (-1 where the condition is off): runs of consecutive on-sessions (runs separated by at
    most gap_tol off-sessions merge), each cut into blocks of at most max_len eligible sessions so that a frequent
    condition (e.g. 'no release day', 88% of sessions) is not one giant episode."""
    ep, cur, last_on, start = np.full(len(mask), -1), -1, -10**9, 0
    for i, on in enumerate(mask):
        if on:
            if i - last_on > gap_tol + 1 or i - start >= max_len:
                cur += 1
                start = i
            ep[i] = cur
            last_on = i
    return ep


def _ratio(s, c):
    n = c.sum()
    return s.sum() / n if n > 0 else np.nan


def _max_dd(x):
    eq = np.cumsum(x)
    return float((eq - np.maximum.accumulate(np.r_[0.0, eq])[1:]).min()) if len(x) else 0.0


def _streak(x):
    best = cur = 0
    for v in x:
        cur = cur + 1 if v < 0 else 0
        best = max(best, cur)
    return best


def evaluate(trades: pd.DataFrame, cond: pd.Series, *, B: int = 2000, seed: int = 7, mean_block: float = 5.0,
             min_shift: int = 20, gap_tol: int = 0) -> dict:
    """trades: store rows (one family/variant). cond: bool Series indexed by session_date over ALL eligible sessions
    (sessions where the strategy could have traded); its values must be computable before entry (checked upstream by
    environment.attach / the spec). Returns effect sizes, uncertainty and every control."""
    eligible = pd.Index(sorted(cond.index))
    guard.assert_dev_dates(eligible, "evaluator sessions")
    c = cond.reindex(eligible).fillna(False).values.astype(bool)
    s, n = panel(trades, eligible)
    ss, _ = panel(trades.assign(stress=trades.net_pts - STRESS_EXTRA_PTS), eligible, "stress")
    t_in = trades[trades.session_date.isin(eligible[c])].sort_values("entry_ts")
    rng = np.random.default_rng(seed)
    N = len(eligible)
    out = dict(n_sessions=int(N), n_sessions_cond=int(c.sum()), frequency=float(c.mean()),
               n_trades_cond=int(n[c].sum()), n_trades_all=int(n.sum()))
    if n[c].sum() == 0:
        return dict(out, empty=True)
    m_c, m_all, m_not = _ratio(s[c], n[c]), _ratio(s, n), _ratio(s[~c], n[~c])
    # session block bootstrap: conditional mean, and difference vs not-condition
    idx = stationary_bootstrap_idx(N, mean_block, rng, B)
    S, Nn, C = s[idx], n[idx], c[idx]
    with np.errstate(invalid="ignore", divide="ignore"):
        bc = (S * C).sum(1) / (Nn * C).sum(1)
        bn = (S * ~C).sum(1) / (Nn * ~C).sum(1)
    bd = bc - bn
    q = lambda a: [float(np.nanquantile(a, .025)), float(np.nanquantile(a, .975))]
    out.update(mean_net_cond=float(m_c), ci_cond=q(bc), p_cond_gt0=float(np.nanmean(bc <= 0)),
               mean_net_all=float(m_all), mean_net_not=float(m_not), diff_vs_not=float(m_c - m_not), ci_diff=q(bd),
               p_diff_gt0=float(np.nanmean(bd <= 0)), mean_stress_cond=float(_ratio(ss[c], n[c])))
    # matched-frequency control: circular shifts of the label sequence (same frequency and persistence)
    ks = np.arange(min_shift, N - min_shift)
    if len(ks):
        sh = np.stack([np.roll(c, k) for k in ks])
        null = (sh * s).sum(1) / np.maximum((sh * n).sum(1), 1)
        out.update(shift_null_mean=float(null.mean()), shift_null_q95=float(np.quantile(null, .95)),
                   p_shift=float((np.sum(null >= m_c) + 1) / (len(null) + 1)), n_shifts=int(len(ks)))
    # per-trade distribution inside the condition
    x = t_in.net_pts.values
    k5 = max(1, int(math.ceil(0.05 * len(x))))
    srt = np.sort(x)
    years = pd.DatetimeIndex(t_in.session_date).year
    by_year = pd.Series(x, index=years).groupby(level=0).agg(["mean", "size"])
    loyo = {int(y): float(np.mean(x[years != y])) if (years != y).any() else np.nan for y in by_year.index}
    covid = pd.DatetimeIndex(t_in.session_date)
    ex = ~((covid >= COVID_SHOCK[0]) & (covid <= COVID_SHOCK[1]))
    span_years = (pd.Timestamp(eligible[-1]) - pd.Timestamp(eligible[0])).days / 365.25
    out.update(median_net=float(np.median(x)), win_rate=float((x > 0).mean()), es5=float(srt[:k5].mean()),
               es1=float(srt[:max(1, int(math.ceil(0.01 * len(x))))].mean()), max_dd_pts=_max_dd(x),
               longest_losing_streak=_streak(x), trimmed_top5_mean=float(srt[:-k5].mean()) if len(x) > k5 else np.nan,
               top5_share_of_total=float(srt[-k5:].sum() / x.sum()) if x.sum() != 0 else np.nan,
               by_year={int(y): dict(mean=float(r["mean"]), n=int(r["size"])) for y, r in by_year.iterrows()},
               leave_one_year_out_min=float(np.nanmin(list(loyo.values()))) if loyo else np.nan,
               largest_year_share=float(pd.Series(x, index=years).groupby(level=0).sum().max() / x.sum()) if x.sum() > 0 else np.nan,
               leave_one_year_out=loyo, mean_excl_covid_shock=float(x[ex].mean()) if ex.any() else np.nan,
               value_usd_per_year=float(m_c * len(x) / max(span_years, 1e-9) * POINT_USD))
    # episodes
    ep = episodes(c, gap_tol)
    ids = np.unique(ep[ep >= 0])
    ep_sum = np.array([s[ep == i].sum() for i in ids])
    ep_n = np.array([n[ep == i].sum() for i in ids])
    keep = ep_n > 0
    ep_sum, ep_n = ep_sum[keep], ep_n[keep]
    from scipy.stats import binomtest
    pos = int((ep_sum > 0).sum())
    out.update(n_episodes=int(len(ep_sum)), episodes_positive=pos,
               episode_share_positive=float(pos / len(ep_sum)) if len(ep_sum) else np.nan,
               p_episode_sign=float(binomtest(pos, len(ep_sum), 0.5, alternative="greater").pvalue) if len(ep_sum) else np.nan,
               largest_episode_share=float(ep_sum.max() / ep_sum.sum()) if len(ep_sum) and ep_sum.sum() > 0 else np.nan)
    if len(ep_sum) >= 5:
        eb = rng.integers(0, len(ep_sum), (B, len(ep_sum)))
        em = ep_sum[eb].sum(1) / ep_n[eb].sum(1)
        out.update(ci_cond_episode=q(em), p_episode_boot=float(np.mean(em <= 0)))
    return out


PROMISING_RULES = dict(p_max=0.05, freq_min=0.15, usd_year_min=1000.0, episode_share_min=0.5, max_episode_share=0.5,
                       max_year_share=0.5)


def robustness_flags(r: dict, adjusted_p: float | None, rules: dict = PROMISING_RULES) -> dict:
    """The proposal's §3e checks, each reported separately (never collapsed silently).

    `adjusted_p` is the condition's primary p AFTER the multiplicity correction across every condition investigated in
    the family (Holm). It is required: raw p-values let a 16-condition null search flag a 'promising' condition in
    about 11% of noise datasets (caught by test_null_familywise_error_controlled before any real run)."""
    if r.get("empty") or adjusted_p is None:
        return dict(all=False, empty=bool(r.get("empty")), adjusted_p_missing=adjusted_p is None)
    f = dict(significant_after_multiplicity=adjusted_p < rules["p_max"],
             beats_no_trade=r["p_cond_gt0"] < rules["p_max"], beats_unconditional=r["p_diff_gt0"] < rules["p_max"],
             beats_matched_control=r.get("p_shift", 1) < rules["p_max"], stress_positive=r["mean_stress_cond"] > 0,
             leave_one_year_out_positive=r["leave_one_year_out_min"] > 0, excl_covid_positive=r["mean_excl_covid_shock"] > 0,
             trimmed_positive=r["trimmed_top5_mean"] > 0, episode_majority=r["episode_share_positive"] > rules["episode_share_min"],
             no_dominant_episode=bool(r.get("largest_episode_share", np.inf) <= rules["max_episode_share"]),
             no_dominant_year=bool(r.get("largest_year_share", np.inf) <= rules["max_year_share"]),
             episode_bootstrap_significant=bool(r.get("p_episode_boot", 1.0) < rules["p_max"]),
             frequent_enough=r["frequency"] >= rules["freq_min"], economically_useful=r["value_usd_per_year"] >= rules["usd_year_min"])
    f["all"] = all(f.values())
    return f

"""Pilots C1 (EX1 intraday family) and C2 (Model B value-area family on CME): frozen analysis code.

Specifications: C1_SPEC.md, C2_SPEC.md (frozen with this file). Outcome analysis is REFUSED unless the owner's approval
file exists (APPROVAL_C1.json / APPROVAL_C2.json, written by the owner, not by this code).

  python run_pilots.py structure        # structural counts only: sessions, trades/signals per condition, no P&L
  python run_pilots.py c1               # outcome analysis, requires APPROVAL_C1.json
  python run_pilots.py c2               # R0 implementation check + outcome analysis, requires APPROVAL_C2.json
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from cee import environment as E  # noqa: E402
from cee import evaluate as EV  # noqa: E402
from cee import guard, investigate as INV, ledger as LG, priority as PR, store as ST  # noqa: E402

TM = guard.ROOT / "research/two_model"
OUT = HERE / "out"
DEV = ("2017-04-03", "2021-12-31")
DISCOVERY, LATER = ("2017-04-03", "2019-12-31"), ("2020-01-01", "2021-12-31")
WINDOW, MINP = 252, 126                 # causal tercile: trailing 252 sessions, at least 126, strictly before the session


# ---------------------------------------------------------------- causal conditions (a trader could compute them)
def causal_tercile(env: pd.DataFrame, feature: str, which: str, transform=None) -> pd.Series:
    x = pd.to_numeric(env[feature], errors="coerce").astype(float)
    if transform == "abs":
        x = x.abs()
    past = x.shift(1)
    lo = past.rolling(WINDOW, min_periods=MINP).quantile(1 / 3)
    hi = past.rolling(WINDOW, min_periods=MINP).quantile(2 / 3)
    c = (x >= hi) if which == "high" else (x <= lo)
    return c.where(lo.notna() & x.notna())                     # NaN = not classifiable (excluded from eligibility)


def flag(env, feature, value=True):
    return (env[feature] == value).astype(float).where(env[feature].notna())


def in_range(env, feature, lo, hi):
    x = pd.to_numeric(env[feature], errors="coerce")
    return ((x >= lo) & (x <= hi)).astype(float).where(x.notna())


# Each: (id, strategy, feature for the availability check, builder, mechanism, expected sign)
C1_CONDITIONS = [
    ("C1-S1-a", "S1", "relvol30", lambda e: causal_tercile(e, "relvol30", "high"), "volume confirms information arrival at the open", +1),
    ("C1-S1-b", "S1", "release_0830", lambda e: flag(e, "release_0830"), "news arrives before the open", +1),
    ("C1-S1-c", "S1", "gap", lambda e: causal_tercile(e, "gap", "high", "abs"), "overnight information still being priced", +1),
    ("C1-S1-d", "S1", "prev_eff", lambda e: causal_tercile(e, "prev_eff", "high"), "trend persistence", +1),
    ("C1-S2-a", "S2", "opex_week", lambda e: flag(e, "opex_week"), "gamma-hedging concentration in options-expiry week", +1),
    ("C1-S2-b", "S2", "or_drive", lambda e: causal_tercile(e, "or_drive", "high", "abs"), "a strong first-half-hour move continues", +1),
    ("C1-S2-c", "S2", "release_0830", lambda e: flag(e, "release_0830"), "stronger on macro news release days (Gao et al.)", +1),
    ("C1-S2-d", "S2", "relvol30", lambda e: causal_tercile(e, "relvol30", "high"), "informed or late-informed flow", +1),
    ("C1-S3-a", "S3", "on_range", lambda e: causal_tercile(e, "on_range", "low"), "quiet overnight: balanced auction", +1),
    ("C1-S3-b", "S3", "eff30", lambda e: causal_tercile(e, "eff30", "low"), "rotational open", +1),
    ("C1-S3-c", "S3", "any_release", lambda e: flag(e, "any_release", False), "no information shock", +1),
    ("C1-S3-d", "S3", "va_width", lambda e: causal_tercile(e, "va_width", "high"), "prior day accepted a wide value area", +1),
    ("C1-S4-a", "S4", "release_0830", lambda e: flag(e, "release_0830", False), "gap not news-driven", +1),
    ("C1-S4-b", "S4", "on_range", lambda e: causal_tercile(e, "on_range", "low"), "gap without overnight price discovery", +1),
    ("C1-S4-c", "S4", "fb5", lambda e: causal_tercile(e, "fb5", "high"), "recent failed breaks: mean-reverting conditions", +1),
    ("C1-S4-d", "S4", "vol_exp", lambda e: causal_tercile(e, "vol_exp", "low"), "no volatility expansion", +1),
]
C2_CONDITIONS = [
    ("C2-a", "BV2-VA-4R", "open_vs_va", lambda e: in_range(e, "open_vs_va", 0.0, 1.0), "open inside prior value: balanced auction", +1),
    ("C2-b", "BV2-VA-4R", "on_range", lambda e: causal_tercile(e, "on_range", "low"), "no overnight imbalance", +1),
    ("C2-c", "BV2-VA-4R", "prev_eff", lambda e: causal_tercile(e, "prev_eff", "low"), "rotational prior day", +1),
    ("C2-d", "BV2-VA-4R", "any_release", lambda e: flag(e, "any_release", False), "no information shock", +1),
    ("C2-e", "BV2-VA-4R", "gap", lambda e: causal_tercile(e, "gap", "low", "abs"), "small gap: balanced open", +1),
]
ALT_FILTERS = {  # simple alternative filters, fixed in advance (spec §5)
    "ALT-dow-MonTue": lambda e: e["dow"].isin([0, 1]).astype(float),
    "ALT-prev-up": lambda e: (pd.to_numeric(e["ret_prev"], errors="coerce") > 0).astype(float).where(e["ret_prev"].notna()),
}


def approval(name):
    p = HERE / f"APPROVAL_{name}.json"
    if not p.exists():
        raise SystemExit(f"REFUSED: {p.name} not present. Outcome analysis for {name} needs the owner's approval.")
    return json.load(open(p))


# ---------------------------------------------------------------- eligibility
def c1_eligible(strategy: str) -> pd.Index:
    """Sessions where the strategy could trade (EX1 sample; S2/S4 eligibility is known at decision time)."""
    Y = guard.read_csv(TM / "regime/ex1_daily_outcomes.csv", date_col="date", usecols=["date", "S2_elig", "S4_elig"])
    if strategy == "S2":
        Y = Y[Y.S2_elig]
    if strategy == "S4":
        Y = Y[Y.S4_elig]
    return pd.Index(Y.date.astype(str))


def _cond_on(env, builder, eligible):
    c = builder(env).reindex(eligible)
    ok = c.notna()
    return c[ok].astype(bool)


# ---------------------------------------------------------------- structure (no outcomes)
def structure():
    env = E.build()
    out = dict(note="structural only: counts of sessions and trades/signals per condition; no P&L read", C1={}, C2={})
    t = ST.ex1_trades()[["variant", "session_date", "entry_min"]]          # trade existence only
    for cid, strat, feat, b, mech, _ in C1_CONDITIONS:
        el = c1_eligible(strat)
        E.attach(t[t.variant == strat], env, [feat])
        c = _cond_on(env, b, el)
        tt = t[(t.variant == strat) & t.session_date.isin(c.index)]
        on = tt.session_date.isin(c.index[c])
        later = pd.DatetimeIndex(c.index) >= LATER[0]
        out["C1"][cid] = dict(strategy=strat, eligible_classified=int(len(c)), sessions_on=int(c.sum()), frequency=float(c.mean()),
                              trades_on=int(on.sum()), trades_off=int((~on).sum()),
                              sessions_on_2017_2019=int(c[~later].sum()), sessions_on_2020_2021=int(c[later].sum()),
                              episodes=int(len(np.unique(EV.episodes(c.values)[EV.episodes(c.values) >= 0]))))
    sys.path.insert(0, str(TM / "src"))
    from signals import model_b2_candidates
    m = ST.cme_market_e1_rules()
    sig = model_b2_candidates(m, "VA")
    sig["session_date"] = [str(m.days[s].date()) for s in sig.s]
    sig["entry_min"] = sig.k
    el = pd.Index(sorted(str(d.date()) for d, ok in zip(m.days, m.tradeable) if ok))
    for cid, strat, feat, b, mech, _ in C2_CONDITIONS:
        E.attach(sig, env, [feat])
        c = _cond_on(env, b, el)
        s_on = sig.session_date.isin(c.index[c])
        out["C2"][cid] = dict(eligible_classified=int(len(c)), sessions_on=int(c.sum()), frequency=float(c.mean()),
                              signals_on=int(s_on.sum()), signals_off=int((sig.session_date.isin(c.index) & ~s_on).sum()),
                              episodes=int(len(np.unique(EV.episodes(c.values)[EV.episodes(c.values) >= 0]))))
    out["C2_signals_total"] = int(len(sig))
    OUT.mkdir(exist_ok=True)
    json.dump(out, open(OUT / "structure.json", "w"), indent=1)
    return out


# ---------------------------------------------------------------- shared analysis of one family
def analyse(family, trades: pd.DataFrame, conditions, eligible_of, env, ledger: LG.Ledger, prior_p: dict, spec_ref: str):
    res = dict(A_prespecified={}, B_exploratory={}, C_independent_confirmation="none available: VAL not accessed (owner "
               "instruction); 2010-2016 not held. Any survivor is DEVELOPMENT ONLY.", investigation={})
    pA = {}
    for cid, strat, feat, b, mech, _ in conditions:
        el = eligible_of(strat)
        tt = trades[trades.variant == strat]
        E.attach(tt, env, [feat])
        c = _cond_on(env, b, el)
        r = EV.evaluate(tt[tt.session_date.isin(c.index)], c, B=5000)
        halves = {h: EV.evaluate(tt[tt.session_date.isin(c.index[sel])], c[sel], B=2000)
                  for h, sel in (("2017_2019", pd.DatetimeIndex(c.index) < LATER[0]), ("2020_2021", pd.DatetimeIndex(c.index) >= LATER[0]))}
        alts = {a: EV.evaluate(tt[tt.session_date.isin(_cond_on(env, f, el).index)], _cond_on(env, f, el), B=2000)
                for a, f in ALT_FILTERS.items()}
        drift = INV.drift_attribution(tt[tt.session_date.isin(c.index[c])])
        ledger.register(family, strat, feat, cid, "PRESPECIFIED", DEV, spec_ref)
        res["A_prespecified"][cid] = dict(strategy=strat, feature=feat, mechanism=mech, result=r, halves=halves,
                                          alternative_filters=alts, drift=drift, recurrence=INV.recurrence(c))
        pA[cid] = r.get("p_diff_gt0", 1.0)
    h_pilot = EV.holm(pA)
    h_family = EV.holm({**pA, **{f"prior:{k}": v for k, v in prior_p.items()}})
    for cid, x in res["A_prespecified"].items():
        r, hv, d = x["result"], x["halves"], x["drift"]
        flags = EV.robustness_flags(r, h_family[cid])
        fals = bool(all(hv[h].get("mean_net_cond", -1) > 0 for h in hv)
                    and (not d.get("available") or abs(d["drift_component"]) <= 0.5 * max(abs(d["mean_gross_dir"]), 1e-9)))
        x.update(holm_pilot=h_pilot[cid], holm_family=h_family[cid], flags=flags, falsification_passed=fals,
                 evidence_level=PR.grade("PRESPECIFIED", r, flags, True, fals, h_family[cid]))
    res["multiplicity"] = dict(m_pilot=len(pA), m_family=len(pA) + len(prior_p))
    # B: exploratory scan on 2017-2019 (all pre-entry catalogue features x low/high terciles + calendar flags)
    for strat in sorted({c[1] for c in conditions}):
        tt = trades[trades.variant == strat]
        el = eligible_of(strat)
        el_d = el[(el >= DISCOVERY[0]) & (el <= DISCOVERY[1])]
        first_entry = int(tt.entry_min.min())
        cands = {}
        for f, meta in E.CATALOGUE.items():
            if meta.avail_min > first_entry or f in ("dow",):
                continue
            col = env[f]
            if col.dtype == bool or set(pd.Series(col.dropna().unique()).astype(str)) <= {"True", "False"}:
                cands[f"{f}=True"] = flag(env, f)
            elif pd.api.types.is_numeric_dtype(col):
                cands[f"{f}:high"] = causal_tercile(env, f, "high")
                cands[f"{f}:low"] = causal_tercile(env, f, "low")
        rr, p = {}, {}
        for k, cb in cands.items():
            c = cb.reindex(el_d).dropna().astype(bool)
            if c.sum() < 20 or (~c).sum() < 20:
                continue
            rr[k] = EV.evaluate(tt[tt.session_date.isin(c.index)], c, B=1000)
            p[k] = rr[k].get("p_diff_gt0", 1.0)
            ledger.register(family, strat, k.split(":")[0].split("=")[0], k, "EXPLORATORY", DISCOVERY, spec_ref)
        q = EV.bh(p)
        top = [k for k in sorted(q, key=q.get) if q[k] < 0.10][:3]
        chk = {}
        el_l = el[(el >= LATER[0]) & (el <= LATER[1])]
        for k in top:
            c = cands[k].reindex(el_l).dropna().astype(bool)
            chk[k] = EV.evaluate(tt[tt.session_date.isin(c.index)], c, B=2000)
            ledger.register(family, strat, k.split(":")[0].split("=")[0], k, "DEV_CHRONO_CHECK", LATER, spec_ref)
            chk[k]["evidence_level"] = PR.grade("DEV_CHRONO_CHECK", chk[k], EV.robustness_flags(chk[k], chk[k].get("p_diff_gt0")),
                                                False, False, chk[k].get("p_diff_gt0", 1))
        res["B_exploratory"][strat] = dict(n_candidates=len(p), q_bh=q, top=top, discovery=rr, chrono_check_2020_2021=chk)
        # winner / loser investigation (descriptive and exploratory)
        num = [f for f, meta in E.CATALOGUE.items() if meta.avail_min <= first_entry and pd.api.types.is_numeric_dtype(env[f])
               and env[f].dtype != bool and f != "dow"]
        res["investigation"][strat] = dict(
            concentration=INV.concentration(tt), extremes=INV.extremes(tt, env, num[:12], k=15),
            periods_60=INV.periods(tt, el, 60), periods_20=INV.periods(tt, el, 20), drift=INV.drift_attribution(tt),
            winners_vs_losers=INV.contrast(tt, env, num, el).to_dict("records"),
            by_year={int(y): dict(n=int(len(g)), mean=float(g.net_pts.mean())) for y, g in tt.groupby(pd.DatetimeIndex(tt.session_date).year)})
    return res


# ---------------------------------------------------------------- C1 / C2 entry points
def c1():
    approval("C1")
    env = E.build()
    trades = ST.ex1_trades()
    assert all(v["exact_match"] for v in ST.ex1_integrity(trades).values())
    X = json.load(open(guard.check_path(TM / "regime/ex1_results.json")))
    prior = dict(X["prior_pvalues"]) | {f"EX1:{k}": v["p_boot"] for k, v in X["candidates"].items()}
    lg = LG.Ledger()
    res = analyse("EX1", trades, C1_CONDITIONS, c1_eligible, env, lg, prior, "research/conditional/C1_SPEC.md")
    lg.save()
    OUT.mkdir(exist_ok=True)
    json.dump(res, open(OUT / "c1_results.json", "w"), indent=1, default=str)


def c2_trades(m, sims=("BV2-VA-4R", "BV2-VA-VW")):
    sys.path.insert(0, str(TM / "src"))
    from engine import BASE, sequence
    from signals import model_b2_candidates
    import v2
    sig = model_b2_candidates(m, "VA")
    out = {}
    for v in sims:
        t = sequence(m, sig, v2.SIMS[v], v2.MAXT["B"], c=BASE)
        t["session_date"] = [str(m.days[s].date()) for s in t.s]
        out[v] = t
    return out


def c2_trade_rows(trades_by_variant: dict) -> pd.DataFrame:
    """Store-style rows for C2 trades. Fix 2026-11-12 (C2_FIX_2026-11-12.md): adds `trade_id` and `exit_reason`, which
    the frozen winner/loser investigator requires and the frozen c2() omitted. Every other field is unchanged.
    trade_id = <variant>-<session_date>-k<entry bar>: unique because the frozen sequencer holds one position at a
    time (an entry bar cannot repeat within a session and variant); stable because it is derived from the
    deterministic signal and sequencing output only. exit_reason is the sequencer's own `reason` field, copied."""
    rows = []
    for v, t in trades_by_variant.items():
        for r in t.itertuples(index=False):
            rows.append(dict(variant=v, trade_id=f"{v}-{r.session_date}-k{int(r.k)}", session_date=r.session_date,
                             entry_min=int(r.k), net_R=float(r.r), net_pts=float(r.r * 12.5), direction=int(r.dir),
                             entry_px=np.nan, exit_px=np.nan, exit_reason=r.reason,
                             entry_ts=pd.Timestamp(r.session_date) + pd.Timedelta(minutes=570 + int(r.k))))
    T = pd.DataFrame(rows)
    if T.trade_id.duplicated().any():
        raise RuntimeError("C2 trade ids are not unique")
    return T


def c2():
    approval("C2")
    V = json.load(open(guard.check_path(TM / "results/v2_results.json")))["DEV"]
    lse = c2_trades(guard.lse_market_dev())
    r0 = {v: dict(n=int(len(t)), n_published=V[v]["n"], mean_r=float(t.r.mean()), mean_r_published=V[v]["mean_r"],
                  reproduced=bool(len(t) == V[v]["n"] and abs(t.r.mean() - V[v]["mean_r"]) < 1e-9)) for v, t in lse.items()}
    cme = c2_trades(ST.cme_market_e1_rules())
    paired = {}
    for v in lse:
        a = lse[v].set_index(["session_date", "k", "dir"]).r
        b = cme[v].set_index(["session_date", "k", "dir"]).r
        j = a.index.intersection(b.index)
        dlt = (b.loc[j] - a.loc[j]).values
        paired[v] = dict(common_trades=int(len(j)), median_abs_diff_R=float(np.median(np.abs(dlt))), share_same_sign=float(np.mean(np.sign(a.loc[j]) == np.sign(b.loc[j]))),
                         cme_mean_r=float(cme[v].r.mean()), cme_n=int(len(cme[v])))
    env = E.build()
    T = c2_trade_rows(cme)
    m = ST.cme_market_e1_rules()
    el = pd.Index(sorted(str(d.date()) for d, ok in zip(m.days, m.tradeable) if ok))
    prior = {k: v for k, v in json.load(open(guard.check_path(TM / "regime/ex1_results.json")))["prior_pvalues"].items() if "B" in k}
    lg = LG.Ledger()
    res = analyse("FB-CME", T, C2_CONDITIONS, lambda s: el, env, lg, prior, "research/conditional/C2_SPEC.md")
    lg.save()
    res["R0"] = dict(lse_reproduction=r0, lse_vs_cme_paired=paired)
    OUT.mkdir(exist_ok=True)
    json.dump(res, open(OUT / "c2_results.json", "w"), indent=1, default=str)


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "structure"
    {"structure": lambda: print(json.dumps(structure(), indent=1)), "c1": c1, "c2": c2}[cmd]()

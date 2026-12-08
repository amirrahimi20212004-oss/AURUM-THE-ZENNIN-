"""Stage 0 options-volatility feasibility screen: computation (frozen with STAGE0_SPEC.md; NOT run until purchase approval).

Outcome-blind by construction: the purchased file holds only QQQ option consolidated BBO states in 09:58-10:03 ET of each
eligible date, and `load_quotes` refuses any record stamped at or after 10:03 ET. No realised move, no later quote and no
settlement is ever read. The MMF / EWMA forecasts are the frozen walk-forward T2 forecasts (10:00 -> 16:00 NQ realised
variance, total, not annualised); their predictive error distributions are the empirical OOS ratios y/f already reported
for 2012-11 .. 2016-12 (forecasting outcomes, not option outcomes).
"""
from __future__ import annotations

import json
import math
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.optimize import brentq
from scipy.stats import norm

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
ET = "America/New_York"

# ---------------------------------------------------------------- frozen constants (STAGE0_SPEC.md §4-§7)
ENTRY_STATE = "10:01"            # BBO state at the end of the 10:00 minute: first executable after the 10:00 forecast
QUOTE_GUARD = "10:03"            # any record at/after this ET time -> refuse (outcome isolation)
MIN_TOTAL_TO_1600 = 359          # minutes from 10:01 to 16:00
EXIT_MIN_LEFT = 5                # positions are closed at 15:55 (never held into the 16:00 exercise/assignment window)
WING_SD = 1.5                    # iron-fly wings at the strikes nearest entry +/- 1.5 implied s.d. of the 10:01->16:00 move
FEE_PER_LEG_SIDE = {"base": 0.70, "stress": 1.00, "wide2": 1.00, "wide3": 1.00}   # $ per contract per leg per side
EXIT_SPREAD_MULT = {"base": 1.0, "stress": 1.5, "wide2": 2.0, "wide3": 3.0}       # exit half-spread = entry x mult
# Amendment 1: the 15:55 exit spread is NEVER observed in Stage 0; base/stress are gated, wide2/wide3 are sensitivities.
RV_NOISE_LOG_SD = 0.20           # Amendment 1, scenario SB: log s.d. of 72-return RV measurement error (sqrt(2/72) ~ 0.17,
                                 # inflated for intraday fat tails); removed from the empirical ratio dispersion
MIX_P, MIX_SD_HI = 0.10, 2.0     # Amendment 1, scenario SC: variance-matched normal mixture for the conditional shock
SCENARIOS = ("SA_favourable", "SB_rv_noise_removed", "SC_fat_conditional_tails", "SD_half_information")
MULT = 100                       # QQQ standard deliverable (non-standard roots excluded)
N_DRAWS = 20000
MIN_USABLE, MIN_USABLE_SHARE = 100, 0.60
Z_REQ = norm.ppf(0.95) + norm.ppf(0.80)              # 2.487: 80% power, one-sided 5%


# ---------------------------------------------------------------- Black-Scholes in total-variance form (r = q = 0 intraday)
def bs(F, K, v, cp):
    if v <= 0:
        return max(F - K, 0.0) if cp == "C" else max(K - F, 0.0)
    s = math.sqrt(v)
    d1 = (math.log(F / K) + v / 2) / s
    d2 = d1 - s
    return F * norm.cdf(d1) - K * norm.cdf(d2) if cp == "C" else K * norm.cdf(-d2) - F * norm.cdf(-d1)


def bs_vec(F, K, v, cp):
    F, v = np.asarray(F, float), np.asarray(v, float)
    s = np.sqrt(np.maximum(v, 1e-18))
    d1 = (np.log(F / K) + v / 2) / s
    d2 = d1 - s
    if cp == "C":
        return F * norm.cdf(d1) - K * norm.cdf(d2)
    return K * norm.cdf(-d2) - F * norm.cdf(-d1)


def implied_total_var_straddle(F, K, price):
    """Total variance v = sigma^2 tau that prices the K straddle at `price` (no annualisation, no day-count choice)."""
    lo = abs(F - K)
    if price <= lo + 1e-9:
        return np.nan
    return brentq(lambda v: bs(F, K, v, "C") + bs(F, K, v, "P") - price, 1e-12, 1.0)


def model_free_var(F, strikes, otm_mid):
    """CBOE-style discretised variance of log(S_T/F) from OTM mids (truncated to the quoted band: a lower bound)."""
    k = np.asarray(strikes, float)
    q = np.asarray(otm_mid, float)
    o = np.argsort(k)
    k, q = k[o], q[o]
    dk = np.gradient(k)
    k0 = k[k <= F].max() if (k <= F).any() else k.min()
    return float(2 * np.sum(dk / k ** 2 * q) - (F / k0 - 1) ** 2)


# ---------------------------------------------------------------- quotes
@dataclass
class Chain:
    date: pd.Timestamp
    strikes: np.ndarray
    cb: np.ndarray
    ca: np.ndarray
    pb: np.ndarray
    pa: np.ndarray


def load_quotes(df: pd.DataFrame, date) -> Chain | None:
    """df: cbbo-1m records of one date with columns ts_event (UTC), symbol (OSI), bid_px_00, ask_px_00, bid_sz_00,
    ask_sz_00. Returns the 10:01 state chain. Refuses any record at/after QUOTE_GUARD ET (outcome isolation)."""
    et = pd.to_datetime(df.ts_event, utc=True).dt.tz_convert(ET)
    guard = pd.Timestamp(f"{pd.Timestamp(date).date()} {QUOTE_GUARD}").tz_localize(ET)
    late = et >= guard
    if "ts_recv" in df:                                                   # Amendment 1: OPRA ts_recv = event time
        late |= pd.to_datetime(df.ts_recv, utc=True).dt.tz_convert(ET) >= guard
    if late.any():
        raise SystemExit(f"REFUSED: quote records at/after {QUOTE_GUARD} ET on {date} (outcome isolation)")
    t_state = pd.Timestamp(f"{pd.Timestamp(date).date()} {ENTRY_STATE}").tz_localize(ET)
    d = df[et <= t_state].assign(et=et[et <= t_state]).sort_values("et").groupby("symbol").last()
    if d.empty:
        return None
    k = d.index.str[-8:].astype(int) / 1000
    cp = d.index.str[-9]
    tab = pd.DataFrame(dict(k=k, cp=cp, b=d.bid_px_00.values, a=d.ask_px_00.values,
                            bs=d.bid_sz_00.values, as_=d.ask_sz_00.values))
    ok = (tab.b >= 0) & (tab.a > tab.b) & (tab.bs >= 1) & (tab.as_ >= 1) & (tab.a < 1e5)
    tab = tab[ok]
    C = tab[tab.cp == "C"].set_index("k")
    P = tab[tab.cp == "P"].set_index("k")
    ks = np.array(sorted(set(C.index) & set(P.index)))
    if len(ks) < 5:
        return None
    return Chain(pd.Timestamp(date), ks, C.loc[ks, "b"].values, C.loc[ks, "a"].values, P.loc[ks, "b"].values, P.loc[ks, "a"].values)


def forward(ch: Chain) -> float:
    cm, pm = (ch.cb + ch.ca) / 2, (ch.pb + ch.pa) / 2
    fk = ch.strikes + cm - pm
    i0 = np.argsort(np.abs(fk - ch.strikes))[:3]
    return float(np.median(fk[i0]))


# ---------------------------------------------------------------- structures and the believer model
def structures(ch: Chain, F: float):
    i0 = int(np.argmin(np.abs(ch.strikes - F)))
    K0 = float(ch.strikes[i0])
    mid_straddle = (ch.cb[i0] + ch.ca[i0] + ch.pb[i0] + ch.pa[i0]) / 2
    v_bs = implied_total_var_straddle(F, K0, mid_straddle)
    if not np.isfinite(v_bs):
        return None
    w = WING_SD * math.sqrt(v_bs) * F
    iu = int(np.argmin(np.abs(ch.strikes - (K0 + w))))
    idn = int(np.argmin(np.abs(ch.strikes - (K0 - w))))
    if iu <= i0 or idn >= i0:
        return None
    tol = max(0.5, 0.25 * w)                                              # Amendment 1: wings must exist near target
    if abs(ch.strikes[iu] - (K0 + w)) > tol or abs(ch.strikes[idn] - (K0 - w)) > tol:
        return None
    legs_ifly = [("C", K0, -1, i0), ("P", K0, -1, i0), ("C", float(ch.strikes[iu]), +1, iu), ("P", float(ch.strikes[idn]), +1, idn)]
    legs_lstr = [("C", K0, +1, i0), ("P", K0, +1, i0)]
    legs_sstr = [("C", K0, -1, i0), ("P", K0, -1, i0)]                  # descriptive only: NOT deployable
    otm = [(k, (ch.pb[i] + ch.pa[i]) / 2 if k < F else (ch.cb[i] + ch.ca[i]) / 2) for i, k in enumerate(ch.strikes) if ch.cb[i] > 0 or k < F]
    v_mf = model_free_var(F, [k for k, _ in otm], [q for _, q in otm])
    return dict(K0=K0, v_bs=v_bs, v_mf=v_mf, wing_up=float(ch.strikes[iu]), wing_dn=float(ch.strikes[idn]),
                IFLY=legs_ifly, LSTR=legs_lstr, SSTR=legs_sstr)


def entry_cash(ch, legs):
    """Cash received at entry per share (sell at bid, buy at ask); negative = paid."""
    out = 0.0
    for cp, _, q, i in legs:
        b, a = (ch.cb[i], ch.ca[i]) if cp == "C" else (ch.pb[i], ch.pa[i])
        out += b if q < 0 else -a                                       # sell at the bid, buy at the ask
    return out


def half_spreads(ch, legs):
    return sum(((ch.ca[i] - ch.cb[i]) if cp == "C" else (ch.pa[i] - ch.pb[i])) / 2 for cp, _, _, i in legs)


def believer_pnl(ch, legs, F, v_rem_draws, cost="base", rng=None, shock="normal"):
    """P&L per structure ($) for each predictive draw of the remaining (10:01->16:00) variance, closing at 15:55.

    S at 15:55 = F exp(-v1/2 + sqrt(v1) z), v1 = v x (354/359); legs valued at 15:55 by BS with the remaining 5/359
    of the draw's variance; exit pays the entry half-spread x EXIT_SPREAD_MULT; fees per leg per side."""
    rng = rng or np.random.default_rng(0)
    v = np.asarray(v_rem_draws, float)
    v1 = v * (MIN_TOTAL_TO_1600 - EXIT_MIN_LEFT) / MIN_TOTAL_TO_1600
    v2 = v * EXIT_MIN_LEFT / MIN_TOTAL_TO_1600
    if shock == "normal":
        S = F * np.exp(-v1 / 2 + np.sqrt(v1) * rng.standard_normal(len(v)))
    else:                                                            # variance-matched mixture; martingale per draw
        lo = math.sqrt((1 - MIX_P * MIX_SD_HI ** 2) / (1 - MIX_P))
        sd = np.where(rng.random(len(v)) < MIX_P, MIX_SD_HI, lo)
        mgf = (1 - MIX_P) * np.exp(v1 * lo ** 2 / 2) + MIX_P * np.exp(v1 * MIX_SD_HI ** 2 / 2)
        S = F * np.exp(np.sqrt(v1) * sd * rng.standard_normal(len(v))) / mgf
    val = np.zeros(len(v))
    for cp, K, q, _ in legs:
        val += q * bs_vec(S, K, v2, cp)                                 # position value at 15:55 (mid)
    cash0 = entry_cash(ch, legs)
    exit_cost = half_spreads(ch, legs) * EXIT_SPREAD_MULT[cost]
    fees = FEE_PER_LEG_SIDE[cost] * len(legs) * 2 / MULT
    return MULT * (cash0 + val - exit_cost - fees)


def max_loss(ch, legs, K0):
    if len(legs) == 4:                                                    # iron fly: defined risk
        w = max(abs(legs[2][1] - K0), abs(legs[3][1] - K0))
        return MULT * (w - entry_cash(ch, legs))
    if all(q > 0 for _, _, q, _ in legs):
        return MULT * (-entry_cash(ch, legs))
    return float("inf")                                                   # naked short: undefined


# ---------------------------------------------------------------- the frozen feasibility rule
def evaluate(chains: dict, forecasts: dict, ratios: dict, eligible_n: int, seed=7) -> dict:
    """chains: date -> Chain; forecasts: name -> Series of T2 variance forecasts (10:00->16:00); ratios: name -> array of
    the source's empirical OOS y/f ratios (leave-own-date-out applied here)."""
    rng = np.random.default_rng(seed)
    rows = []
    for d, ch in sorted(chains.items()):
        F = forward(ch)
        st = structures(ch, F)
        if st is None:
            continue
        r = dict(date=str(d.date()), F=F, K0=st["K0"], v_bs=st["v_bs"], v_mf=st["v_mf"],
                 cost_ifly=MULT * (2 * half_spreads(ch, st["IFLY"]) + FEE_PER_LEG_SIDE["base"] * 8 / MULT),
                 maxloss_ifly=max_loss(ch, st["IFLY"], st["K0"]), credit_ifly=MULT * entry_cash(ch, st["IFLY"]),
                 premium_lstr=-MULT * entry_cash(ch, st["LSTR"]))
        for name, fc in forecasts.items():
            f = float(fc.loc[d]) * MIN_TOTAL_TO_1600 / 360
            rat = np.asarray(ratios[name][d] if isinstance(ratios[name], dict) else ratios[name], float)
            r[f"log_f_{name}"] = math.log(f)
            r[f"log_vbs_over_{name}"] = math.log(st["v_bs"] / f)
            r[f"log_vmf_over_{name}"] = math.log(st["v_mf"] / f) if st["v_mf"] > 0 else np.nan
            base_draw = rng.choice(rat, N_DRAWS)
            lr = np.log(rat)
            shrink = math.sqrt(max(0.0, 1 - RV_NOISE_LOG_SD ** 2 / lr.var())) if lr.var() > 0 else 0.0
            scen = {"SA_favourable": (f * base_draw, "normal"),
                    "SB_rv_noise_removed": (f * np.exp(lr.mean() + shrink * (np.log(base_draw) - lr.mean())) / np.mean(np.exp(lr.mean() + shrink * (lr - lr.mean()))) * np.mean(rat), "normal"),
                    "SC_fat_conditional_tails": (f * base_draw, "mix"),
                    "SD_half_information": (math.sqrt(f * st["v_bs"]) * base_draw, "normal")}
            for sc, (draws, shock) in scen.items():
                if name != "M4" and sc != "SA_favourable":
                    continue                                              # EWMA comparison in the favourable scenario only
                for cost in FEE_PER_LEG_SIDE:
                    if sc != "SA_favourable" and cost not in ("base", "stress"):
                        continue
                    for sname in ("IFLY", "LSTR", "SSTR"):
                        p = believer_pnl(ch, st[sname], F, draws, cost, rng, shock)
                        key = f"{name}_{cost}_{sname}" if sc == "SA_favourable" else f"{name}_{sc}_{cost}_{sname}"
                        r[f"{key}_mean"], r[f"{key}_sd"] = float(p.mean()), float(p.std())
        rows.append(r)
    D = pd.DataFrame(rows)
    res = dict(eligible_dates=eligible_n, usable_dates=len(D))
    if D.empty:
        return dict(res, verdict="NO-GO", reason="no usable dates")
    res["exante_gap"] = {c: dict(mean=float(D[c].mean()), sd=float(D[c].std()), q10=float(D[c].quantile(.1)), q90=float(D[c].quantile(.9)))
                         for c in D if c.startswith("log_v")}
    res["corr_log_implied_vs_log_forecast"] = {n: float(np.corrcoef(np.log(D.v_bs), D[f"log_f_{n}"])[0, 1]) for n in forecasts}
    res["cost"] = dict(ifly_roundtrip_median_usd=float(D.cost_ifly.median()), ifly_cost_over_maxloss_median=float((D.cost_ifly / D.maxloss_ifly).median()),
                       ifly_cost_over_credit_median=float((D.cost_ifly / D.credit_ifly).median()), lstr_premium_median_usd=float(D.premium_lstr.median()))
    combos = [(n, c, f"{n}_{c}") for n in forecasts for c in (FEE_PER_LEG_SIDE if n == "M4" else ("base", "stress"))]
    combos += [("M4", c, f"M4_{sc}_{c}") for sc in SCENARIOS[1:] for c in ("base", "stress")]
    for name, cost, key in combos:
        if True:
            m = {s: D[f"{key}_{s}_mean"].values for s in ("IFLY", "LSTR")}
            sd = {s: D[f"{key}_{s}_sd"].values for s in ("IFLY", "LSTR")}
            best = np.where(m["IFLY"] >= m["LSTR"], "IFLY", "LSTR")
            mb = np.where(best == "IFLY", m["IFLY"], m["LSTR"])
            sb = np.where(best == "IFLY", sd["IFLY"], sd["LSTR"])
            trade = mb > 0
            ub = float(mb[trade].sum())
            se = float(np.sqrt((sb[trade] ** 2).sum())) if trade.any() else np.inf
            unc = {s: (float(m[s].sum()), float(np.sqrt((sd[s] ** 2).sum()))) for s in ("IFLY", "LSTR")}
            ub_unc = max(unc["IFLY"][0], unc["LSTR"][0], 0.0)
            res[key] = dict(trades=int(trade.sum()), short_vol=int((trade & (best == "IFLY")).sum()),
                                         long_vol=int((trade & (best == "LSTR")).sum()), UB_usd=ub, SE_usd=se,
                                         z_UB=ub / se if se > 0 else 0.0, UB_unconditional_best_usd=ub_unc,
                                         z_incremental=(ub - ub_unc) / se if se > 0 else 0.0,
                                         unconditional={s: dict(sum=v[0], z=v[0] / v[1]) for s, v in unc.items()},
                                         naked_short_straddle_mean_usd=float(D[f"{key}_SSTR_mean"].mean()))
    res["decision"] = decide(res)
    res["per_date"] = D.to_dict("records")
    return res


def decide(res: dict) -> dict:
    """Gates are unchanged from v1.0 (Amendment 1 relabels them): they are evaluated in the FAVOURABLE scenario SA, a
    scenario-based feasibility estimate, NOT an upper bound on economic value. A favourable-scenario NO-GO closes the
    route; a GO only permits a Stage 1 design. Other scenarios and wider exit costs are reported, not gated."""
    g = dict(G1_data=res["usable_dates"] >= max(MIN_USABLE, MIN_USABLE_SHARE * res["eligible_dates"]),
             G2_detectable_in_favourable_scenario=res["M4_base"]["z_UB"] >= Z_REQ,
             G3_survives_stress_costs=res["M4_stress"]["UB_usd"] > 0,
             G4_incremental_over_unconditional_VRP=res["M4_base"]["z_incremental"] >= Z_REQ,
             G5_MMF_above_EWMA=res["M4_base"]["UB_usd"] > res["M2_base"]["UB_usd"])
    sens = {k: dict(UB_usd=v["UB_usd"], z_UB=v["z_UB"], z_incremental=v["z_incremental"], trades=v.get("trades"))
            for k, v in res.items() if isinstance(v, dict) and k.startswith("M4_") and "z_UB" in v}
    return dict(gates=g, verdict=("GO_TO_STAGE1_DESIGN (favourable-scenario feasibility only)" if all(g.values()) else "NO-GO"),
                scenario_and_exit_cost_sensitivity=sens)


def ratios_from_forecasts(fc_csv: Path, col: str) -> np.ndarray:
    F = pd.read_csv(fc_csv, index_col=0, parse_dates=True)
    return (F.y / F[col]).values

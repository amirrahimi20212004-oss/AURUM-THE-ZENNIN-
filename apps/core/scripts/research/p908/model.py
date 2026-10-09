"""P908 — retail trend feasibility: the degradation model (Phases 1-8).

No backtest, no parameter search, no strategy. Inputs are literature
anchors, FTMO's published constraints, and stated assumptions; each is a
triangular (low, mode, high) range so the output is a distribution, not a
point. Everything is in ANNUAL Sharpe units; the prop engine's targets are
+0.01/+0.02/+0.03/+0.05 R = 0.159/0.317/0.476/0.794 (P907).

The structural identity this milestone rests on
-----------------------------------------------
A volatility-targeted book of N equal-risk positions with instrument
volatilities v_i and average pairwise position correlation rho carries a
gross notional per unit of portfolio volatility of

    G = sum(1/v_i) / sqrt(N (1 + (N-1) rho))

so an average financing MARKUP f (the part of a CFD swap that a futures
holder does not pay; the rate differential itself is carry, not cost)
costs f * G of Sharpe, independent of the volatility target. Low-
volatility instruments (FX) carry the most notional per unit of risk.
"""

from __future__ import annotations

import json
import math
import random
from pathlib import Path

OUT = Path(__file__).resolve().parents[5] / "docs" / "evidence" / "p908"
ANN = math.sqrt(252)
TARGETS = {"+0.01R": 0.01 * ANN, "+0.02R": 0.02 * ANN, "+0.03R": 0.03 * ANN,
           "+0.05R": 0.05 * ANN}

# ---------------------------------------------------------------- Phase 5
# FTMO universe (Propvator, Aug 2026) grouped into clusters whose trend
# P&L is close to one bet. vol = typical annual volatility (ASSUMED,
# literature-typical). markup = annual CFD financing markup over the
# futures-equivalent cost of carry (ASSUMED range; FTMO's swap tables are
# inside the client area and could not be read).
CLUSTERS = [
    # name, symbols available, independent bets, vol, markup (lo, mode, hi)
    ("US equity index", 4, 1.0, 0.18, (0.015, 0.025, 0.035)),
    ("Europe equity index", 5, 0.8, 0.18, (0.015, 0.025, 0.035)),
    ("Asia-Pacific equity index", 3, 0.8, 0.20, (0.015, 0.025, 0.035)),
    ("USD bloc FX", 7, 1.5, 0.08, (0.004, 0.010, 0.020)),
    ("European crosses FX", 9, 1.5, 0.07, (0.004, 0.010, 0.020)),
    ("JPY / CHF crosses", 8, 1.2, 0.09, (0.004, 0.010, 0.020)),
    ("Commodity FX (AUD, NZD, CAD, NOK)", 6, 1.0, 0.10, (0.004, 0.010, 0.020)),
    ("EM FX (MXN, ZAR, PLN...)", 8, 1.0, 0.12, (0.010, 0.020, 0.040)),
    ("Gold", 3, 1.0, 0.15, (0.010, 0.025, 0.040)),
    ("Silver / PGM", 3, 1.0, 0.25, (0.010, 0.025, 0.040)),
    ("Copper", 1, 1.0, 0.22, (0.010, 0.025, 0.040)),
    ("Crude (WTI, Brent, heating oil)", 3, 1.0, 0.32, (0.000, 0.020, 0.040)),
    ("Natural gas", 1, 1.0, 0.50, (0.000, 0.020, 0.040)),
    ("Grains (corn, wheat, soy)", 3, 1.6, 0.25, (0.000, 0.020, 0.040)),
    ("Softs (cocoa, coffee, sugar, cotton)", 4, 2.4, 0.30, (0.000, 0.020, 0.040)),
    ("Crypto", 30, 1.0, 0.60, (0.050, 0.150, 0.300)),
]
# Institutional universe: ~60-100 futures including 20-30 rate and bond
# markets, which carried an outsized share of trend's 1980-2020 returns.
INSTITUTIONAL_BETS = 30.0
RHO_POS = 0.10          # average correlation between trend POSITIONS across
                        # independent bets (signs vary; literature ~0.05-0.15)


def breadth_sharpe(s1, n_eff, rho=RHO_POS):
    return s1 * math.sqrt(n_eff) / math.sqrt(1 + (n_eff - 1) * rho)


def ftmo_bets(include_crypto=False):
    return sum(c[2] for c in CLUSTERS if include_crypto or c[0] != "Crypto")


def scenario_markets(n_markets, exclude=()):
    """Effective independent bets when a retail trader picks the n most
    independent FTMO markets first (cluster leaders, then members)."""
    order = []
    for name, k, bets, v, mk in CLUSTERS:
        if name == "Crypto" or any(x in name for x in exclude):
            continue
        order.append((bets if k == 1 else 1.0 * min(1.0, bets), v, mk))
        for _ in range(k - 1):
            order.append((max(0.0, (bets - 1.0) / max(k - 1, 1)) if bets > 1 else 0.05,
                          v, mk))
    order.sort(key=lambda t: -t[0])
    take = order[:n_markets]
    return sum(t[0] for t in take), take


# ---------------------------------------------------------------- Phase 4
def gross_notional_per_vol(take, rho=RHO_POS):
    """G = sum(1/v) / sqrt(N(1+(N-1)rho)) over the positions held."""
    n = len(take)
    inv = sum(1 / t[1] for t in take)
    return inv / math.sqrt(n * (1 + (n - 1) * rho))


def financing_drag(take, markups, rho=RHO_POS):
    n = len(take)
    den = math.sqrt(n * (1 + (n - 1) * rho))
    return sum(m / t[1] for t, m in zip(take, markups, strict=True)) / den


def tri(rng, lo, mode, hi):
    return rng.triangular(lo, hi, mode)


# ---------------------------------------------------------------- Phases 2, 7, 8
# Institutional edge (Phase 1): forward-looking GROSS Sharpe of a
# diversified 60-100 market futures trend programme, before fees.
#   Hurst-Ooi-Pedersen 1880-2016: ~0.7-0.8 (after assumed fees)
#   Moskowitz-Ooi-Pedersen 1985-2009: ~1.0+ (vol-scaled, gross)
#   SG Trend Index 2000-2023: 0.47 NET of 2/20-type fees; 2009-2018 ~flat
#   post-publication decay; Huang et al. (2020) / Kim-Tse-Wald (2016) doubts
INSTITUTIONAL_SR = (0.30, 0.55, 0.85)

# Retail replication losses other than breadth and financing (Sharpe):
EXEC_SPREAD = (0.01, 0.03, 0.06)      # CFD spreads vs futures on ~150 trades/yr
REBALANCE = (0.01, 0.02, 0.04)        # vol-target rebalancing turnover
CONSTRUCTION = (0.00, 0.05, 0.12)     # single-speed, equal-risk vs multi-speed blends
WEEKEND_FLAT = (0.03, 0.05, 0.08)     # only if the account must close for weekends
DATA = (0.00, 0.01, 0.03)             # CFD cash-index series vs back-adjusted futures


def degrade(rng, n_markets=20, swing=True, crypto=False, markup_scale=1.0,
            exclude=()):
    inst = tri(rng, *INSTITUTIONAL_SR)
    n_eff, take = scenario_markets(n_markets, exclude)
    if crypto:
        cr = next(c for c in CLUSTERS if c[0] == "Crypto")
        take = [*take, (1.0, cr[3], cr[4])]
        n_eff += 1.0
    # breadth: institutional per-bet Sharpe implied by its own breadth, then
    # re-aggregated over the retail breadth. Bonds/rates trended better than
    # average; losing them costs an extra share.
    s1 = inst / breadth_sharpe(1.0, INSTITUTIONAL_BETS)
    bond_loss = tri(rng, 0.05, 0.12, 0.20)
    retail_gross = breadth_sharpe(s1, n_eff) * (1 - bond_loss)
    markups = [tri(rng, *t[2]) * markup_scale for t in take]
    fin = financing_drag(take, markups)
    other = (tri(rng, *EXEC_SPREAD) + tri(rng, *REBALANCE)
             + tri(rng, *CONSTRUCTION) + tri(rng, *DATA)
             + (0.0 if swing else tri(rng, *WEEKEND_FLAT)))
    net = retail_gross - fin - other
    return {"institutional": inst, "breadth_factor": retail_gross / inst,
            "retail_gross": retail_gross, "financing": fin, "other": other,
            "net": net, "n_eff": n_eff,
            "G": gross_notional_per_vol(take)}


def mc(draws=20000, seed=908, **kw):
    rng = random.Random(seed)
    rs = [degrade(rng, **kw) for _ in range(draws)]
    nets = sorted(r["net"] for r in rs)

    def q(p):
        return nets[int(p * (len(nets) - 1))]
    out = {
        "median": {k: sorted(r[k] for r in rs)[len(rs) // 2]
                   for k in ("institutional", "breadth_factor", "retail_gross",
                             "financing", "other", "net", "n_eff", "G")},
        "net_p10": q(0.10), "net_p50": q(0.50), "net_p90": q(0.90),
        "p_targets": {k: sum(1 for x in nets if x >= t) / len(nets)
                      for k, t in TARGETS.items()},
        "p_positive": sum(1 for x in nets if x > 0) / len(nets),
    }
    return out


def swap_kill(n_markets=20, swing=True):
    """Average financing markup at which the MEDIAN world falls to +0.02 R
    (and to zero): solve f* = (retail_gross - other - target) / G."""
    rng = random.Random(1)
    rs = [degrade(rng, n_markets=n_markets, swing=swing, markup_scale=0.0)
          for _ in range(20000)]
    pre = sorted(r["retail_gross"] - r["other"] for r in rs)
    med_pre = pre[len(pre) // 2]
    p90_pre = pre[int(0.9 * len(pre))]
    _, take = scenario_markets(n_markets)
    G = gross_notional_per_vol(take)
    out = {"G_notional_per_unit_vol": G, "median_pre_financing_sharpe": med_pre,
           "p90_pre_financing_sharpe": p90_pre}
    for k, t in TARGETS.items():
        out[f"kill_{k}_median_world"] = (med_pre - t) / G
        out[f"kill_{k}_p90_world"] = (p90_pre - t) / G
    out["kill_zero_median_world"] = med_pre / G
    return out


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    res = {"targets_sharpe": TARGETS, "clusters": CLUSTERS,
           "ftmo_independent_bets_ex_crypto": ftmo_bets(False),
           "institutional_bets": INSTITUTIONAL_BETS}
    res["diversification"] = {}
    for n in (5, 10, 20, 30, 50):
        n_eff, take = scenario_markets(n)
        res["diversification"][n] = {
            "n_eff": n_eff,
            "breadth_vs_institutional": breadth_sharpe(1, n_eff)
            / breadth_sharpe(1, INSTITUTIONAL_BETS),
            "G": gross_notional_per_vol(take),
            "mc": mc(n_markets=n)}
    res["base"] = mc(n_markets=20)
    res["no_swing_weekend_flat"] = mc(n_markets=20, swing=False)
    res["with_crypto"] = mc(n_markets=20, crypto=True)
    res["markup_half"] = mc(n_markets=20, markup_scale=0.5)
    res["markup_zero"] = mc(n_markets=20, markup_scale=0.0)
    res["swap_kill"] = {n: swap_kill(n) for n in (10, 20, 30)}
    # no-FX books: fewer bets, but far less notional per unit of risk
    res["ex_fx"] = mc(n_markets=20, exclude=("FX",))
    res["ex_fx_n_eff"] = scenario_markets(20, ("FX",))[0]
    res["ex_fx_G"] = gross_notional_per_vol(scenario_markets(20, ("FX",))[1])
    res["ex_fx_ex_equity"] = mc(n_markets=20, exclude=("FX", "equity"))
    (OUT / "model.json").write_text(json.dumps(res, indent=1, default=str))
    b = res["base"]
    print("base median:", {k: round(v, 3) for k, v in b["median"].items()})
    print("net p10/50/90", round(b["net_p10"], 3), round(b["net_p50"], 3),
          round(b["net_p90"], 3), "P targets", {k: round(v, 3) for k, v in b["p_targets"].items()})
    for n, d in res["diversification"].items():
        print(n, "n_eff", round(d["n_eff"], 1), "breadth", round(d["breadth_vs_institutional"], 2),
              "G", round(d["G"], 1), "net50", round(d["mc"]["net_p50"], 3),
              {k: round(v, 3) for k, v in d["mc"]["p_targets"].items()})
    for k in ("no_swing_weekend_flat", "with_crypto", "markup_half", "markup_zero",
              "ex_fx", "ex_fx_ex_equity"):
        print(k, round(res[k]["net_p50"], 3), {a: round(v, 3) for a, v in res[k]["p_targets"].items()})
    for n, d in res["swap_kill"].items():
        print("swap kill", n, {k: round(v, 4) for k, v in d.items()})


if __name__ == "__main__":
    main()

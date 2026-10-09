"""P907 — minimum-edge research prioritisation.

No backtests, no optimisation, no new strategies. Every family's inputs are
JUDGEMENT anchored to (a) Aurum's own verdicts P800-P906, (b) the published
literature named in `anchor`, and (c) the P906 venue registry. They are
written down here so every downstream number can be traced and argued with.

Units
-----
The prop engine (P905/P906) measures edge in R per trade at one trade a
day, whose daily Sharpe is the edge itself. So the targets map to ANNUAL
net Sharpe ratios:

    +0.01 R -> 0.159    +0.02 R -> 0.317    +0.03 R -> 0.476    +0.05 R -> 0.794

A family's natural trade frequency does not change this: what drives a
barrier account is the daily Sharpe of the account's P&L stream.

Per family
----------
pe      P(the gross effect is real today on a prop-tradeable universe)
mu      expected net annual Sharpe | real, after realistic costs at the
        venue (spread, commission, slippage, FTMO overnight financing)
sd      uncertainty about that net Sharpe
drag    the friction drag already netted into mu (annual Sharpe units)
Y       years of evidence Aurum can still test on without having looked at
        it (fresh or pre-design history), as Sharpe-years
cap     RISK CAPACITY: the share of the prop engine's reference volatility
        the family can deploy without breaching the conduct caps P906
        found (FTMO: 1-1.5% risk per trade IDEA, correlated symbols count
        as one idea). The engine's admissible cell (drawdown/7 per trade,
        one trade a day) runs 1.43% daily = 22.7% annual. A family with
        N independent ideas a year and no overlap reaches
        1.43% x sqrt(N); a multi-market book with concurrent independent
        positions reaches the reference. Capital-equivalent edge =
        edge x cap: a real Sharpe that cannot be sized does not pay.
venue   compatibility components in [0,1]:
        (payout frequency, drawdown, consistency, challenge speed) and a
        holding class: intraday | overnight | weekend
"""

from __future__ import annotations

import json
import math
from pathlib import Path
from statistics import NormalDist

N = NormalDist()
TARGETS = {"+0.01R": 0.01, "+0.02R": 0.02, "+0.03R": 0.03, "+0.05R": 0.05}
ANN = math.sqrt(252)
Z_TEST, Z_POWER = 1.645, 0.842   # one-sided 5%, 80% power

F = []


def fam(**k):
    F.append(k)


# ------------------------------------------------------------ inventory
fam(id="H1", cap=0.22, name="Month-end balanced-fund rebalancing (equity vs bond)",
    origin="P903/P904 H1", status="FAIL (registered) - consistent sign, t 3.08 / 1.90 / 3.56",
    mechanism="pensions and balanced funds rebalance to fixed weights at month end; "
              "the equity-bond spread over the last days of the month leans "
              "against the month's relative move",
    holding="3-5 days", trades_yr=12, friction="LOW",
    gross=0.45, drag=0.08, mu=0.37, sd=0.25, pe=0.50, Y=8,
    data="daily SPY/TLT 2002-07 (never examined) + international equity/bond pairs",
    data_cost=100, eng=2, months=2,
    hold="weekend", comps=(0.4, 0.8, 0.5, 0.4),
    anchor="P904 stage_h1 (+63 bp vs 0.8 bp close spread); month-end rebalancing "
           "literature (pension rebalancing flow, 2020s)",
    fric_detail={"spread": "LOW", "commission": "LOW", "slippage": "LOW",
                 "execution": "LOW", "financing": "MEDIUM (3-5 nights)"})

fam(id="TOM", cap=0.22, name="Turn-of-month equity seasonality",
    origin="P902 seasonality (not tested by Aurum)", status="untested; long literature",
    mechanism="month-end cash inflows (salaries, pensions, index funds) buy equities "
              "over the last day and first three days of the month",
    holding="4 days", trades_yr=12, friction="LOW",
    gross=0.35, drag=0.06, mu=0.28, sd=0.20, pe=0.60, Y=40,
    data="daily index closes 1985-2026 (free), 4-6 indices",
    data_cost=0, eng=1, months=1,
    hold="weekend", comps=(0.4, 0.8, 0.5, 0.4),
    anchor="Ariel (1987); Lakonishok-Smidt (1988); McConnell-Xu (2008) "
           "persistence 1926-2005 and in 34 of 35 countries",
    fric_detail={"spread": "LOW", "commission": "LOW", "slippage": "LOW",
                 "execution": "LOW", "financing": "MEDIUM (4 nights long)"})

fam(id="MR_D", cap=0.69, name="Short-horizon index mean reversion (daily bars, 1-5 day holds)",
    origin="P902 #12 equity mean reversion (index form)", status="untested",
    mechanism="liquidity provision after sharp down days; overreaction",
    holding="1-5 days", trades_yr=80, friction="MEDIUM",
    gross=0.50, drag=0.22, mu=0.25, sd=0.30, pe=0.45, Y=20,
    data="daily index closes 1993-2026, 4-6 indices",
    data_cost=0, eng=2, months=3,
    hold="overnight", comps=(0.8, 0.6, 0.9, 0.6),
    anchor="short-term reversal literature (Lehmann 1990; Lo-MacKinlay 1990); "
           "index-level reversal decayed after 2000 but survives in down markets",
    fric_detail={"spread": "MEDIUM", "commission": "LOW", "slippage": "MEDIUM",
                 "execution": "MEDIUM", "financing": "MEDIUM (2-3 nights)"})

fam(id="TREND", cap=1.0, name="Diversified trend following (time-series momentum)",
    origin="P902 #1 (score 69.5)", status="untested by Aurum; century of literature",
    mechanism="under-reaction then herding; hedgers and slow institutions pay; "
              "crisis convexity",
    holding="weeks-months", trades_yr=150, friction="LOW",
    gross=0.45, drag=0.15, mu=0.30, sd=0.20, pe=0.85, Y=35,
    data="daily continuous futures or CFD history for ~25 markets, 1990-2026",
    data_cost=400, eng=3, months=5,
    hold="weekend", comps=(0.3, 0.5, 0.4, 0.4),
    anchor="Moskowitz-Ooi-Pedersen (2012); Hurst-Ooi-Pedersen (2017) century "
           "of evidence; post-2010 Sharpe roughly halved",
    fric_detail={"spread": "LOW", "commission": "LOW", "slippage": "LOW",
                 "execution": "LOW", "financing": "HIGH (index longs, FX markups, weeks)"})

fam(id="XSMOM", cap=0.7, name="Cross-asset / dual momentum and index rotation",
    origin="P902 #8 / #16", status="untested",
    mechanism="cross-sectional momentum across indices and asset classes",
    holding="1 month", trades_yr=24, friction="LOW",
    gross=0.30, drag=0.08, mu=0.20, sd=0.20, pe=0.60, Y=30,
    data="monthly index returns", data_cost=0, eng=2, months=3,
    hold="weekend", comps=(0.2, 0.5, 0.5, 0.3),
    anchor="Asness-Moskowitz-Pedersen (2013); few markets limit breadth",
    fric_detail={"spread": "LOW", "commission": "LOW", "slippage": "LOW",
                 "execution": "LOW", "financing": "MEDIUM"})

fam(id="FXCARRY", cap=0.7, name="FX carry (+ momentum)", origin="P902 #6 / #10",
    status="untested", mechanism="UIP failure; crash-risk premium",
    holding="1 month+", trades_yr=24, friction="HIGH",
    gross=0.40, drag=0.28, mu=0.12, sd=0.25, pe=0.70, Y=30,
    data="FX spot + rates", data_cost=0, eng=2, months=3,
    hold="weekend", comps=(0.2, 0.5, 0.6, 0.3),
    anchor="Lustig-Roussanov-Verdelhan (2011); CFD swap markups take most of the differential",
    fric_detail={"spread": "LOW", "commission": "LOW", "slippage": "LOW",
                 "execution": "LOW", "financing": "EXTREME (swap markup vs rate differential)"})

fam(id="CMDMOM", cap=0.6, name="Commodity momentum / hedging pressure (COT)",
    origin="P902 #9 / #18", status="untested",
    mechanism="inventory shocks; hedgers pay for insurance",
    holding="weeks-months", trades_yr=40, friction="MEDIUM",
    gross=0.30, drag=0.12, mu=0.15, sd=0.25, pe=0.50, Y=25,
    data="commodity futures + CFTC COT", data_cost=200, eng=3, months=4,
    hold="weekend", comps=(0.3, 0.5, 0.4, 0.3),
    anchor="Gorton-Hayashi-Rouwenhorst; few commodity CFDs at FTMO",
    fric_detail={"spread": "MEDIUM", "commission": "LOW", "slippage": "LOW",
                 "execution": "LOW", "financing": "HIGH"})

fam(id="VOLTGT", cap=1.0, name="Volatility targeting (overlay)", origin="P902 #4 / P903 D1",
    status="overlay only; D1 vol-control FLOW failed P904",
    mechanism="volatility clusters and is forecastable; returns are not",
    holding="as host strategy", trades_yr=0, friction="LOW",
    gross=0.08, drag=0.02, mu=0.06, sd=0.08, pe=0.55, Y=30,
    data="as host", data_cost=0, eng=1, months=1,
    hold="intraday", comps=(0.7, 0.9, 0.8, 0.6),
    anchor="Moreira-Muir (2017); Cederburg et al. (2020) out-of-sample doubts",
    fric_detail={"spread": "LOW", "commission": "LOW", "slippage": "LOW",
                 "execution": "LOW", "financing": "n/a"},
    overlay=True)

fam(id="MR_ID", cap=1.0, name="Intraday index mean reversion / gap fade (futures)",
    origin="P902 #17 futures mean reversion; P829/P834 mirror of ORB",
    status="untested directly; ORB mirror evidence null after P834",
    mechanism="overnight gaps overshoot when liquidity is thin",
    holding="minutes-hours", trades_yr=250, friction="EXTREME",
    gross=0.50, drag=0.60, mu=-0.10, sd=0.35, pe=0.35, Y=10,
    data="1-min ES/NQ 2016-2026 (held)", data_cost=0, eng=3, months=3,
    hold="intraday", comps=(0.9, 0.7, 0.8, 0.8),
    anchor="P906 friction: 0.06 R/trade at 12-pt MES stops = 0.95 annual Sharpe at one trade a day",
    fric_detail={"spread": "EXTREME", "commission": "HIGH", "slippage": "HIGH",
                 "execution": "EXTREME", "financing": "none"})

fam(id="ORB", cap=1.0, name="Opening-range breakout (P800-P834 programme)", origin="P800-P834",
    status="KILLED - P834 verdict A (bar-resolution look-ahead)",
    mechanism="opening auction imbalance continuation",
    holding="hours", trades_yr=250, friction="HIGH",
    gross=0.15, drag=0.50, mu=-0.30, sd=0.25, pe=0.10, Y=10,
    data="held", data_cost=0, eng=1, months=0,
    hold="intraday", comps=(0.9, 0.7, 0.6, 0.8),
    anchor="P833 panel +0.009 R t 1.31 before P834's +0.027-0.034 R look-ahead",
    fric_detail={"spread": "HIGH", "commission": "MEDIUM", "slippage": "HIGH",
                 "execution": "HIGH", "financing": "none"})

fam(id="OVN", cap=1.0, name="Overnight equity drift (close-to-open long)",
    origin="P902 seasonality", status="untested",
    mechanism="equity premium earned overnight; intraday selling pressure",
    holding="1 night", trades_yr=252, friction="HIGH",
    gross=0.60, drag=0.58, mu=0.02, sd=0.25, pe=0.60, Y=25,
    data="daily open/close", data_cost=0, eng=1, months=1,
    hold="overnight", comps=(0.9, 0.6, 0.7, 0.4),
    anchor="Cliff-Cooper-Gulen (2008); Lou-Polk-Skouras (2019). A 1-night "
           "FTMO financing charge (~2-3 bp, triple Wednesday) is the size of the effect",
    fric_detail={"spread": "MEDIUM", "commission": "LOW", "slippage": "LOW",
                 "execution": "LOW", "financing": "EXTREME (every night)"})

fam(id="FOMC", cap=0.18, name="Pre-FOMC announcement drift", origin="P826 FOMC exclusion",
    status="untested", mechanism="risk premium resolved before scheduled policy news",
    holding="24 h", trades_yr=8, friction="LOW",
    gross=0.20, drag=0.04, mu=0.12, sd=0.20, pe=0.30, Y=12,
    data="index + FOMC calendar", data_cost=0, eng=1, months=1,
    hold="overnight", comps=(0.2, 0.8, 0.4, 0.2),
    anchor="Lucca-Moench (2015); weakened after 2015 (Kurov et al. 2021)",
    fric_detail={"spread": "LOW", "commission": "LOW", "slippage": "LOW",
                 "execution": "LOW", "financing": "LOW"})

fam(id="FLOWS", cap=1.0, name="LETF / dealer gamma / vol-control / CTA / OPEX / month-end liquidity flows",
    origin="P903/P904 A1 B1 D1 F1 I1 H2", status="KILLED - P904, all FAIL; A1 contradicted",
    mechanism="mechanical end-of-day hedging and rebalancing flows",
    holding="minutes-days", trades_yr=150, friction="MEDIUM",
    gross=0.10, drag=0.15, mu=-0.05, sd=0.20, pe=0.12, Y=10,
    data="held", data_cost=0, eng=1, months=0,
    hold="intraday", comps=(0.8, 0.7, 0.7, 0.6),
    anchor="P904: same effect in GLD/TLT where no LETF flow exists; absent in tradable futures",
    fric_detail={"spread": "MEDIUM", "commission": "MEDIUM", "slippage": "MEDIUM",
                 "execution": "MEDIUM", "financing": "none"})

fam(id="TERM", cap=0.7, name="Futures term structure / roll yield / calendar spreads",
    origin="P902 #26/#29/#31 (removed)", status="no venue",
    mechanism="convenience yield, storage, hedging premia",
    holding="weeks", trades_yr=24, friction="MEDIUM",
    gross=0.40, drag=0.15, mu=0.25, sd=0.25, pe=0.70, Y=25,
    data="full futures curves (not held)", data_cost=1500, eng=4, months=6,
    hold="weekend", comps=(0.2, 0.5, 0.5, 0.3), no_venue=True,
    anchor="Koijen-Moskowitz-Pedersen-Vrugt (2018) carry; but futures prop is "
           "intraday-only and FTMO CFDs net the roll into financing",
    fric_detail={"spread": "MEDIUM", "commission": "LOW", "slippage": "LOW",
                 "execution": "MEDIUM", "financing": "absorbed by CFD roll"})

fam(id="VALUE", cap=0.3, name="Value (index/commodity), macro momentum, multifactor",
    origin="P902 #11/#15/#20/#40", status="too slow / data-heavy",
    mechanism="long-horizon reversal; slow pricing of fundamentals",
    holding="months-years", trades_yr=6, friction="LOW",
    gross=0.30, drag=0.05, mu=0.15, sd=0.20, pe=0.60, Y=15,
    data="fundamentals, macro releases", data_cost=1000, eng=5, months=9,
    hold="weekend", comps=(0.05, 0.4, 0.5, 0.1),
    anchor="Asness et al. (2013); horizons far beyond prop payout windows",
    fric_detail={"spread": "LOW", "commission": "LOW", "slippage": "LOW",
                 "execution": "LOW", "financing": "HIGH (months)"})

fam(id="PAIRS", cap=1.0, name="Pairs / relative value (ES-NQ, GC-SI, crypto RV)",
    origin="P902 #19/#43", status="untested",
    mechanism="temporary relative mispricing of linked contracts",
    holding="hours-days", trades_yr=100, friction="HIGH",
    gross=0.30, drag=0.30, mu=0.0, sd=0.25, pe=0.30, Y=10,
    data="held (ES/NQ)", data_cost=0, eng=3, months=3,
    hold="intraday", comps=(0.8, 0.7, 0.7, 0.5),
    anchor="two legs double friction; relationships break",
    fric_detail={"spread": "HIGH", "commission": "HIGH", "slippage": "MEDIUM",
                 "execution": "HIGH", "financing": "none intraday"})

fam(id="CRYPTO", cap=0.8, name="Crypto trend / momentum (CFD)", origin="P902 #21/#24",
    status="untested", mechanism="retail herding, attention",
    holding="days-weeks", trades_yr=60, friction="HIGH",
    gross=0.70, drag=0.50, mu=0.15, sd=0.40, pe=0.50, Y=8,
    data="coin prices 2017-2026", data_cost=0, eng=2, months=2,
    hold="weekend", comps=(0.5, 0.3, 0.4, 0.5),
    anchor="crypto TSMOM literature 2015-2021; CFD financing and spreads at "
           "prop firms not verified (P906)",
    fric_detail={"spread": "HIGH", "commission": "MEDIUM", "slippage": "MEDIUM",
                 "execution": "MEDIUM", "financing": "EXTREME (unverified)"})

fam(id="SR_LEVELS", cap=1.0, name="Support / resistance, round numbers", origin="P902 #22",
    status="untested", mechanism="resting-order clustering",
    holding="minutes-hours", trades_yr=250, friction="EXTREME",
    gross=0.20, drag=0.60, mu=-0.35, sd=0.25, pe=0.20, Y=10,
    data="intraday", data_cost=0, eng=2, months=2,
    hold="intraday", comps=(0.9, 0.7, 0.7, 0.7),
    anchor="effect small relative to tick-level friction; definition invites mining",
    fric_detail={"spread": "EXTREME", "commission": "HIGH", "slippage": "HIGH",
                 "execution": "HIGH", "financing": "none"})

# ------------------------------------------------------------ venues
# Which holding classes each venue admits (P906 registry; FTMO Futures
# FAQ: positions must be flat before 4:10 pm ET).
VENUES = {
    "FTMO 1-Step (CFD)": {"intraday": 1.0, "overnight": 1.0, "weekend": 0.6,
                          "cons": 0.5},
    "FTMO 2-Step (CFD)": {"intraday": 1.0, "overnight": 1.0, "weekend": 0.6,
                          "cons": 1.0},
    "FundedNext Flex (futures)": {"intraday": 1.0, "overnight": 0.0,
                                  "weekend": 0.0, "cons": 0.6},
    "Topstep / futures prop": {"intraday": 1.0, "overnight": 0.0,
                               "weekend": 0.0, "cons": 0.8},
    "Instant (FN Direct)": {"intraday": 1.0, "overnight": 0.0, "weekend": 0.0,
                            "cons": 0.3},
}
# weekend = 0.6 at FTMO: the funded Standard account must close before the
# weekend; the Swing account type may hold (price/leverage not verified).


def venue_fit(f, v):
    gate = VENUES[v][f["hold"]]
    if gate == 0 or f.get("no_venue"):
        return 0.0
    pay, dd, cons, chal = f["comps"]
    # venue "cons" is leniency: 1 = no consistency rule, lower = stricter.
    # A family's own consistency score matters only as far as the rule binds.
    vc = VENUES[v]["cons"]
    cons_eff = cons + (1 - cons) * vc
    comps = (pay, dd, cons_eff, chal, gate)
    return math.prod(comps) ** (1 / len(comps))


def power(sr, years):
    if sr <= 0:
        return 0.05
    return N.cdf(sr * math.sqrt(years) - Z_TEST)


def years_needed(sr):
    return ((Z_TEST + Z_POWER) / sr) ** 2


def score(f):
    out = {k: f[k] for k in ("id", "name", "origin", "status", "mechanism", "cap",
                             "holding", "trades_yr", "friction", "gross",
                             "drag", "mu", "sd", "pe", "Y", "data",
                             "data_cost", "eng", "months", "hold",
                             "anchor", "fric_detail")}
    p_surv = N.cdf(f["mu"] / f["sd"])
    out["p_survive_friction"] = p_surv
    out["p_targets"] = {k: f["pe"] * N.cdf((f["mu"] - x * ANN) / f["sd"])
                        for k, x in TARGETS.items()}
    c = f["cap"]
    out["p_targets_capital"] = {
        k: f["pe"] * N.cdf((f["mu"] * c - x * ANN) / (f["sd"] * c))
        for k, x in TARGETS.items()}
    out["edge_R_expected"] = f["mu"] / ANN
    out["capital_edge_R_expected"] = f["mu"] * c / ANN
    out["p_validate"] = power(f["mu"], f["Y"])
    out["p_validate_at_0.02R"] = power(0.02 * ANN, f["Y"])
    out["years_needed_0.02R"] = years_needed(0.02 * ANN)
    out["years_needed_mu"] = years_needed(f["mu"]) if f["mu"] > 0 else None
    fits = {v: venue_fit(f, v) for v in VENUES}
    out["venue_fit"] = fits
    out["best_venue"] = max(fits, key=fits.get)
    out["venue_fit_best"] = max(fits.values())
    out["p_fit"] = out["venue_fit_best"] * c
    out["ERV"] = f["pe"] * p_surv * out["p_validate"] * out["p_fit"]
    out["ERV_0.02"] = (out["p_targets_capital"]["+0.02R"]
                       * out["p_validate_at_0.02R"] * out["venue_fit_best"])
    # research cost / duration / difficulty scores, 0 (easy) - 10 (hard)
    out["cost_score"] = min(10, round(f["data_cost"] / 200 + f["eng"], 1))
    out["duration_score"] = min(10, round(f["months"] * 1.2, 1))
    out["difficulty_score"] = min(10, round(10 * (1 - out["p_validate"]), 1))
    out["overlay"] = f.get("overlay", False)
    return out


def main():
    rows = [score(f) for f in F]
    ranked = sorted((r for r in rows if not r["overlay"]),
                    key=lambda r: -r["ERV"])
    for i, r in enumerate(ranked, 1):
        r["rank"] = i
    best = max(r["ERV"] for r in ranked)
    for r in rows:
        r["kill"] = (not r["overlay"]) and (r["ERV"] < 0.25 * best)
    out = Path(__file__).resolve().parents[5] / "docs" / "evidence" / "p907"
    out.mkdir(parents=True, exist_ok=True)
    first, top3 = robustness()
    (out / "families.json").write_text(json.dumps(
        {"targets_sharpe": {k: x * ANN for k, x in TARGETS.items()},
         "rows": rows,
         "robustness": {"first": first, "top3": top3, "draws": 4000,
                        "noise": 0.3},
         "capital_value": capital_value()}, indent=1))
    for r in sorted(rows, key=lambda r: -r["ERV"]):
        t = r["p_targets_capital"]
        print(f"{r['id']:9s} ERV {r['ERV']:.3f} ERV02 {r['ERV_0.02']:.3f} pe {r['pe']:.2f} "
              f"surv {r['p_survive_friction']:.2f} val {r['p_validate']:.2f} "
              f"fit {r['p_fit']:.2f} ({r['best_venue'][:12]}) "
              f"P01 {t['+0.01R']:.2f} P02 {t['+0.02R']:.2f} P03 {t['+0.03R']:.2f} "
              f"P05 {t['+0.05R']:.2f} {'KILL' if r['kill'] else ''}")



def robustness(draws=4000, noise=0.3, seed=907):
    """Perturb every judgement input multiplicatively by U(1-noise, 1+noise)
    (probabilities clipped to [0.01, 0.99]) and count how often each family
    ranks first, and in the top three, on ERV."""
    import random
    rng = random.Random(seed)
    first, top3 = {}, {}
    base = [f for f in F if not f.get("overlay")]
    for _ in range(draws):
        rows = []
        for f in base:
            g = dict(f)
            for k in ("mu", "sd", "Y", "cap"):
                g[k] = f[k] * rng.uniform(1 - noise, 1 + noise)
            g["pe"] = min(0.99, max(0.01, f["pe"] * rng.uniform(1 - noise, 1 + noise)))
            g["cap"] = min(1.0, g["cap"])
            g["comps"] = tuple(min(1.0, c * rng.uniform(1 - noise, 1 + noise))
                               for c in f["comps"])
            rows.append(score(g))
        rows.sort(key=lambda r: -r["ERV"])
        first[rows[0]["id"]] = first.get(rows[0]["id"], 0) + 1
        for r in rows[:3]:
            top3[r["id"]] = top3.get(r["id"], 0) + 1
    return ({k: v / draws for k, v in sorted(first.items(), key=lambda t: -t[1])},
            {k: v / draws for k, v in sorted(top3.items(), key=lambda t: -t[1])})


def _interp(best, x, m):
    from itertools import pairwise
    for a, b in pairwise(sorted(best)):
        if a <= x <= b:
            ra, rb = best[a][m], best[b][m]
            return ra + (x - a) / (b - a) * (rb - ra)
    return None


def capital_value():
    """ECAV (12 months, $1,000 of fees) at a net +0.02 / +0.05 R edge, read
    from P906's threshold runs (admissible policy, i.i.d. daily stream)."""
    p = Path(__file__).resolve().parents[5] / "docs" / "evidence" / "p906" / "thresholds.json"
    th = json.loads(p.read_text())
    pts = {}
    for r in th["rows"]:
        kind, key, pname, e = r["label"].split("|")
        if kind == "PROG" and pname in ("ADM1", "ADM3"):
            pts.setdefault(key, {}).setdefault(float(e), []).append(r)
    out = {}
    for key, d in pts.items():
        best = {e: max(rs, key=lambda r: r["ecav"]) for e, rs in d.items()}
        out[key] = {f"{lab}_{m}": _interp(best, x, m) for lab, x in
                    (("0.00", 0.0), ("+0.02", 0.02), ("+0.05", 0.05))
                    for m in ("ecav", "p_pay90", "p_pay", "p_loss")}
    return out


if __name__ == "__main__":
    main()

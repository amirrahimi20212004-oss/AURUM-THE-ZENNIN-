"""AREE S02: MONTH_END_REBAL, exploratory falsification run.

    python3 s02_month_end.py audit   # causality gate on real data: signals only, NO outcomes
    AREE_S02_APPROVED=<prereg sha256> python3 s02_month_end.py run

`run` refuses unless:
* the preregistration hash equals PREREG_SHA, and
* AREE_S02_APPROVED equals that hash (the owner's explicit approval),
and the causality audit passes. Reads 2008-2022 only (lse.guard).
"""

from __future__ import annotations

import hashlib
import json
import math
import os
import sys
from datetime import date
from pathlib import Path

import s02_core as C  # noqa: N812
import s02_data as D  # noqa: N812

EV = Path(__file__).resolve().parents[5] / "docs" / "evidence" / "aree"
PREREG = EV / "10-s02-preregistration.md"
PREREG_SHA = "4df94306fc0f89c807a2144963293afcf84d9bb054a2ebf8a4ee35b4fe6641e0"
EQ, BD, ALT_EQ, CTRL = "SPY", "TLT", "QQQ", "GLD"
HAC_LAG = 3
ALPHA = 0.05
EPISODES = {
    f"{y}-{m:02d}"
    for y, m in [(2008, m) for m in range(9, 13)]
    + [(2009, m) for m in range(1, 7)]
    + [(2020, m) for m in range(2, 7)]
    + [(2022, m) for m in range(1, 13)]
}
# Measured close-window round-trip costs (P904 closespread, bp) and FTMO swaps (P910).
COST_BP = {"SPY": 0.148, "TLT": 0.655}
FTMO_SWAP_PCT_YR = {"long": 4.17909, "short": 3.75418}  # US500.cash, both are charges


def load() -> tuple[list[date], dict[str, list[float]]]:
    days = D.sessions(D.FIRST, D.LAST)
    tr: dict[str, list[float]] = {}
    for s in (EQ, BD, ALT_EQ, CTRL):
        rows = D.candles_1d(s)
        close = {date.fromisoformat(str(r["ts"])[:10]): float(r["close"]) for r in rows}  # type: ignore[arg-type]
        divs: dict[date, float] = {}
        for x in D.reference("dividends", s):
            dd = date.fromisoformat(str(x["effective_date"])[:10])
            divs[dd] = divs.get(dd, 0.0) + float(x["dividend_amount"])  # type: ignore[arg-type]
        tr[s] = C.total_return_index(days, close, divs)
    return days, tr


def signals(
    tr: dict[str, list[float]],
    evs: list[C.Event],
    eq: str = EQ,
    bd: str = BD,
    kind: str = "mtd",
) -> list[float]:
    out = []
    for ev in evs:
        ve, vb = C.View(tr[eq], ev.d - 1), C.View(tr[bd], ev.d - 1)
        out.append(
            C.mtd_signal(ve, vb, ev) if kind == "mtd" else C.trailing_signal(ve, vb, ev)
        )
    return out


def audit(days: list[date], tr: dict[str, list[float]]) -> dict[str, object]:
    """Poison every value after D-1 and require identical signals. No outcomes."""
    bad = 0
    evs = (
        C.events(days)
        + C.events(days, anchor="mid")
        + C.events(days, k=3)
        + C.events(days, k=10)
    )
    for kind in ("mtd", "trailing"):
        ok_evs = [e for e in evs if kind == "mtd" or e.d - 22 >= 0]
        base = signals(tr, ok_evs, kind=kind)
        for ev, x in zip(ok_evs, base, strict=True):
            pt = {s: v[: ev.d] + [1e9] * (len(v) - ev.d) for s, v in tr.items()}
            if signals(pt, [ev], kind=kind)[0] != x:
                bad += 1
    return {
        "events_checked": len(evs),
        "violations": bad,
        "primary_events": len(C.events(days)),
        "placebo_events": len(C.events(days, anchor="mid")),
        "quarter_end_events": sum(e.quarter_end for e in C.events(days)),
    }


def slope(x: list[float], y: list[float]) -> dict[str, float]:
    r = C.ols_hac([[1.0, xi] for xi in x], y, HAC_LAG)
    return {
        "beta": r["beta"][1],
        "se": r["se"][1],
        "t": r["t"][1],
        "rho": C.corr(x, y),
        "n": len(x),
    }


def one_sided_p(t: float) -> float:
    return 0.5 * math.erfc(-t / math.sqrt(2))  # P(Z <= t): small when t << 0


def run(days: list[date], tr: dict[str, list[float]]) -> dict[str, object]:
    pe = C.events(days)
    x = signals(tr, pe)
    y = [C.spread_return(tr[EQ], tr[BD], e.d, e.e) for e in pe]
    res: dict[str, object] = {"n_events": len(pe)}
    a1 = slope(x, y)
    # B1: month-end slope minus placebo slope on the same months.
    # Influence functions per month, Newey-West on the paired difference.
    pl = {e.month: e for e in C.events(days, anchor="mid")}
    idx = [i for i, e in enumerate(pe) if e.month in pl]
    pev = [pl[pe[i].month] for i in idx]
    xp = signals(tr, pev)
    yp = [C.spread_return(tr[EQ], tr[BD], e.d, e.e) for e in pev]
    b_me, psi_me = C.slope_influence([x[i] for i in idx], [y[i] for i in idx])
    b_pl, psi_pl = C.slope_influence(xp, yp)
    se_d = math.sqrt(
        C.nw_var([a - b for a, b in zip(psi_me, psi_pl, strict=True)], HAC_LAG)
    )
    se_pl = math.sqrt(C.nw_var(psi_pl, HAC_LAG))
    b1 = {
        "beta_month_end": b_me,
        "beta_placebo": b_pl,
        "diff": b_me - b_pl,
        "se": se_d,
        "t": (b_me - b_pl) / se_d,
        "placebo_t": b_pl / se_pl,
        "n_months": len(idx),
    }
    p = {"A1": one_sided_p(a1["t"]), "B1": one_sided_p(b1["t"])}
    holm = sorted(p.items(), key=lambda kv: kv[1])
    adj, run_max = {}, 0.0
    for i, (k, v) in enumerate(holm):
        run_max = max(run_max, min(1.0, (2 - i) * v))
        adj[k] = run_max
    res["A1"] = {
        **a1,
        "p_one": p["A1"],
        "p_holm": adj["A1"],
        "ci95_beta": [a1["beta"] - 1.96 * a1["se"], a1["beta"] + 1.96 * a1["se"]],
        "bp_per_100bp_signal": a1["beta"] * 100,
    }
    res["B1"] = {**b1, "p_one": p["B1"], "p_holm": adj["B1"]}

    def hac_t(xs: list[float], ys: list[float]) -> float:
        return C.ols_hac([[1.0, v] for v in xs], ys, HAC_LAG)["t"][1]

    lag_t = hac_t(x[:-1], y[1:])
    keep = [i for i, e in enumerate(pe) if e.month not in EPISODES]
    ex = slope([x[i] for i in keep], [y[i] for i in keep])
    variants: dict[str, dict[str, float]] = {}
    for nm, k in (("V1_k3", 3), ("V2_k10", 10)):
        ev = C.events(days, k=k)
        variants[nm] = slope(
            signals(tr, ev), [C.spread_return(tr[EQ], tr[BD], e.d, e.e) for e in ev]
        )
    ev3 = [e for e in pe if e.e + 1 < len(days)]
    variants["V3_to_E_plus_1"] = slope(
        signals(tr, ev3), [C.spread_return(tr[EQ], tr[BD], e.d, e.e + 1) for e in ev3]
    )
    ev4 = [e for e in pe if e.d - 22 >= 0]
    variants["V4_trailing21"] = slope(
        signals(tr, ev4, kind="trailing"),
        [C.spread_return(tr[EQ], tr[BD], e.d, e.e) for e in ev4],
    )
    ev5 = [C.Event(e.month, e.e_prev, e.d + 1, e.e, e.quarter_end) for e in pe]
    variants["V5_signal_D_entry_D1"] = slope(
        signals(tr, ev5), [C.spread_return(tr[EQ], tr[BD], e.d, e.e) for e in ev5]
    )
    variants["V6_QQQ_TLT"] = slope(
        signals(tr, pe, eq=ALT_EQ),
        [C.spread_return(tr[ALT_EQ], tr[BD], e.d, e.e) for e in pe],
    )
    n_neg = sum(v["beta"] < 0 for v in variants.values())
    pos = [i for i, xi in enumerate(x) if xi > 0]
    neg_i = [i for i, xi in enumerate(x) if xi <= 0]
    t_pos = hac_t([x[i] for i in pos], [y[i] for i in pos])
    t_neg = hac_t([x[i] for i in neg_i], [y[i] for i in neg_i])
    qs = sorted(x)
    lo_c, hi_c = qs[int(len(qs) * 0.2)], qs[int(len(qs) * 0.8)]
    ext = [i for i, xi in enumerate(x) if xi < lo_c or xi >= hi_c]
    t_ext = C.ols_hac(
        [[1.0, 1.0 if x[i] >= hi_c else 0.0] for i in ext], [y[i] for i in ext], HAC_LAG
    )
    cuts = [qs[int(len(qs) * j / 5)] for j in range(1, 5)]
    bins: dict[int, list[float]] = {}
    for xi, yi in zip(x, y, strict=True):
        bins.setdefault(sum(xi >= c for c in cuts), []).append(yi)
    q_means = [sum(bins[j]) / len(bins[j]) for j in sorted(bins)]
    leq = slope(x, [math.log(tr[EQ][e.e] / tr[EQ][e.d]) for e in pe])
    lbd = slope(x, [math.log(tr[BD][e.e] / tr[BD][e.d]) for e in pe])
    qrows = [
        [1.0, float(e.quarter_end), xi, xi * e.quarter_end]
        for e, xi in zip(pe, x, strict=True)
    ]
    q = C.ols_hac(qrows, y, HAC_LAG)
    stats_in = {
        "lag_t": lag_t,
        "placebo_t": b1["placebo_t"],
        "beta_excl": ex["beta"],
        "variants_negative": float(n_neg),
        "t_pos_side": t_pos,
        "t_neg_side": t_neg,
        "extreme_contrast_t": t_ext["t"][1],
        "equity_leg_t": leq["t"],
        "bond_leg_t": lbd["t"],
        "gamma_t": q["t"][3],
    }
    f: dict[str, object] = {
        "verdicts_fired": C.falsifier_verdicts(stats_in),
        "statistics": stats_in,
        "detail": {
            "episodes_excluded": ex,
            "variants": variants,
            "quintile_mean_y_bp": [m * 1e4 for m in q_means],
            "quintile_spearman": C.spearman([float(j) for j in sorted(bins)], q_means),
            "extreme_contrast_bp": t_ext["beta"][1] * 1e4,
            "equity_leg": leq,
            "bond_leg": lbd,
            "quarter_end_gamma": {
                "gamma": q["beta"][3],
                "se": q["se"][3],
                "t": q["t"][3],
            },
        },
    }
    res["falsifiers"] = f
    # reported, not gated
    gx = [math.log(tr[CTRL][e.d - 1] / tr[CTRL][e.e_prev]) for e in pe]
    gy = [math.log(tr[CTRL][e.e] / tr[CTRL][e.d]) for e in pe]
    res["R1_gld_own_drift"] = slope(gx, gy)
    res["R2_gld_on_stock_bond_signal"] = slope(x, gy)
    nxt = [
        (xi, C.spread_return(tr[EQ], tr[BD], e.e, e.e + 5))
        for e, xi in zip(pe, x, strict=True)
        if e.e + 5 < len(days)
    ]
    res["R3_post_window_next5"] = slope([a for a, _ in nxt], [b for _, b in nxt])
    # R4: the one event whose D placement used an unscheduled closure (Sandy, 2012-10-29/30)
    k4 = [i for i, e in enumerate(pe) if e.month != "2012-10"]
    res["R4_without_2012_10"] = slope([x[i] for i in k4], [y[i] for i in k4])

    # Claim C: descriptive economics of the sign trade (never a deployability claim)
    sgn = [-1.0 if xi > 0 else 1.0 for xi in x]
    gross = [s * yi * 1e4 for s, yi in zip(sgn, y, strict=True)]
    spy_leg = [
        s * math.log(tr[EQ][e.e] / tr[EQ][e.d]) * 1e4
        for s, e in zip(sgn, pe, strict=True)
    ]
    rt2 = COST_BP["SPY"] + COST_BP["TLT"]
    nights = [(days[e.e] - days[e.d]).days for e in pe]
    swap = [
        n * (FTMO_SWAP_PCT_YR["long" if s > 0 else "short"] * 100 / 365)
        for n, s in zip(nights, sgn, strict=True)
    ]

    def summ(v: list[float]) -> dict[str, float]:
        m = sum(v) / len(v)
        sd = math.sqrt(sum((z - m) ** 2 for z in v) / (len(v) - 1))
        return {
            "mean_bp": m,
            "t_iid": m / (sd / math.sqrt(len(v))),
            "worst_bp": min(v),
            "n": len(v),
        }

    res["C_economics"] = {
        "spread_gross": summ(gross),
        "spread_net_measured_cost": summ([g - rt2 for g in gross]),
        "spread_net_5x_cost": summ([g - 5 * rt2 for g in gross]),
        "spy_leg_gross": summ(spy_leg),
        "ftmo_us500_leg_net_swaps_1bp_rt": summ(
            [s_ - sw - 1.0 for s_, sw in zip(spy_leg, swap, strict=True)]
        ),
        "events_per_year": len(pe) / 15,
        "mean_calendar_nights": sum(nights) / len(nights),
    }
    res["status"] = status(res)
    return res


def status(r: dict[str, object]) -> dict[str, str]:
    a1, b1 = r["A1"], r["B1"]
    f = r["falsifiers"]
    claim_a = "SUPPORTED (EXPLORATORY)" if a1["p_holm"] < ALPHA else "NOT SUPPORTED"  # type: ignore[index]
    failed = [k for k, fired in f["verdicts_fired"].items() if fired]  # type: ignore[index]
    if claim_a.startswith("NOT"):
        claim_b = "NOT EVALUATED (A not supported)"
    elif failed:
        claim_b = "INCONSISTENT WITH REBALANCING: " + ", ".join(failed)
    elif b1["p_holm"] < ALPHA:  # type: ignore[index]
        claim_b = "CONSISTENT WITH REBALANCING (EXPLORATORY)"
    else:
        claim_b = "UNRESOLVED (no falsifier fired; month-end vs placebo not separated)"
    return {
        "claim_A": claim_a,
        "claim_B": claim_b,
        "claim_C": "DESCRIPTIVE ONLY: no deployability claim (preregistration section 7)",
        "overall": "EXPLORATORY: 2008-2022 previously read by P904; cannot confirm",
    }


def approved() -> str:
    """Return the preregistration sha if `run` may proceed, else exit."""
    if not PREREG.exists():
        sys.exit(f"no preregistration at {PREREG}")
    sha = hashlib.sha256(PREREG.read_bytes()).hexdigest()
    if sha != PREREG_SHA:
        sys.exit(f"preregistration changed: {sha} != {PREREG_SHA}")
    if os.environ.get("AREE_S02_APPROVED") != sha:
        sys.exit("not approved: set AREE_S02_APPROVED to the preregistration sha256")
    return sha


def main() -> None:
    cmd = sys.argv[1:2]
    if cmd not in (["audit"], ["run"]):
        sys.exit(__doc__)
    sha = approved() if cmd == ["run"] else None  # refuse BEFORE any data is loaded
    days, tr = load()
    a = audit(days, tr)
    if cmd == ["audit"]:
        (EV / "s02_causality_audit.json").write_text(json.dumps(a, indent=1))
        print(json.dumps(a, indent=1))
        return
    if a["violations"]:
        sys.exit(f"INVALID IMPLEMENTATION: causality audit {a}")
    res = run(days, tr)
    res.update({"causality_audit": a, "prereg_sha256": sha})
    (EV / "s02_results.json").write_text(json.dumps(res, indent=1, default=str))
    print(json.dumps(res["status"], indent=1))


if __name__ == "__main__":
    main()

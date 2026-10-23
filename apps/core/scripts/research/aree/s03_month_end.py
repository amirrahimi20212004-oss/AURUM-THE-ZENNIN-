"""AREE S03: month-end last-hour US-index pressure (EXPLORATORY).

    python3 s03_month_end.py audit   # causality gate on real data: signals only, NO outcomes
    AREE_S03_APPROVED=<prereg sha256> python3 s03_month_end.py run

`run` refuses BEFORE loading any data unless the preregistration hash
matches PREREG_SHA and AREE_S03_APPROVED equals it.
"""

from __future__ import annotations

import hashlib
import itertools
import json
import math
import os
import sys
from datetime import date
from pathlib import Path

import aree_data
import lse
import s02_core as c2
import s02_month_end as m2
import s03_core as c3
import s03_provenance as p3

EV = Path(__file__).resolve().parents[5] / "docs" / "evidence" / "aree"
PREREG = EV / "14-s03-preregistration.md"
PREREG_SHA = "95484c136cd3b97cba361fb49b27d8057799d128ddbeb238ff62c474aeec6a9e"
HAC_LAG = 3
ALPHA = 0.05
PRIMARY, SECONDARY = "ES.F", "NQ.F"
EPISODES = m2.EPISODES
# Round-trip cost scenarios, bp of price. MEASURED close-window spreads (P904
# closespread) plus an ASSUMED futures commission; FTMO .cash spread ASSUMED.
COSTS_BP = {
    "ES.F": {"measured_spread": 0.409, "with_commission": 0.409 + 0.45},
    "NQ.F": {"measured_spread": 0.266, "with_commission": 0.266 + 0.45},
    "FTMO_US500_cash_assumed": 1.0,
}


def approved() -> str:
    if not PREREG.exists():
        sys.exit(f"no preregistration at {PREREG}")
    sha = hashlib.sha256(PREREG.read_bytes()).hexdigest()
    if sha != PREREG_SHA:
        sys.exit(f"preregistration changed: {sha} != {PREREG_SHA}")
    if os.environ.get("AREE_S03_APPROVED") != sha:
        sys.exit("not approved: set AREE_S03_APPROVED to the preregistration sha256")
    return sha


def load() -> (
    tuple[list[date], list[c3.Day], dict[str, list[float]], dict[str, dict[str, dict]]]
):
    cal, tr = m2.load()  # NYSE calendar 2008-2022; SPY/TLT/QQQ/GLD total-return indices
    days = c3.calendar_days(cal)
    intr: dict[str, dict[str, dict]] = {}
    for s in (PRIMARY, SECONDARY):
        intr[s] = p3.bars(
            aree_data.fetch(s, "1m", range(2016, 2023), family_floor=2016)
        )
    for s in ("SPY", "QQQ"):
        intr[s] = p3.bars(
            [r for y in range(2008, 2023) for r in lse.load(s, range(y, y + 1))]
        )
    return cal, days, tr, intr


def audit(
    cal: list[date], days: list[c3.Day], tr: dict[str, list[float]]
) -> dict[str, object]:
    bad = n = 0
    for d in days:
        x = c3.signal(tr["SPY"], tr["TLT"], d)
        if x is None:
            continue
        n += 1
        pe = tr["SPY"][: d.i] + [1e9] * (len(tr["SPY"]) - d.i)
        pb = tr["TLT"][: d.i] + [1e9] * (len(tr["TLT"]) - d.i)
        if c3.signal(pe, pb, d) != x:
            bad += 1
    return {
        "days_checked": n,
        "violations": bad,
        "month_end_days": sum(d.is_month_end for d in days),
        "control_days": sum(d.is_control for d in days),
        "signal_latest_input": "close of d-1 (16:00 ET); entry 15:00 ET on d",
    }


def slope(rows: list[tuple[c3.Day, float, float]]) -> dict[str, float]:
    x = [r[1] for r in rows]
    y = [r[2] for r in rows]
    r = c2.ols_hac([[1.0, v] for v in x], y, HAC_LAG)
    return {
        "beta": r["beta"][1],
        "se": r["se"][1],
        "t": r["t"][1],
        "rho": c2.corr(x, y),
        "n": len(x),
    }


def diff_test(
    me: list[tuple[c3.Day, float, float]], ctrl: list[tuple[c3.Day, float, float]]
) -> dict[str, float]:
    """beta(month-end) - beta(control). Influence functions summed by month;
    Newey-West over months on the difference."""
    b1, p1 = c2.slope_influence([r[1] for r in me], [r[2] for r in me])
    b0, p0 = c2.slope_influence([r[1] for r in ctrl], [r[2] for r in ctrl])
    a1 = c3.by_month((r[0], p) for r, p in zip(me, p1, strict=True))
    a0 = c3.by_month((r[0], p) for r, p in zip(ctrl, p0, strict=True))
    months = sorted(set(a1) | set(a0))
    dpsi = [a1.get(m, 0.0) - a0.get(m, 0.0) for m in months]
    se = math.sqrt(c2.nw_var(dpsi, HAC_LAG))
    se0 = math.sqrt(c2.nw_var([a0.get(m, 0.0) for m in months], HAC_LAG))
    return {
        "beta_month_end": b1,
        "beta_control": b0,
        "diff": b1 - b0,
        "se": se,
        "t": (b1 - b0) / se,
        "control_t": b0 / se0,
        "n_month_end": len(me),
        "n_control": len(ctrl),
    }


def analyse(
    cal: list[date],
    days: list[c3.Day],
    tr: dict[str, list[float]],
    intr: dict[str, dict[str, dict]],
    inst: str,
    years: range | None = None,
) -> dict[str, object]:
    sel = [d for d in days if years is None or int(d.month[:4]) in years]
    me = c3.series(sel, tr["SPY"], tr["TLT"], intr[inst], cal)
    ctrl = c3.series(sel, tr["SPY"], tr["TLT"], intr[inst], cal, select="control")
    a1 = slope(me)
    b1 = diff_test(me, ctrl)
    p = {"A1": m2.one_sided_p(a1["t"]), "B1": m2.one_sided_p(b1["t"])}
    lo = min(p.values())
    holm = {
        k: (min(1.0, 2 * v) if v == lo else max(min(1.0, 2 * lo), v))
        for k, v in p.items()
    }
    res: dict[str, object] = {
        "instrument": inst,
        "A1": {**a1, "p_one": p["A1"], "p_holm": holm["A1"]},
        "B1": {**b1, "p_one": p["B1"], "p_holm": holm["B1"]},
    }
    # falsifier statistics
    xs = {r[0].month: r[1] for r in me}
    ys = {r[0].month: r[2] for r in me}
    months = sorted(xs)
    pairs = [
        (xs[a], ys[b]) for a, b in itertools.pairwise(months) if a in xs and b in ys
    ]
    lag_t = c2.ols_hac([[1.0, a] for a, _ in pairs], [b for _, b in pairs], HAC_LAG)[
        "t"
    ][1]
    ex = slope([r for r in me if r[0].month not in EPISODES])
    variants: dict[str, dict[str, float]] = {}
    for w in ("v_1530_1559", "v_1400_1559"):
        variants[w] = slope(
            c3.series(sel, tr["SPY"], tr["TLT"], intr[inst], cal, window=w)
        )
    prev = [d for d in sel if d.pos == d.n_month - 1]
    rows_prev = []
    for d in prev:
        x = c3.signal(tr["SPY"], tr["TLT"], d)
        y = c3.window_return(intr[inst].get(cal[d.i].isoformat(), {}), 330, 389)
        if x is not None and y is not None:
            rows_prev.append((d, x, y))
    variants["v_day_E_minus_1"] = slope(rows_prev)
    other = SECONDARY if inst == PRIMARY else PRIMARY if inst == SECONDARY else "QQQ"
    if other in intr:
        variants[f"v_{other}"] = slope(
            c3.series(sel, tr["SPY"], tr["TLT"], intr[other], cal)
        )
    rows_sd = []
    for d, x, y in me:
        b = intr[inst].get(cal[d.i].isoformat(), {})
        if 0 in b and 329 in b:
            rows_sd.append((d, x + math.log(b[329][3] / b[0][0]), y))
    variants["v_signal_plus_sameday_to_1459"] = slope(rows_sd)
    variants["v_signal_trailing21"] = slope(
        [
            (
                d,
                m2.C.trailing_signal(
                    c2.View(tr["SPY"], d.i - 1),
                    c2.View(tr["TLT"], d.i - 1),
                    c2.Event(d.month, d.e_prev, d.i, d.i, d.quarter_end),
                ),
                y,
            )
            for d, _, y in me
            if d.i - 23 >= 0
        ]
    )
    if len(variants) != 6:
        raise RuntimeError(
            f"expected the 6 preregistered variants, got {sorted(variants)}"
        )
    n_neg = sum(v["beta"] < 0 for v in variants.values())
    pos = [r for r in me if r[1] > 0]
    neg = [r for r in me if r[1] <= 0]
    xq = sorted(r[1] for r in me)
    lo_c, hi_c = xq[int(len(xq) * 0.2)], xq[int(len(xq) * 0.8)]
    ext = [r for r in me if r[1] < lo_c or r[1] >= hi_c]
    t_ext = c2.ols_hac(
        [[1.0, 1.0 if r[1] >= hi_c else 0.0] for r in ext], [r[2] for r in ext], HAC_LAG
    )
    q = c2.ols_hac(
        [[1.0, float(r[0].quarter_end), r[1], r[1] * r[0].quarter_end] for r in me],
        [r[2] for r in me],
        HAC_LAG,
    )
    stats_in = {
        "lag_t": lag_t,
        "placebo_t": b1["control_t"],
        "beta_excl": ex["beta"],
        "variants_negative": float(n_neg),
        "t_pos_side": slope(pos)["t"] if len(pos) > 5 else 0.0,
        "t_neg_side": slope(neg)["t"] if len(neg) > 5 else 0.0,
        "extreme_contrast_t": t_ext["t"][1],
        "equity_leg_t": 0.0,
        "bond_leg_t": 0.0,  # F6 not applicable: single-index outcome
        "gamma_t": q["t"][3],
    }
    res["falsifiers"] = {
        "verdicts_fired": c2.falsifier_verdicts(stats_in),
        "statistics": stats_in,
        "not_applicable": ["F6_leg_contrary (single-index outcome)"],
        "detail": {
            "episodes_excluded": ex,
            "variants": variants,
            "quarter_end_gamma": q["beta"][3],
        },
    }
    # Claim C, descriptive: sign trade -sign(x), entry 15:00, exit 15:59 close
    g = [(-1.0 if x > 0 else 1.0) * y * 1e4 for _, x, y in me]
    costs = COSTS_BP.get(inst, {"assumed": 1.0})
    m = sum(g) / len(g) if g else float("nan")
    res["C_economics"] = {
        "gross_bp_mean": m,
        "n": len(g),
        "events_per_year": len(g) / max(1, len({r[0].month[:4] for r in me})),
        "worst_bp": min(g) if g else None,
        "net_bp": {
            k: {f"x{f}": m - f * v for f in (1, 2, 5)}
            for k, v in (costs.items() if isinstance(costs, dict) else [])
        },
        "ftmo_assumed_1bp": m - COSTS_BP["FTMO_US500_cash_assumed"],
    }
    return res


def status(r: dict[str, object]) -> dict[str, str]:
    a1, b1 = r["A1"], r["B1"]
    fired = [k for k, v in r["falsifiers"]["verdicts_fired"].items() if v]  # type: ignore[index]
    claim_a = "SUPPORTED (EXPLORATORY)" if a1["p_holm"] < ALPHA else "NOT SUPPORTED"  # type: ignore[index]
    if claim_a.startswith("NOT"):
        claim_b = "NOT EVALUATED (A not supported)"
    elif fired:
        claim_b = "INCONSISTENT WITH REBALANCING: " + ", ".join(fired)
    elif b1["p_holm"] < ALPHA:  # type: ignore[index]
        claim_b = "CONSISTENT WITH MONTH-END REBALANCING PRESSURE (EXPLORATORY)"
    else:
        claim_b = "UNRESOLVED (month-end not separated from control days)"
    return {
        "claim_A": claim_a,
        "claim_B": claim_b,
        "claim_C": "DESCRIPTIVE ONLY: no deployability claim",
        "overall": "EXPLORATORY: every 2008-2022 US-index window was SEEN (exposure ledger X06, X07)",
    }


def main() -> None:
    cmd = sys.argv[1:2]
    if cmd not in (["audit"], ["run"]):
        sys.exit(__doc__)
    sha = approved() if cmd == ["run"] else None
    if cmd == ["audit"]:
        cal, tr = m2.load()
        a = audit(cal, c3.calendar_days(cal), tr)
        (EV / "s03_causality_audit.json").write_text(json.dumps(a, indent=1))
        print(json.dumps(a, indent=1))
        return
    cal, days, tr, intr = load()
    a = audit(cal, days, tr)
    if a["violations"]:
        sys.exit(f"INVALID IMPLEMENTATION: {a}")
    res: dict[str, object] = {"causality_audit": a, "prereg_sha256": sha}
    res["primary_ES"] = analyse(cal, days, tr, intr, PRIMARY)
    res["primary_ES"]["status"] = status(res["primary_ES"])  # type: ignore[index]
    res["secondary_NQ"] = analyse(cal, days, tr, intr, SECONDARY)
    res["supporting_SPY_2008_2022"] = analyse(cal, days, tr, intr, "SPY")
    res["supporting_SPY_2008_2015"] = analyse(
        cal, days, tr, intr, "SPY", range(2008, 2016)
    )
    (EV / "s03_results.json").write_text(json.dumps(res, indent=1, default=str))
    print(json.dumps(res["primary_ES"]["status"], indent=1))  # type: ignore[index]


if __name__ == "__main__":
    main()

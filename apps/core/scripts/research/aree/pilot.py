"""AREE pilot S01: conditional research on EDGE OPEN_DRIFT (discovery only).

    python3 pilot.py run      # build ledger, leakage gate, explore -> check

Frozen by docs/evidence/aree/04-pilot-s01-preregistration.md, whose sha256
is pinned below; `run` refuses if that file has changed. Reads only
2008-01-01 .. 2022-12-31 (lse.guard refuses everything else).
"""

from __future__ import annotations

import csv
import gzip
import hashlib
import json
import sys
from collections import defaultdict
from pathlib import Path

import core
import lse
import stats

ROOT = Path(__file__).resolve().parents[5]
EV = ROOT / "docs" / "evidence" / "aree"
PREREG = EV / "04-pilot-s01-preregistration.md"
PREREG_SHA = "1b3032f17c2757a4dc962d4c232e5c5d853c1064f86803e214409068e08677cf"
SYMBOLS = ("SPY", "QQQ")
EXPLORE = range(2008, 2017)
CHECK = range(2017, 2023)
ALPHA = 0.05
MIN_TRADES_PER_YEAR = 40
TERCILE = (
    "sig_strength",
    "or_width",
    "vol_ratio",
    "gap_abs",
    "vol_expansion",
    "vol_level_pct",
    "prev_range",
)


def part(day: str) -> str:
    y = int(day[:4])
    return "explore" if y in EXPLORE else "check" if y in CHECK else "OUT"


def build() -> tuple[list[dict[str, object]], dict[str, object]]:
    rows: list[dict[str, object]] = []
    audit: dict[str, object] = {}
    for sym in SYMBOLS:
        ss, a = core.sessions(sym, lse.load(sym, range(EXPLORE.start, CHECK.stop)))
        audit[sym] = a
        for s in ss:
            t = core.open_drift(s)
            if t is None:
                continue
            row: dict[str, object] = {
                "sym": sym,
                "date": s.day,
                "part": part(s.day),
                "dir": t.direction,
                "stop_bp": t.stop_dist / s.o[core.ENTRY_BAR] * 1e4,
            }
            row.update(core.features(s, t))
            for name, (rt, sl) in core.COSTS.items():
                res = core.resolve(s, t, rt, sl)
                row[f"r_{name}"] = res["r"]
                if name == "base":
                    row["exit"], row["bars"] = res["reason"], res["bars"]
            rows.append(row)
    dirs: dict[str, dict[str, int]] = defaultdict(dict)
    for r in rows:
        dirs[str(r["date"])][str(r["sym"])] = int(r["dir"])  # type: ignore[call-overload]
    for r in rows:
        dd = dirs[str(r["date"])]
        r["xinst_agree"] = int(len(set(dd.values())) == 1) if len(dd) == 2 else None
    return rows, audit


def cells(
    explore_rows: list[dict[str, object]]
) -> tuple[dict[str, object], dict[str, list[float]]]:
    cuts: dict[str, list[float]] = {}
    for f in TERCILE:
        xs = sorted(float(r[f]) for r in explore_rows if r[f] is not None)  # type: ignore[arg-type]
        cuts[f] = [xs[len(xs) // 3], xs[2 * len(xs) // 3]]
    c: dict[str, object] = {}
    for k, nm in enumerate(("mon", "tue", "wed", "thu", "fri")):
        c[f"dow={nm}"] = ("dow", lambda x, k=k: x == k)
    c["tom=1"] = ("tom", lambda x: x == 1)
    c["opex=1"] = ("opex", lambda x: x == 1)
    c["consistency=5"] = ("consistency", lambda x: x == 5)
    c["consistency<=3"] = ("consistency", lambda x: x <= 3)
    for f in TERCILE:
        lo, hi = cuts[f]
        c[f"{f}=low"] = (f, lambda x, lo=lo: x < lo)
        c[f"{f}=high"] = (f, lambda x, hi=hi: x >= hi)
    for g in (-1, 0, 1):
        c[f"gap_aligned={g}"] = ("gap_aligned", lambda x, g=g: x == g)
    c["trend_aligned=1"] = ("trend_aligned", lambda x: x == 1)
    c["prev_ret_aligned=1"] = ("prev_ret_aligned", lambda x: x == 1)
    c["loc_vs_prior=+1"] = ("loc_vs_prior", lambda x: x == 1)
    c["loc_vs_prior=-1"] = ("loc_vs_prior", lambda x: x == -1)
    c["xinst_agree=1"] = ("xinst_agree", lambda x: x == 1)
    return c, cuts


def summary(rows: list[dict[str, object]], key: str = "r_base") -> dict[str, object]:
    rs = [float(r[key]) for r in rows]  # type: ignore[arg-type]
    ds = [str(r["date"]) for r in rows]
    years = len({d[:4] for d in ds}) or 1
    out = dict(stats.clustered(rs, ds))
    out.update(
        {
            "total_R": sum(rs),
            "trades_per_year": len(rs) / years,
            "max_dd_R": stats.max_drawdown(rs, ds),
            "ci95_block": stats.block_bootstrap(rs, ds),
        }
    )
    return out


def evaluate(rows: list[dict[str, object]]) -> dict[str, object]:
    ex = [r for r in rows if r["part"] == "explore"]
    ck = [r for r in rows if r["part"] == "check"]
    cdef, cuts = cells(ex)
    res: dict[str, object] = {"tercile_cuts_from_explore": cuts, "unconditional": {}}
    for nm, sub in (("explore", ex), ("check", ck)):
        res["unconditional"][nm] = {  # type: ignore[index]
            c: summary(sub, f"r_{c}") for c in core.COSTS
        }
    # ---- stage 1: explore, every cell, Holm across the family
    st1: dict[str, dict[str, object]] = {}
    for name, (feat, pred) in cdef.items():  # type: ignore[misc]
        sub = [r for r in ex if r[feat] is not None]
        inc = [bool(pred(r[feat])) for r in sub]
        d = stats.cell_diff(
            [float(r["r_base"]) for r in sub], [str(r["date"]) for r in sub], inc
        )
        st1[name] = {"feature": feat, **d, "n_eligible": len(sub)}
    holm = stats.holm(
        {k: float(v["p_two"]) for k, v in st1.items() if v["p_two"] is not None}
    )
    for k, v in st1.items():
        v["p_holm"] = holm.get(k)
    res["explore_cells"] = st1
    # ---- candidates: Holm < alpha, then policy + matched random abstention
    cands: dict[str, dict[str, object]] = {}
    for k, v in st1.items():
        if v["p_holm"] is None or float(v["p_holm"]) >= ALPHA:  # type: ignore[arg-type]
            continue
        mode = "participate" if float(v["diff"]) > 0 else "exclude"  # type: ignore[arg-type]
        cands[k] = {
            "mode": mode,
            "explore_diff": v["diff"],
            "explore_p_holm": v["p_holm"],
        }
    res["candidates"] = {}
    gate2: dict[str, float] = {}
    for k, cand in cands.items():
        feat, pred = cdef[k]  # type: ignore[misc]

        def keep(
            r: dict[str, object],
            feat: str = feat,
            pred: object = pred,
            mode: str = str(cand["mode"]),
        ) -> bool:
            if r[feat] is None:
                return mode == "exclude"
            inside = bool(pred(r[feat]))  # type: ignore[operator]
            return inside if mode == "participate" else not inside

        out: dict[str, object] = dict(cand)
        for nm, sub in (("explore", ex), ("check", ck)):
            kept = [r for r in sub if keep(r)]
            out[f"{nm}_policy"] = {
                c: summary(kept, f"r_{c}") for c in ("base", "conservative")
            }
            out[f"{nm}_random_abstention"] = stats.random_abstention(
                [float(r["r_base"]) for r in sub], [keep(r) for r in sub]
            )
            yrs: dict[str, list[float]] = defaultdict(list)
            for r in kept:
                yrs[str(r["date"])[:4]].append(float(r["r_base"]))  # type: ignore[arg-type]
            out[f"{nm}_years_positive"] = sum(
                1 for v in yrs.values() if sum(v) > 0
            ) / max(1, len(yrs))
        sub = [r for r in ck if r[feat] is not None]
        dck = stats.cell_diff(
            [float(r["r_base"]) for r in sub],
            [str(r["date"]) for r in sub],
            [bool(pred(r[feat])) for r in sub],
        )
        out["check_diff"] = dck
        same = dck["diff"] is not None and (float(dck["diff"]) > 0) == (float(cand["explore_diff"]) > 0)  # type: ignore[arg-type]
        gate2[k] = (float(dck["p_two"]) / 2) if same else 1.0  # type: ignore[arg-type]
        res["candidates"][k] = out  # type: ignore[index]
    holm2 = stats.holm(gate2) if gate2 else {}
    base_ck_cons_total = res["unconditional"]["check"]["conservative"]["total_R"]  # type: ignore[index]
    for k, out in res["candidates"].items():  # type: ignore[union-attr]
        fails = []
        if float(out["explore_random_abstention"]["p"]) >= ALPHA:
            fails.append("explore: does not beat matched random abstention")
        if holm2[k] >= ALPHA:
            fails.append("check: same-sign one-sided Holm p >= 0.05")
        if float(out["check_random_abstention"]["p"]) >= ALPHA:
            fails.append("check: does not beat matched random abstention")
        pc = out["check_policy"]["conservative"]
        if pc["mean"] is None or float(pc["mean"]) <= 0:
            fails.append("check: conservative-cost policy mean <= 0")
        if float(pc["total_R"]) <= float(base_ck_cons_total):
            fails.append("check: conservative total R not above unfiltered")
        if float(out["check_policy"]["base"]["trades_per_year"]) < MIN_TRADES_PER_YEAR:
            fails.append("check: fewer than 40 trades a year")
        if (
            min(
                float(out["explore_years_positive"]), float(out["check_years_positive"])
            )
            < 0.6
        ):
            fails.append("policy positive in < 60% of years")
        out["check_p_holm"] = holm2[k]
        out["status"] = "DISCOVERY CANDIDATE" if not fails else "NOT SUPPORTED"
        out["failed_gates"] = fails
        se = out["check_policy"]["base"]["se"]
        n = out["check_policy"]["base"]["n"]
        eff = out["check_policy"]["base"]["mean"]
        if se and eff and float(eff) > 0:
            sd_trade = float(se) * float(n) ** 0.5
            need = (stats.mde(1.0) / float(eff)) ** 2 * sd_trade**2
            out["forward_trades_needed_80pct"] = need
            out["forward_years_needed"] = need / float(
                out["check_policy"]["base"]["trades_per_year"]
            )
    return res


def leakage_gate(n: int = 60) -> list[str]:
    """Poison every bar >= 5 of real sessions; trade and features must not move."""
    errs: list[str] = []
    for sym in SYMBOLS:
        ss, _ = core.sessions(sym, lse.load(sym, range(2010, 2011)))
        for s in ss[150 : 150 + n]:
            t = core.open_drift(s)
            if t is None:
                continue
            f = core.features(s, t)
            import copy

            z = copy.copy(s)
            for arr in ("o", "h", "l", "c", "v"):
                a = list(getattr(s, arr))
                a[core.ENTRY_BAR :] = [1e9] * (len(a) - core.ENTRY_BAR)
                setattr(z, arr, a)
            t2 = core.open_drift(z)
            if t2 != t or core.features(z, t2) != f:  # type: ignore[arg-type]
                errs.append(f"{sym} {s.day}")
    return errs


def run() -> None:
    sha = hashlib.sha256(PREREG.read_bytes()).hexdigest()
    if sha != PREREG_SHA:
        sys.exit(f"preregistration changed: {sha} != pinned {PREREG_SHA}")
    errs = leakage_gate()
    if errs:
        sys.exit(f"INVALID IMPLEMENTATION: leakage on {errs[:5]}")
    rows, audit = build()
    res = evaluate(rows)
    res["leakage_gate"] = "pass (real sessions, bars >= 5 poisoned)"
    res["session_audit"] = audit
    res["prereg_sha256"] = sha
    res["data_manifest"] = lse.manifest()
    res["ledger_rows"] = len(rows)
    (EV / "pilot_s01_results.json").write_text(json.dumps(res, indent=1, default=str))
    keys = list(rows[0])
    with gzip.open(EV / "pilot_s01_opportunity_ledger.csv.gz", "wt", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=keys)
        w.writeheader()
        w.writerows(rows)
    print(
        json.dumps(
            {k: (v["status"], v["failed_gates"]) for k, v in res["candidates"].items()},
            indent=1,
        )
    )  # type: ignore[union-attr]


if __name__ == "__main__":
    if sys.argv[1:] == ["run"]:
        run()
    else:
        sys.exit(__doc__)

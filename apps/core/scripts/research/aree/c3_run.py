"""AREE C3: gold failed breakout (DOC-24 canonical), frozen analysis.

    AREE_C3_APPROVED=<prereg sha256> python3 c3_run.py run

`run` refuses BEFORE loading any data unless the preregistration hash
matches PREREG_SHA and AREE_C3_APPROVED equals it. It also refuses if the
candidates it regenerates differ from the signals-only audit
(`c3_signals.json` candidate_list_sha256), so nothing about the signal can
change between the audit and the run.

Order: DISCOVERY (2016-2019) is estimated and reported, never gated. Then
VALIDATION (2020-2022) is read once. Primary test: one-sided, mean net R
at base cost, date-clustered SE, Holm over H-C3-1 (CANONICAL) and H-C3-2
(INTRADAY_1655). Evidence ceiling EXPLORATORY (guard2: every gold
2016-2022 cell is SEEN).
"""

from __future__ import annotations

import dataclasses
import hashlib
import json
import math
import os
import random
import statistics as st
import sys
from collections import Counter, defaultdict
from collections.abc import Callable, Sequence
from datetime import datetime, time, timedelta
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

import c3_adapter as ad
import c3_exec as ex
import c3_signals as sg

from aurum_core.intelligence.sessions import classify_session

EV = Path(__file__).resolve().parents[5] / "docs" / "evidence" / "aree"
PREREG = EV / "15-c3-preregistration.md"
PREREG_SHA = "d5dda22885bcaca4ad227c8766b23c0126e4ed50ffe63824d7a7bd8975d7a470"
ET = ZoneInfo("America/New_York")
ALPHA = 0.05
HYPOTHESES = {"H-C3-1": "CANONICAL", "H-C3-2": "INTRADAY_1655"}
PRIMARY_COST = "base"
SWAP_PER_YEAR = {1: -0.0549, -1: -0.0037}  # FTMO XAUUSD, PUBLISHED (P910); per night
N_RANDOM_DIRECTION = 1000
N_RANDOM_TIME = 200
N_BOOT = 2000
SEED = 20261023
EFFECT_TARGET_R = 0.10  # MP-6, gross, cost-independent
ROBUSTNESS = {  # DOC-24 section 11 endpoints, one at a time; reported, never selected
    "FP-1203": ("0.05", "0.40"),
    "FP-1204": ("0.8", "3.0"),
    "FP-1205": ("3", "12"),
    "FP-1206": ("6", "24"),
}


def approved() -> str:
    if not PREREG.exists():
        sys.exit(f"no preregistration at {PREREG}")
    sha = hashlib.sha256(PREREG.read_bytes()).hexdigest()
    if sha != PREREG_SHA:
        sys.exit(f"preregistration changed: {sha} != {PREREG_SHA}")
    if os.environ.get("AREE_C3_APPROVED") != sha:
        sys.exit("not approved: set AREE_C3_APPROVED to the preregistration sha256")
    return sha


# ------------------------------------------------------------------ statistics
def london_date(t: datetime) -> str:
    return t.astimezone(ZoneInfo("Europe/London")).date().isoformat()


def clustered(rs: Sequence[float], clusters: Sequence[str]) -> dict[str, float]:
    """Mean, date-clustered SE, t, one-sided p (H1: mean > 0)."""
    n = len(rs)
    if n < 2:
        return {
            "n": n,
            "mean": float("nan"),
            "se": float("nan"),
            "t": float("nan"),
            "p_one": 1.0,
        }
    m = sum(rs) / n
    acc: dict[str, float] = defaultdict(float)
    for r, c in zip(rs, clusters, strict=True):
        acc[c] += r - m
    g = len(acc)
    var = sum(v * v for v in acc.values()) / (n * n) * (g / max(1, g - 1))
    se = math.sqrt(var) if var > 0 else float("nan")
    t = m / se if se and se == se else float("nan")
    p = 0.5 * math.erfc(t / math.sqrt(2)) if t == t else 1.0
    return {"n": n, "clusters": g, "mean": m, "se": se, "t": t, "p_one": p}


def holm(ps: dict[str, float]) -> dict[str, float]:
    order = sorted(ps, key=lambda k: ps[k])
    out, run = {}, 0.0
    for i, k in enumerate(order):
        run = max(run, min(1.0, (len(order) - i) * ps[k]))
        out[k] = run
    return out


def month_block_ci(
    rs: Sequence[float], months: Sequence[str], rng: random.Random
) -> list[float]:
    by: dict[str, list[float]] = defaultdict(list)
    for r, mth in zip(rs, months, strict=True):
        by[mth].append(r)
    keys = sorted(by)
    if not keys:
        return [float("nan"), float("nan")]
    means = []
    for _ in range(N_BOOT):
        pick = [x for _ in keys for x in by[keys[rng.randrange(len(keys))]]]
        means.append(sum(pick) / len(pick))
    means.sort()
    return [means[int(0.025 * N_BOOT)], means[int(0.975 * N_BOOT) - 1]]


# ------------------------------------------------------------------ execution
def exec_bars(series: dict[str, ad.Series]) -> tuple[list[ex.Bar], dict[datetime, int]]:
    def f(p: Any) -> float:
        return float(p.as_decimal_string())

    bars = [
        ex.Bar(c.open_time, f(c.open), f(c.high), f(c.low), f(c.close))
        for c in series["5m"].candles
    ]
    return bars, {b.open_time: i for i, b in enumerate(bars)}


def nights(entry: datetime, exit_: datetime) -> int:
    n, d = 0, entry.astimezone(ET).date()
    while True:
        x = datetime.combine(d, time(17, 0), tzinfo=ET)
        if x >= exit_:
            return n
        if x > entry:
            n += 1
        d += timedelta(days=1)


def trade(
    c: dict[str, Any],
    bars: list[ex.Bar],
    idx: dict[datetime, int],
    variant: str,
    cost: str,
    flip: bool = False,
) -> ex.Fill:
    t = datetime.fromisoformat(c["t"])
    d = int(c["direction"])
    entry, stop, target = float(c["entry"]), float(c["stop"]), float(c["target"])
    if flip:  # mirror about the entry: same risk and 1.5R geometry, other side
        stop, target, d = 2 * entry - stop, 2 * entry - target, -d
    f = ex.simulate(
        direction=d,
        entry=entry,
        stop=stop,
        target=target,
        t=t,
        bars=bars,
        start_idx=idx.get(t, len(bars)),
        variant=variant,
        cost=ex.COSTS[cost],
        trace_open_times=[sg.open_time_of(x) for x in c["trace"]],
    )
    if f.status == "TRADED" and f.exit_time is not None and cost != "gross":
        k = nights(t, f.exit_time)
        if k:  # published swap, per night held past 17:00 ET (canonical only)
            swap_px = SWAP_PER_YEAR[f.direction] / 360 * f.entry * k
            f = dataclasses.replace(f, r=f.r + swap_px / f.risk)
    return f


def evaluate(
    cands: list[dict[str, Any]],
    bars: list[ex.Bar],
    idx: dict[datetime, int],
    rng: random.Random,
) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for h, v in HYPOTHESES.items():
        fills = {c: [trade(x, bars, idx, v, c) for x in cands] for c in ex.COSTS}
        traded = [i for i, f in enumerate(fills["gross"]) if f.status == "TRADED"]
        times = [datetime.fromisoformat(cands[i]["t"]) for i in traded]
        cl = [london_date(t) for t in times]
        months = [london_date(t)[:7] for t in times]
        res: dict[str, Any] = {
            "variant": v,
            "status_counts": dict(Counter(f.status for f in fills["gross"])),
            "exit_reasons": dict(Counter(fills["gross"][i].reason for i in traded)),
        }
        for c in ex.COSTS:
            rs = [fills[c][i].r for i in traded]
            res[c] = {
                **clustered(rs, cl),
                "ci95_month_block": month_block_ci(rs, months, rng),
            }
        g = [fills["gross"][i] for i in traded]
        bp_per_r = [f.entry * 1e-4 / f.risk for f in g]
        res["break_even_round_trip_bp"] = (
            res["gross"]["mean"] / st.fmean(bp_per_r) if g else float("nan")
        )
        res["share_held_across_1700_et"] = (
            sum(f.crossed_1700_et for f in g) / len(g) if g else float("nan")
        )
        res["holding_minutes_median"] = (
            st.median(
                [
                    (f.exit_time - f.entry_time).total_seconds() / 60
                    for f in g
                    if f.exit_time and f.entry_time
                ]
            )
            if g
            else float("nan")
        )
        # control (a): random direction, mirrored geometry, base cost
        real = res[PRIMARY_COST]["mean"]
        base = [fills[PRIMARY_COST][i].r for i in traded]
        mirror = [
            trade(cands[i], bars, idx, v, PRIMARY_COST, flip=True).r for i in traded
        ]
        draws = []
        for _ in range(N_RANDOM_DIRECTION):
            draws.append(
                st.fmean(
                    [
                        m if rng.random() < 0.5 else b
                        for b, m in zip(base, mirror, strict=True)
                    ]
                )
                if base
                else float("nan")
            )
        res["control_random_direction"] = {
            "mean_of_draws": st.fmean(draws) if base else float("nan"),
            "p_real_not_above": (
                sum(d >= real for d in draws) / N_RANDOM_DIRECTION if base else 1.0
            ),
        }
        # control (b): random time, same ET hour, same direction and geometry in bp
        res["control_random_time"] = random_time_control(
            cands, traded, bars, v, real, rng
        )
        res["breakdowns"] = breakdowns([cands[i] for i in traded], g)
        out[h] = res
    return out


def random_time_control(
    cands: list[dict[str, Any]],
    traded: list[int],
    bars: list[ex.Bar],
    variant: str,
    real: float,
    rng: random.Random,
) -> dict[str, Any]:
    by_hour: dict[int, list[int]] = defaultdict(list)
    for j, b in enumerate(bars[:-1]):
        if (
            ex.entry_status(t=b.open_time, trace_open_times=[], variant=variant)
            == "ELIGIBLE"
        ):
            by_hour[b.open_time.astimezone(ET).hour].append(j)
    means = []
    for _ in range(N_RANDOM_TIME):
        rs = []
        for i in traded:
            c = cands[i]
            t = datetime.fromisoformat(c["t"])
            pool = by_hour.get(t.astimezone(ET).hour)
            if not pool:
                continue
            j = pool[rng.randrange(len(pool))]
            e, d = float(c["entry"]), int(c["direction"])
            s_bp, g_bp = abs(float(c["stop"]) - e) / e, abs(float(c["target"]) - e) / e
            e2 = bars[j].o
            f = ex.simulate(
                direction=d,
                entry=e2,
                stop=e2 * (1 - d * s_bp),
                target=e2 * (1 + d * g_bp),
                t=bars[j].open_time,
                bars=bars,
                start_idx=j,
                trace_open_times=[],
                variant=variant,
                cost=ex.COSTS[PRIMARY_COST],
            )
            if f.status == "TRADED":
                rs.append(f.r)
        if rs:
            means.append(st.fmean(rs))
    return {
        "draws": len(means),
        "mean_of_draws": st.fmean(means) if means else float("nan"),
        "p_real_not_above": (
            sum(m >= real for m in means) / len(means) if means else 1.0
        ),
    }


def breakdowns(cands: list[dict[str, Any]], fills: list[ex.Fill]) -> dict[str, Any]:
    """Pre-specified descriptive splits (prereg section 2). Not filters."""

    def split(
        key: Callable[[dict[str, Any], ex.Fill], str]
    ) -> dict[str, dict[str, float]]:
        acc: dict[str, list[float]] = defaultdict(list)
        for c, f in zip(cands, fills, strict=True):
            acc[key(c, f)].append(f.r)
        return {
            k: {"n": len(v), "mean_gross_r": st.fmean(v)}
            for k, v in sorted(acc.items())
        }

    def bars_between(c: dict[str, Any], a: int, b: int) -> str:
        x, y = sg.open_time_of(c["trace"][a]), sg.open_time_of(c["trace"][b])
        return str(min(12, int((y - x).total_seconds() // 300)))

    atrs = sorted(float(c["atr"]) / float(c["entry"]) for c in cands if c.get("atr"))
    q = (
        [atrs[len(atrs) // 3], atrs[2 * len(atrs) // 3]]
        if len(atrs) >= 3
        else [0.0, 0.0]
    )

    def atr_t(c: dict[str, Any], _: ex.Fill) -> str:
        if not c.get("atr"):
            return "unavailable"
        v = float(c["atr"]) / float(c["entry"])
        return "low" if v < q[0] else "mid" if v < q[1] else "high"

    return {
        "direction": split(lambda c, _: "long" if c["direction"] == 1 else "short"),
        "regime": split(lambda c, _: str(c["regime"])),
        "trigger_session": split(
            lambda c, _: str(classify_session(datetime.fromisoformat(c["t"])))
        ),
        "trigger_hour_et": split(
            lambda c, _: f"{datetime.fromisoformat(c['t']).astimezone(ET).hour:02d}"
        ),
        "bars_sweep_to_rejection": split(lambda c, _: bars_between(c, 1, 2)),
        "bars_rejection_to_retest": split(lambda c, _: bars_between(c, 2, 3)),
        "atr_over_price_tercile": split(atr_t),
        "exit_reason": split(lambda _, f: f.reason),
        "stop_gap_through": split(
            lambda c, f: (
                "gap"
                if f.reason == "STOP"
                and (f.exit - float(c["stop"])) * f.direction < -1e-9
                else "no"
            )
        ),
        "omitted": [
            "level kind and sweep magnitude: the canonical SetupCandidate does not expose "
            "them; deriving them would re-implement DOC-24 outside the canonical code"
        ],
    }


# ------------------------------------------------------------------ run
def partition(
    part: str, params: dict[str, Any] | None = None, check_sha: str | None = None
) -> tuple[list[dict[str, Any]], list[ex.Bar], dict[datetime, int]]:
    series, steps = sg.load(part)
    cands, _ = sg.candidates(series, steps, params)
    if (
        check_sha is not None
        and sg.summarise(cands)["candidate_list_sha256"] != check_sha
    ):
        sys.exit(f"INVALID: {part} candidates differ from the signals-only audit")
    bars, idx = exec_bars(series)
    return cands, bars, idx


def main() -> None:
    if sys.argv[1:2] != ["run"]:
        sys.exit(__doc__)
    sha = approved()
    audit = json.loads((EV / "c3_signals.json").read_text())
    rng = random.Random(SEED)
    res: dict[str, Any] = {
        "prereg_sha256": sha,
        "adapter": ad.ADAPTER_VERSION,
        "evidence_ceiling": "EXPLORATORY (guard2: gold 2016-2022 SEEN)",
    }
    for part in ("discovery", "validation"):
        cands, bars, idx = partition(
            part, check_sha=audit[part]["candidate_list_sha256"]
        )
        res[part] = evaluate(cands, bars, idx, rng)
    ps = {h: res["validation"][h][PRIMARY_COST]["p_one"] for h in HYPOTHESES}
    adj = holm(ps)
    for h in HYPOTHESES:
        v = res["validation"][h]
        v["p_holm"] = adj[h]
        v["verdict"] = verdict(v, adj[h])
    rob: dict[str, Any] = {}
    for pid, ends in ROBUSTNESS.items():
        for val in ends:
            params = ad.default_parameters()
            params[pid] = ad.DecimalValue.from_str(val)
            cands, bars, idx = partition("validation", params)
            cell = evaluate(cands, bars, idx, random.Random(SEED))
            rob[f"{pid}={val}"] = {
                h: {k: cell[h][k]["mean"] for k in ("gross", PRIMARY_COST)}
                | {"n": cell[h][PRIMARY_COST]["n"]}
                for h in HYPOTHESES
            }
    res["robustness_validation"] = rob
    for h in HYPOTHESES:
        sign = math.copysign(1, res["validation"][h][PRIMARY_COST]["mean"])
        same = sum(
            math.copysign(1, c[h][PRIMARY_COST]) == sign
            for c in rob.values()
            if c[h]["n"]
        )
        res["validation"][h]["plateau_share_same_sign"] = same / len(rob)
    (EV / "c3_results.json").write_text(json.dumps(res, indent=1, default=str))
    print(
        json.dumps({h: res["validation"][h]["verdict"] for h in HYPOTHESES}, indent=1)
    )


def verdict(v: dict[str, Any], p_holm: float) -> dict[str, str]:
    """Five levels, kept separate (owner Decision E)."""
    base = v[PRIMARY_COST]
    beats = (
        v["control_random_direction"]["p_real_not_above"] < ALPHA
        and v["control_random_time"]["p_real_not_above"] < ALPHA
    )
    mde = 2.80 * base["se"] if base["se"] == base["se"] else float("inf")
    v["mde_r_at_observed_se"] = mde
    if p_holm < ALPHA and beats:
        pred = "SUPPORTED (EXPLORATORY)"
    elif mde > EFFECT_TARGET_R:
        pred = f"UNDERPOWERED: MDE {mde:.3f} R > target {EFFECT_TARGET_R} R; no claim either way"
    else:
        pred = "NOT SUPPORTED"
    return {
        "1_predictability": pred,
        "2_implementation": "PROVISIONAL: in-memory adapter, not production-equivalent (no replay parity)",
        "3_cost_viability": (
            "NOT ESTABLISHED"
            if not pred.startswith("SUPPORTED")
            else (
                "positive at base and conservative"
                if base["mean"] > 0 and v["conservative"]["mean"] > 0
                else "fails under conservative costs"
            )
        ),
        "4_independent_validation": "NONE: 2016-2022 gold is SEEN; confirmation is forward-only",
        "5_prop_compatibility": "DESCRIPTIVE ONLY: not assessed without a validated edge",
    }


if __name__ == "__main__":
    main()

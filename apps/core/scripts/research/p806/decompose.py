"""P806 — where the ORB's positive expectancy actually comes from.

This explains. It changes no entry, no exit and no parameter, adds no
filter, and runs no tournament.

The spine of the analysis is one exact identity. For each session the
published rule picks a direction from the opening range. Had it picked
the other one, everything else would have been the same rule. So, on the
sessions where both directions are placeable,

    E[signal] = (E[signal] + E[anti])/2  +  (E[signal] - E[anti])/2
              =        geometry          +        direction

The first term is what a trader earns with no directional information at
all, facing exactly the same opening ranges, stops and targets. The
second is everything the entry signal adds. The two add to the whole by
construction, and neither is fitted.
"""

from __future__ import annotations

import math
import random
import sys
from collections import Counter
from dataclasses import dataclass
from operator import mul
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "p804"))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "p805"))

from forced import run_forced, signal_direction
from rules import Trade
from tailstats import benjamini_hochberg, midranks

REPO = Path(__file__).resolve().parents[5]
CACHE = Path(
    "/tmp/claude-0/-home-user-AURUM-THE-ZENNIN-/"
    "d7f259bd-ec65-5fec-8a7d-ef324817a537/scratchpad/p804/cache"
)
OUT = REPO / "docs" / "evidence" / "p806"
SEED = 20260925
BOOTSTRAP = 10000
PERMUTATIONS = 20000
# P804's measured mean round-trip cost on MNQ, in R at the sample's median
# stop. Charged per trade below, scaled by each trade's own stop distance.
MNQ_COST_R_AT_MEDIAN_STOP = 0.0191


def _norm_sf(z: float) -> float:
    return 0.5 * math.erfc(z / math.sqrt(2.0))


def mean(values: list[float]) -> float:
    return sum(values) / len(values) if values else float("nan")


def median(values: list[float]) -> float:
    s = sorted(values)
    n = len(s)
    if n == 0:
        return float("nan")
    return s[n // 2] if n % 2 else (s[n // 2 - 1] + s[n // 2]) / 2.0


def boot_ci(
    values: list[float], *, seed: int = SEED, draws: int = BOOTSTRAP
) -> tuple[float, float]:
    """Percentile bootstrap interval for a mean."""
    n = len(values)
    if n < 2:
        return float("nan"), float("nan")
    rng = random.Random(seed)
    pick = rng.choices
    means = sorted(sum(pick(values, k=n)) / n for _ in range(draws))
    return means[int(0.025 * draws)], means[int(0.975 * draws)]


# --------------------------------------------------------------------------
# A. Where expectancy comes from, by how the trade ended.
# --------------------------------------------------------------------------


def by_exit(trades: list[Trade]) -> dict[str, object]:
    """E[R] = sum over exit types of (share x mean). Exact and additive."""
    n = len(trades)
    total = mean([t.gross_r for t in trades])
    rows: dict[str, object] = {}
    for reason in ("stop", "target", "close"):
        sub = [t.gross_r for t in trades if t.exit_reason == reason]
        if not sub:
            continue
        lo, hi = boot_ci(sub)
        rows[reason] = {
            "trades": len(sub),
            "share": round(len(sub) / n, 5),
            "mean_r": round(mean(sub), 4),
            "mean_r_ci95": [round(lo, 4), round(hi, 4)],
            "total_r": round(sum(sub), 1),
            "contribution_to_expectancy": round(sum(sub) / n, 4),
            "share_of_positive_contribution": None,
        }
    positive = sum(
        float(r["contribution_to_expectancy"])  # type: ignore[arg-type]
        for r in rows.values()  # type: ignore[union-attr]
        if float(r["contribution_to_expectancy"]) > 0  # type: ignore[arg-type,index]
    )
    for r in rows.values():
        c = float(r["contribution_to_expectancy"])  # type: ignore[arg-type,index]
        r["share_of_positive_contribution"] = (  # type: ignore[index]
            round(c / positive, 4) if c > 0 and positive else None
        )
    return {
        "trades": n,
        "expectancy_r": round(total, 4),
        "total_r": round(total * n, 1),
        "by_exit": rows,
        "identity_check": round(
            sum(sum(t.gross_r for t in trades if t.exit_reason == k) for k in rows) / n
            - total,
            12,
        ),
    }


def win_payoff(trades: list[Trade]) -> dict[str, object]:
    """E[R] = (w - w*) x (W + L), with w* the break-even win rate.

    An exact rearrangement of E[R] = wW - (1-w)L. It separates how much
    the win rate clears break-even from what each point of win rate is
    worth given the payoff, without either term being fitted.
    """
    r = [t.gross_r for t in trades]
    wins = [x for x in r if x > 0]
    losses = [x for x in r if x <= 0]
    w = len(wins) / len(r)
    win_size = mean(wins)
    loss_size = -mean(losses)
    breakeven_w = loss_size / (win_size + loss_size)
    return {
        "win_rate": round(w, 5),
        "mean_win_r": round(win_size, 4),
        "mean_loss_r": round(-loss_size, 4),
        "payoff_ratio": round(win_size / loss_size, 4),
        "breakeven_win_rate": round(breakeven_w, 5),
        "win_rate_excess": round(w - breakeven_w, 5),
        "payoff_span_r": round(win_size + loss_size, 4),
        "expectancy_reconstructed": round(
            (w - breakeven_w) * (win_size + loss_size), 6
        ),
        "expectancy_measured": round(mean(r), 6),
    }


def cost_block(trades: list[Trade]) -> dict[str, object]:
    """What cost takes, charged per trade against its own stop distance."""
    med_stop = median([t.risk_per_share / t.entry for t in trades])
    costs = [
        MNQ_COST_R_AT_MEDIAN_STOP * med_stop / (t.risk_per_share / t.entry)
        for t in trades
    ]
    gross = mean([t.gross_r for t in trades])
    net = mean([t.gross_r - c for t, c in zip(trades, costs, strict=True)])
    lo, hi = boot_ci([t.gross_r - c for t, c in zip(trades, costs, strict=True)])
    return {
        "anchor": "P804's measured mean MNQ round trip, in R at the sample's median stop",
        "mean_cost_r": round(mean(costs), 5),
        "median_cost_r": round(median(costs), 5),
        "p90_cost_r": round(sorted(costs)[int(0.9 * len(costs))], 5),
        "gross_expectancy_r": round(gross, 4),
        "net_expectancy_r": round(net, 4),
        "net_ci95": [round(lo, 4), round(hi, 4)],
        "share_of_gross_taken_by_cost": round((gross - net) / gross, 4)
        if gross
        else None,
    }


# --------------------------------------------------------------------------
# B. Geometry against direction.
# --------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class Pair:
    day: str
    signal_direction: int
    signal_r: float
    anti_r: float
    signal_exit: str
    anti_exit: str
    or_pct: float
    stop_pct_signal: float
    stop_pct_anti: float


def build_pairs(built: list[object]) -> tuple[list[Pair], dict[str, int]]:
    """Both directions on every session where both are placeable."""
    pairs: list[Pair] = []
    skipped: Counter[str] = Counter()
    for session in built:
        direction = signal_direction(session)  # type: ignore[arg-type]
        if direction == 0:
            skipped["flat_opening_range"] += 1
            continue
        a = run_forced(session, direction)  # type: ignore[arg-type]
        b = run_forced(session, -direction)  # type: ignore[arg-type]
        if isinstance(a, str) or isinstance(b, str):
            skipped[a if isinstance(a, str) else "anti_" + str(b)] += 1
            continue
        pairs.append(
            Pair(
                day=a.day,
                signal_direction=direction,
                signal_r=a.gross_r,
                anti_r=b.gross_r,
                signal_exit=a.exit_reason,
                anti_exit=b.exit_reason,
                or_pct=a.range_pct,
                stop_pct_signal=a.risk_per_share / a.entry,
                stop_pct_anti=b.risk_per_share / b.entry,
            )
        )
    return pairs, dict(skipped)


def split(pairs: list[Pair], *, seed: int = SEED) -> dict[str, object]:
    """The exact geometry/direction split, with intervals and a permutation."""
    sig = [p.signal_r for p in pairs]
    anti = [p.anti_r for p in pairs]
    geo = [(p.signal_r + p.anti_r) / 2.0 for p in pairs]
    dirn = [(p.signal_r - p.anti_r) / 2.0 for p in pairs]

    # Under the null that the opening range carries no directional
    # information, taking the signal or its opposite is a coin flip on
    # every session. Flipping each session independently is that null,
    # exactly, and it holds all geometry fixed.
    rng = random.Random(seed)
    observed = mean(sig)
    at_least = 0
    for _ in range(PERMUTATIONS):
        total = 0.0
        for p in pairs:
            total += p.signal_r if rng.random() < 0.5 else p.anti_r
        if total / len(pairs) >= observed:
            at_least += 1

    g_lo, g_hi = boot_ci(geo)
    d_lo, d_hi = boot_ci(dirn)
    s_lo, s_hi = boot_ci(sig)
    return {
        "paired_sessions": len(pairs),
        "signal_expectancy_r": round(mean(sig), 4),
        "signal_ci95": [round(s_lo, 4), round(s_hi, 4)],
        "anti_expectancy_r": round(mean(anti), 4),
        "geometry_component_r": round(mean(geo), 4),
        "geometry_ci95": [round(g_lo, 4), round(g_hi, 4)],
        "direction_component_r": round(mean(dirn), 4),
        "direction_ci95": [round(d_lo, 4), round(d_hi, 4)],
        "geometry_share": round(mean(geo) / mean(sig), 4) if mean(sig) else None,
        "direction_share": round(mean(dirn) / mean(sig), 4) if mean(sig) else None,
        "sign_flip_permutations": PERMUTATIONS,
        "p_direction_one_sided": (at_least + 1) / (PERMUTATIONS + 1),
        "identity_check": round(mean(geo) + mean(dirn) - mean(sig), 12),
        "signal_exit_mix": dict(Counter(p.signal_exit for p in pairs)),
        "anti_exit_mix": dict(Counter(p.anti_exit for p in pairs)),
        "arm_asymmetry": {
            "what": "the two arms do not share a stop. The entry sits where "
            "the opening range closed, so the signal direction's stop reaches "
            "across the range and the opposite direction's stop is the near "
            "side. The opposite arm therefore trades a tighter stop and a "
            "nearer target, which is why it hits the target more often and "
            "still loses.",
            "mean_stop_pct_signal": round(mean([p.stop_pct_signal for p in pairs]), 6),
            "mean_stop_pct_anti": round(mean([p.stop_pct_anti for p in pairs]), 6),
            "median_stop_pct_signal": round(
                median([p.stop_pct_signal for p in pairs]), 6
            ),
            "median_stop_pct_anti": round(median([p.stop_pct_anti for p in pairs]), 6),
        },
    }


def symmetric_control(
    pairs: list[Pair], *, top_share: float = 0.2
) -> dict[str, object]:
    """The split again, on sessions where both arms have almost the same stop.

    The two arms differ in geometry as well as direction, so the headline
    split answers "what would a trader with no directional view earn
    facing this opening range?" rather than isolating direction alone. On
    the sessions where the entry happens to sit near the middle of the
    opening range, the two stops are nearly equal and the geometry
    difference all but disappears. If the directional component survives
    there, it is not the stop asymmetry wearing another name.
    """
    ratio = [
        (
            min(p.stop_pct_signal, p.stop_pct_anti)
            / max(p.stop_pct_signal, p.stop_pct_anti),
            p,
        )
        for p in pairs
    ]
    ratio.sort(key=lambda r: -r[0])
    keep = [p for _, p in ratio[: max(50, int(top_share * len(ratio)))]]
    sig = [p.signal_r for p in keep]
    geo = [(p.signal_r + p.anti_r) / 2.0 for p in keep]
    dirn = [(p.signal_r - p.anti_r) / 2.0 for p in keep]
    d_lo, d_hi = boot_ci(dirn, seed=SEED + 7)
    worst = min(r for r, _ in ratio[: len(keep)])
    return {
        "sessions": len(keep),
        "selection": f"the {top_share:.0%} of sessions whose two arms have the "
        "most nearly equal stop distances",
        "worst_stop_ratio_kept": round(worst, 4),
        "mean_stop_pct_signal": round(mean([p.stop_pct_signal for p in keep]), 6),
        "mean_stop_pct_anti": round(mean([p.stop_pct_anti for p in keep]), 6),
        "signal_r": round(mean(sig), 4),
        "geometry_r": round(mean(geo), 4),
        "direction_r": round(mean(dirn), 4),
        "direction_ci95": [round(d_lo, 4), round(d_hi, 4)],
        "direction_excludes_zero": d_lo > 0 or d_hi < 0,
    }


def baseline_ladder(rows, *, seed: int = SEED) -> dict[str, object]:
    """What the rule earns, against every simpler thing it could have done.

    The first pass here compared the rule with its exact opposite and put
    almost the whole edge on "direction". That comparison is not clean:
    the entry sits where the opening range closed, so the rule's own side
    reaches its stop across the range while the opposite side's stop is a
    hair away. The two arms differ in stop width as much as in direction.

    This ladder separates them. A coin flip faces the same distribution
    of opening ranges and chooses nothing. "Always the wider stop" makes
    the geometry choice without looking at direction. The rule makes
    both. The gaps between the rungs are what each choice is worth.
    """
    long_r = [a.gross_r for _, a, _ in rows]
    short_r = [b.gross_r for _, _, b in rows]
    coin = [(a.gross_r + b.gross_r) / 2.0 for _, a, b in rows]
    rule = [(a if d > 0 else b).gross_r for d, a, b in rows]
    wide = [
        (a if a.risk_per_share > b.risk_per_share else b).gross_r for _, a, b in rows
    ]
    narrow = [
        (a if a.risk_per_share < b.risk_per_share else b).gross_r for _, a, b in rows
    ]
    agree = [1 for d, a, b in rows if (d > 0) == (a.risk_per_share > b.risk_per_share)]

    def block(name, values):
        lo, hi = boot_ci(values, seed=seed + len(name))
        return {
            "strategy": name,
            "expectancy_r": round(mean(values), 4),
            "ci95": [round(lo, 4), round(hi, 4)],
        }

    # the two gaps, measured pairwise on the same sessions
    width_gain = [w - c for w, c in zip(wide, coin, strict=True)]
    signal_gain = [r - w for r, w in zip(rule, wide, strict=True)]
    w_lo, w_hi = boot_ci(width_gain, seed=seed + 1)
    s_lo, s_hi = boot_ci(signal_gain, seed=seed + 2)

    # the directional residual lives entirely on the sessions where the two
    # rules disagree, so that is where it is tested
    disagree = [
        (r, w)
        for (r, w), (d, a, b) in zip(zip(rule, wide, strict=True), rows, strict=True)
        if (d > 0) != (a.risk_per_share > b.risk_per_share)
    ]
    diff = [r - w for r, w in disagree]
    d_lo, d_hi = boot_ci(diff, seed=seed + 3) if len(diff) > 1 else (float("nan"),) * 2

    return {
        "sessions": len(rows),
        "rule_picks_the_wider_stop": round(len(agree) / len(rows), 4),
        "ladder": [
            block("always the narrow stop", narrow),
            block("always short", short_r),
            block("coin flip - geometry, no choice", coin),
            block("always long", long_r),
            block("always the wider stop", wide),
            block("the published rule", rule),
        ],
        "attribution": {
            "geometry_alone_coin_flip_r": round(mean(coin), 4),
            "stop_width_selection_r": round(mean(width_gain), 4),
            "stop_width_ci95": [round(w_lo, 4), round(w_hi, 4)],
            "directional_signal_r": round(mean(signal_gain), 4),
            "directional_signal_ci95": [round(s_lo, 4), round(s_hi, 4)],
            "total_r": round(mean(rule), 4),
            "identity_check": round(
                mean(coin) + mean(width_gain) + mean(signal_gain) - mean(rule), 12
            ),
            "share_of_lift_from_stop_width": round(
                mean(width_gain) / (mean(width_gain) + mean(signal_gain)), 4
            ),
            "share_of_lift_from_direction": round(
                mean(signal_gain) / (mean(width_gain) + mean(signal_gain)), 4
            ),
        },
        "directional_residual_where_the_rules_disagree": {
            "sessions": len(diff),
            "share_of_all_sessions": round(len(diff) / len(rows), 4),
            "mean_difference_r": round(mean(diff), 4) if diff else None,
            "ci95": [round(d_lo, 4), round(d_hi, 4)],
            "excludes_zero": bool(d_lo > 0 or d_hi < 0),
        },
    }


def rho_in_r(
    values: list[float], outcome: list[float], strata: list[int], *, buckets: int = 5
) -> dict[str, object]:
    """Turn a within-stratum rank correlation into the units of the decision.

    A rho of 0.10 is a real association and a small one. This says what
    it is worth in R, and it buckets *inside* each stratum before pooling
    so that it answers the same question the correlation did. Bucketing
    across the whole sample instead would let the stratifying variable
    back in, and can even flip the sign.

    A column with two values is reported as two groups, because dividing
    a 0/1 column into five is meaningless.
    """
    groups: dict[int, list[int]] = {}
    for i, s in enumerate(strata):
        groups.setdefault(s, []).append(i)

    distinct = sorted(set(values))
    if len(distinct) <= 2:
        rows = []
        for level in distinct:
            members = [i for i in range(len(values)) if values[i] == level]
            rs = [outcome[i] for i in members]
            lo, hi = boot_ci(rs, seed=SEED + int(level), draws=4000)
            rows.append(
                {
                    "bucket": f"={level:g}",
                    "trades": len(members),
                    "mean_r": round(mean(rs), 4),
                    "mean_r_ci95": [round(lo, 4), round(hi, 4)],
                }
            )
        spread = (
            round(float(rows[0]["mean_r"]) - float(rows[-1]["mean_r"]), 4)
            if len(rows) == 2
            else None
        )
        return {"kind": "binary", "buckets": rows, "spread_low_to_high_r": spread}

    # bucket inside each stratum, then pool the bucket by size
    pooled: list[list[float]] = [[] for _ in range(buckets)]
    for members in groups.values():
        if len(members) < buckets * 2:
            continue
        order = sorted(members, key=lambda i: values[i])
        n = len(order)
        for b in range(buckets):
            for i in order[b * n // buckets : (b + 1) * n // buckets]:
                pooled[b].append(outcome[i])
    rows = []
    for b, rs in enumerate(pooled):
        if not rs:
            continue
        lo, hi = boot_ci(rs, seed=SEED + b, draws=4000)
        rows.append(
            {
                "bucket": f"Q{b + 1}",
                "trades": len(rs),
                "mean_r": round(mean(rs), 4),
                "mean_r_ci95": [round(lo, 4), round(hi, 4)],
            }
        )
    return {
        "kind": "stratified_quintiles",
        "buckets": rows,
        "spread_q1_to_q5_r": round(
            float(rows[0]["mean_r"]) - float(rows[-1]["mean_r"]), 4
        )
        if len(rows) >= 2
        else None,
        "monotone": all(
            float(rows[k]["mean_r"]) >= float(rows[k + 1]["mean_r"])
            for k in range(len(rows) - 1)
        )
        or all(
            float(rows[k]["mean_r"]) <= float(rows[k + 1]["mean_r"])
            for k in range(len(rows) - 1)
        ),
    }


def stratified_split(pairs: list[Pair], key, labels: list[str]) -> dict[str, object]:
    """The same split inside each stratum, so geometry is held roughly fixed."""
    buckets: dict[str, list[Pair]] = {label: [] for label in labels}
    for p in pairs:
        buckets[key(p)].append(p)
    out: dict[str, object] = {}
    for label, members in buckets.items():
        if len(members) < 30:
            continue
        sig = [m.signal_r for m in members]
        geo = [(m.signal_r + m.anti_r) / 2.0 for m in members]
        dirn = [(m.signal_r - m.anti_r) / 2.0 for m in members]
        d_lo, d_hi = boot_ci(dirn, seed=SEED + len(label))
        out[label] = {
            "sessions": len(members),
            "signal_r": round(mean(sig), 4),
            "geometry_r": round(mean(geo), 4),
            "direction_r": round(mean(dirn), 4),
            "direction_ci95": [round(d_lo, 4), round(d_hi, 4)],
            "excludes_zero": bool(d_lo > 0 or d_hi < 0),
        }
    return out


def _centred_ranks(values):
    """Midranks, centred on their own mean, with the vector's norm."""
    r = midranks(values)
    m = sum(r) / len(r)
    c = [v - m for v in r]
    return c, math.sqrt(sum(v * v for v in c))


class Stratified:
    """Within-stratum rank correlation, set up once and reused.

    The point of stratifying is that whatever the stratum holds fixed
    cannot be what a surviving correlation is measuring. Ranking inside
    each stratum does that, and pooling by stratum size gives one number
    per feature.

    Permuting the outcome inside a stratum leaves every feature's ranks
    untouched, so the feature side is computed once and each permutation
    costs one dot product per feature per stratum. That is what makes a
    family-wise permutation test affordable here.
    """

    def __init__(self, columns, strata, *, minimum=10):
        groups = {}
        for i, s in enumerate(strata):
            groups.setdefault(s, []).append(i)
        self.groups = [m for m in groups.values() if len(m) >= minimum]
        self.weight = sum(len(m) for m in self.groups)
        self.names = sorted(columns)
        self.feature = {}
        for name in self.names:
            self.feature[name] = [
                _centred_ranks([columns[name][i] for i in members])
                for members in self.groups
            ]

    def prepare_outcome(self, outcome):
        return [
            _centred_ranks([outcome[i] for i in members]) for members in self.groups
        ]

    def rho(self, name, prepared):
        total = 0.0
        for (fx, fnorm), (fy, ynorm) in zip(self.feature[name], prepared, strict=True):
            if fnorm <= 0 or ynorm <= 0:
                continue
            total += (sum(map(mul, fx, fy)) / (fnorm * ynorm)) * len(fx)
        return total / self.weight if self.weight else 0.0


def residual_information(columns, outcome, strata, *, seed=SEED, permutations=4000):
    """Does any feature predict the outcome once geometry is held fixed?

    Each feature's within-stratum rank correlation is scored against
    permutations that shuffle the outcome inside each stratum, which is
    the null of no information beyond what the stratum already encodes.
    The largest |rho| across the family is scored the same way, so the
    family's question is answered before any single feature's is.
    """
    engine = Stratified(columns, strata)
    names = engine.names
    prepared = engine.prepare_outcome(outcome)
    observed = {n: engine.rho(n, prepared) for n in names}
    observed_max = max((abs(v) for v in observed.values()), default=0.0)

    rng = random.Random(seed)
    beats = dict.fromkeys(names, 0)
    family_beats = 0
    for _ in range(permutations):
        shuffled = []
        for vec, norm in prepared:
            copy = list(vec)
            rng.shuffle(copy)
            shuffled.append((copy, norm))
        best = 0.0
        for n in names:
            r = abs(engine.rho(n, shuffled))
            if r >= abs(observed[n]):
                beats[n] += 1
            if r > best:
                best = r
        if best >= observed_max:
            family_beats += 1

    raw = [(beats[n] + 1) / (permutations + 1) for n in names]
    bh = benjamini_hochberg(raw)
    m = len(names)
    return {
        "permutations": permutations,
        "features": m,
        "strata": len(engine.groups),
        "observations": engine.weight,
        "family_observed_max_abs_rho": round(observed_max, 4),
        "p_family": (family_beats + 1) / (permutations + 1),
        "per_feature": {
            n: {
                "rho_within_strata": round(observed[n], 4),
                "p_raw": round(raw[k], 5),
                "p_bonferroni": round(min(1.0, raw[k] * m), 5),
                "p_bh": round(bh[k], 5),
                "survives": min(1.0, raw[k] * m) < 0.05 and abs(observed[n]) >= 0.05,
            }
            for k, n in enumerate(names)
        },
    }

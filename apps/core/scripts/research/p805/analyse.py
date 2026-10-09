"""P805 — what the tail trades are, measured against everything else.

This is descriptive intelligence. It creates no filter, changes no entry
and no exit, and runs no tournament. It answers one question: do the
trades that carry the ORB's entire return come from identifiable
conditions, or are they extreme outcomes of an ordinary process?

The first thing it establishes is what the tail actually is.
"""

from __future__ import annotations

import json
import math
import random
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "p804"))

from data import api_key, full_sessions, load, sessions
from features import PRE, REGISTRY, TEMPORAL, build
from rules import run_session
from tailstats import compare_all, proportion_test

REPO = Path(__file__).resolve().parents[5]
CACHE = Path(
    "/tmp/claude-0/-home-user-AURUM-THE-ZENNIN-/"
    "d7f259bd-ec65-5fec-8a7d-ef324817a537/scratchpad/p804/cache"
)
OUT = REPO / "docs" / "evidence" / "p805"
SEED = 20260925
PERMUTATIONS = 20000

REGIME_LEVELS = {
    "trend": ("bull", "bear", "sideways"),
    "volatility": ("high", "middle", "low"),
    "crisis": ("crisis", "calm"),
    "behaviour": ("trending", "mean_reverting"),
    "compression": ("compressed", "normal", "expanded"),
}


def define_tail(observations: list[object]) -> tuple[list[int], dict[str, object]]:
    """What the tail is, established before anything is measured about it.

    P804 reported the top 1% of trades by R. Every trade that reaches the
    published 10x target exits at exactly +10.0 R, so the R series has a
    120-way tie at the maximum and a 1% cut takes 45 of those 120 in
    whatever order the sort happened to produce. The 45 are not a
    category; the 120 are. This analysis uses the 120.
    """
    by_r = sorted(range(len(observations)), key=lambda i: -observations[i].gross_r)  # type: ignore[attr-defined]
    top_one_pct = max(1, int(0.01 * len(observations)))
    tied = [
        i
        for i, o in enumerate(observations)
        if abs(o.gross_r - 10.0) < 1e-9  # type: ignore[attr-defined]
    ]
    targets = [
        i
        for i, o in enumerate(observations)
        if o.exit_reason == "target"  # type: ignore[attr-defined]
    ]
    return targets, {
        "trades_analysed": len(observations),
        "one_percent_cut": top_one_pct,
        "trades_tied_at_exactly_10R": len(tied),
        "trades_exiting_at_the_target": len(targets),
        "cut_is_inside_the_tie": len(tied) > top_one_pct,
        "nth_largest_r": [
            round(observations[by_r[k]].gross_r, 6)  # type: ignore[attr-defined]
            for k in (0, top_one_pct - 1, top_one_pct, len(targets) - 1, len(targets))
        ],
        "finding": (
            f"Every target exit returns exactly +10.0 R, so the R series has a "
            f"{len(tied)}-way tie at its maximum. A 1% cut takes "
            f"{top_one_pct} of those {len(tied)} in sort order, which is not a "
            f"property of the trades. The population that exists is the "
            f"{len(targets)} target hits, and this analysis uses it."
        ),
    }


def permutation_categorical(
    labels: list[int], tail_index: list[int], *, seed: int = SEED
) -> dict[str, float]:
    """Does the tail's spread across categories differ from the rest's?

    A chi-square statistic scored against label permutations, so no
    distributional assumption is needed and small cells are handled by
    the null itself rather than by a rule of thumb.
    """
    n = len(labels)
    n1 = len(tail_index)
    overall = Counter(labels)
    levels = sorted(overall)

    def stat(pick: list[int]) -> float:
        got = Counter(labels[i] for i in pick)
        total = 0.0
        for level in levels:
            expected = overall[level] * n1 / n
            if expected > 0:
                total += (got.get(level, 0) - expected) ** 2 / expected
        return total

    observed = stat(tail_index)
    rng = random.Random(seed)
    pool = list(range(n))
    at_least = sum(
        1 for _ in range(PERMUTATIONS) if stat(rng.sample(pool, n1)) >= observed
    )
    return {
        "levels": len(levels),
        "chi_square": observed,
        "p_permutation": (at_least + 1) / (PERMUTATIONS + 1),
    }


def clustering(
    all_days: list[str], tail_days: set[str], *, window: int = 10, seed: int = SEED
) -> dict[str, object]:
    """Do tail trades sit near other tail trades more than chance allows?

    For every tail trade, count the other tail trades inside a window of
    sessions either side. The total is compared against the same count
    under random reassignment of which trades are tail, which holds the
    session grid and the tail's size fixed and varies only where they
    fall.
    """
    index = {d: i for i, d in enumerate(all_days)}
    positions = sorted(index[d] for d in tail_days)
    n = len(all_days)
    k = len(positions)

    def neighbours(pos: list[int]) -> int:
        s = set(pos)
        total = 0
        for p in pos:
            for q in range(p - window, p + window + 1):
                if q != p and q in s:
                    total += 1
        return total

    observed = neighbours(positions)
    rng = random.Random(seed)
    pool = list(range(n))
    null = [neighbours(sorted(rng.sample(pool, k))) for _ in range(2000)]
    null.sort()
    at_least = sum(1 for v in null if v >= observed)
    expected = sum(null) / len(null)

    # Dispersion of counts in fixed blocks: 1.0 is Poisson-like.
    block = 60
    counts = [0] * (n // block + 1)
    for p in positions:
        counts[p // block] += 1
    mean = sum(counts) / len(counts)
    var = sum((c - mean) ** 2 for c in counts) / (len(counts) - 1)
    return {
        "window_sessions": window,
        "tail_trades": k,
        "observed_neighbour_pairs": observed,
        "expected_under_random": round(expected, 1),
        "ratio": round(observed / expected, 3) if expected else None,
        "p_permutation": (at_least + 1) / (len(null) + 1),
        "block_sessions": block,
        "index_of_dispersion": round(var / mean, 3) if mean else None,
        "blocks_with_no_tail_trade": sum(1 for c in counts if c == 0),
        "blocks": len(counts),
    }


def decompose(observations: list[object], tail_index: list[int]) -> dict[str, object]:
    """Why a target hit happens at all, in the rule's own arithmetic.

    The rule exits at ten times the entry-to-stop distance, so a target
    hit is exactly the statement that the session travelled ten stop
    distances the trade's way. Written as a ratio,

        mfe_r = (favourable travel / price) / (stop distance / price)

    and in logs the two sides add. The mean gap in log mfe_r between the
    tail and the rest therefore splits exactly into a numerator part -
    the day was bigger - and a denominator part - the opening range was
    smaller. The split says which one the tail is made of.
    """
    tail = set(tail_index)
    num_t, den_t, num_r, den_r = [], [], [], []
    for i, o in enumerate(observations):
        f = o.features  # type: ignore[attr-defined]
        # Exact, not reconstructed: mfe_r is favourable travel divided by
        # the stop distance, and stop_pct is that stop distance divided by
        # price, so their product is the travel as a fraction of price.
        stop_pct = f["stop_pct"]
        move_pct = f["mfe_r_session"] * stop_pct
        if move_pct <= 0 or stop_pct <= 0:
            continue
        (num_t if i in tail else num_r).append(math.log(move_pct))
        (den_t if i in tail else den_r).append(math.log(stop_pct))

    def mean(v: list[float]) -> float:
        return sum(v) / len(v) if v else float("nan")

    d_num = mean(num_t) - mean(num_r)
    d_den = mean(den_t) - mean(den_r)
    total = d_num - d_den
    return {
        "identity": (
            "log(mfe_r) = log(favourable travel / price) - log(stop distance / price). "
            "An exact identity, not an approximation: both terms are measured "
            "on the same trades and add to the whole gap by construction."
        ),
        "log_gap_total": round(total, 4),
        "from_a_bigger_day": round(d_num, 4),
        "from_a_smaller_opening_range": round(-d_den, 4),
        "share_from_a_bigger_day": round(d_num / total, 4) if total else None,
        "share_from_a_smaller_opening_range": round(-d_den / total, 4)
        if total
        else None,
        "note": (
            "The larger share is the side of the ratio the tail is made of. "
            "This says how a target hit happens, not whether it was "
            "foreseeable: only the stop-distance term is knowable at 09:35."
        ),
    }


def main() -> int:
    key = api_key(REPO / "apps" / "core" / ".env")
    OUT.mkdir(parents=True, exist_ok=True)
    built = full_sessions(sessions("QQQ", load(key, "QQQ", range(2008, 2027), CACHE)))
    trades = [o for s in built if not isinstance(o := run_session(s), str)]
    obs = build(built, trades)
    print(f"observations with a full trailing year: {len(obs):,} of {len(trades):,}")

    tail_index, definition = define_tail(obs)
    print(definition["finding"])

    # ---- one family: every continuous feature plus every regime flag ----
    columns: dict[str, list[float]] = {
        name: [o.features[name] for o in obs] for name in REGISTRY
    }
    kinds: dict[str, str] = {name: REGISTRY[name][0] for name in REGISTRY}
    # Direction is known at 09:35 and belongs in the same family as
    # everything else, so it is corrected alongside them rather than
    # tested on its own where it would escape the multiplicity.
    columns["direction_is_long"] = [1.0 if o.direction == 1 else 0.0 for o in obs]
    kinds["direction_is_long"] = PRE
    for dimension, levels in REGIME_LEVELS.items():
        for level in levels:
            key_name = f"regime_{dimension}_{level}"
            columns[key_name] = [
                1.0 if o.regimes[dimension] == level else 0.0 for o in obs
            ]
            kinds[key_name] = PRE
    # drop anything that failed to compute anywhere
    for name in list(columns):
        if any(math.isnan(v) or math.isinf(v) for v in columns[name]):
            del columns[name]
            del kinds[name]
            print(f"   dropped {name}: not finite on every trade")

    comparisons, family = compare_all(columns, kinds, tail_index, len(obs))
    comparisons.sort(key=lambda c: -abs(c.cliffs_delta))

    # ---- temporal spread ----
    temporal: dict[str, object] = {}
    for dimension in TEMPORAL:
        labels = [o.temporal[dimension] for o in obs]
        temporal[dimension] = permutation_categorical(labels, tail_index)
        counts = Counter(labels[i] for i in tail_index)
        temporal[dimension]["tail_counts"] = dict(sorted(counts.items()))  # type: ignore[index]
        base = Counter(labels)
        temporal[dimension]["tail_rate_per_level"] = {  # type: ignore[index]
            k: round(counts.get(k, 0) / base[k], 4) for k in sorted(base)
        }

    # ---- regime rates as plain proportions ----
    regime_table: dict[str, object] = {}
    tail_set = set(tail_index)
    for dimension, levels in REGIME_LEVELS.items():
        rows = {}
        for level in levels:
            in_tail = sum(1 for i in tail_index if obs[i].regimes[dimension] == level)
            in_rest = sum(
                1
                for i in range(len(obs))
                if i not in tail_set and obs[i].regimes[dimension] == level
            )
            rows[level] = proportion_test(
                in_tail, len(tail_index), in_rest, len(obs) - len(tail_index)
            )
            rows[level]["tail_count"] = in_tail
            rows[level]["rest_count"] = in_rest
        regime_table[dimension] = rows

    # ---- how often does a trade in each regime become a tail trade ----
    hit_rate: dict[str, object] = {}
    for dimension, levels in REGIME_LEVELS.items():
        hit_rate[dimension] = {
            level: {
                "trades": sum(1 for o in obs if o.regimes[dimension] == level),
                "tail": sum(
                    1
                    for i, o in enumerate(obs)
                    if o.regimes[dimension] == level and i in tail_set
                ),
            }
            for level in levels
        }
        for row in hit_rate[dimension].values():  # type: ignore[union-attr]
            row["rate"] = (
                round(row["tail"] / row["trades"], 5) if row["trades"] else None
            )

    # ---- clustering ----
    all_days = [s.day for s in built]
    cluster = clustering(all_days, {obs[i].day for i in tail_index})

    # Clustering and the five temporal dimensions are one family of six
    # questions about when the tail falls. Correcting them together is
    # what stops the best of six p-values from being read as one.
    concentration_family = {
        "tests": 6,
        "members": ["clustering_in_time", *TEMPORAL],
        "raw_p": {
            "clustering_in_time": cluster["p_permutation"],
            **{d: temporal[d]["p_permutation"] for d in TEMPORAL},  # type: ignore[index]
        },
    }
    concentration_family["bonferroni_p"] = {
        k: min(1.0, v * 6)
        for k, v in concentration_family["raw_p"].items()  # type: ignore[union-attr]
    }
    concentration_family["any_survives"] = any(
        v < 0.05
        for v in concentration_family["bonferroni_p"].values()  # type: ignore[union-attr]
    )

    # ---- the concentration, as a rate the reader can act on knowing ----
    pctiles = sorted((o.features["or_pctile_250"], i) for i, o in enumerate(obs))
    bucket_of: dict[int, int] = {}
    for rank, (_, i) in enumerate(pctiles):
        bucket_of[i] = min(4, rank * 5 // len(pctiles))
    or_quintiles: dict[str, object] = {}
    for q in range(5):
        members = [i for i in range(len(obs)) if bucket_of[i] == q]
        hits = sum(1 for i in members if i in tail_set)
        edges = [obs[i].features["or_pctile_250"] for i in members]
        or_quintiles[f"Q{q + 1}"] = {
            "opening_range_percentile_range": [
                round(min(edges), 4),
                round(max(edges), 4),
            ],
            "trades": len(members),
            "tail_trades": hits,
            "tail_rate": round(hits / len(members), 5) if members else None,
        }
    narrowest = or_quintiles["Q1"]
    widest = or_quintiles["Q5"]
    or_quintiles["concentration_ratio_Q1_over_Q5"] = (
        round(narrowest["tail_rate"] / widest["tail_rate"], 2)  # type: ignore[index,operator]
        if widest["tail_rate"]  # type: ignore[index]
        else None
    )
    or_quintiles["test_Q1_vs_Q5"] = proportion_test(
        narrowest["tail_trades"],
        narrowest["trades"],  # type: ignore[index,arg-type]
        widest["tail_trades"],
        widest["trades"],  # type: ignore[index,arg-type]
    )

    # ---- does the answer depend on which 45 of the tie you pick? ----
    # P804 reported "the top 1%", which is 43 of these trades chosen by sort
    # order. If the finding is real it must not move when a different 43 are
    # drawn. This resamples that choice and reports the spread.
    rng = random.Random(SEED)
    k = max(1, int(0.01 * len(obs)))
    sub_deltas = []
    for _ in range(1000):
        pick = rng.sample(tail_index, min(k, len(tail_index)))
        picked = [obs[i].features["or_pctile_250"] for i in pick]
        others = [
            obs[i].features["or_pctile_250"]
            for i in range(len(obs))
            if i not in set(pick)
        ]
        picked.sort()
        sub_deltas.append(sum(1 for v in picked if v < 0.5) / len(picked))
        del others
    sub_deltas.sort()
    tie_stability = {
        "one_percent_cut": k,
        "tie_size": len(tail_index),
        "resamples": 1000,
        "statistic": "share of the drawn subset whose opening range is below its own median percentile",
        "median": round(sub_deltas[len(sub_deltas) // 2], 4),
        "p05": round(sub_deltas[int(0.05 * len(sub_deltas))], 4),
        "p95": round(sub_deltas[int(0.95 * len(sub_deltas))], 4),
        "whole_tie_value": round(
            sum(1 for i in tail_index if obs[i].features["or_pctile_250"] < 0.5)
            / len(tail_index),
            4,
        ),
    }

    # ---- direction, and what each quintile earns ----
    tail_long = sum(1 for i in tail_index if obs[i].direction == 1)
    rest_long = sum(
        1 for i in range(len(obs)) if i not in tail_set and obs[i].direction == 1
    )
    direction = proportion_test(
        tail_long, len(tail_index), rest_long, len(obs) - len(tail_index)
    )
    direction["tail_long"] = tail_long
    direction["tail_short"] = len(tail_index) - tail_long

    # The bridge back to P804: the quintile with the most tail trades is also
    # the quintile cost hurts most, because cost is charged against the stop
    # distance. Both are measured here rather than asserted.
    MNQ_COST_R_AT_MEDIAN = 0.0191  # P804's measured mean cost_r on MNQ
    for q in range(5):
        row = or_quintiles[f"Q{q + 1}"]
        members = [i for i in range(len(obs)) if bucket_of[i] == q]
        gross = [obs[i].gross_r for i in members]
        # cost in R scales inversely with the stop distance, so charge each
        # trade its own, anchored on the whole sample's median stop
        med_stop = sorted(o.features["stop_pct"] for o in obs)[len(obs) // 2]
        net = [
            obs[i].gross_r
            - MNQ_COST_R_AT_MEDIAN * med_stop / obs[i].features["stop_pct"]
            for i in members
        ]
        row["gross_expectancy_r"] = round(sum(gross) / len(gross), 4)  # type: ignore[index]
        row["net_expectancy_r"] = round(sum(net) / len(net), 4)  # type: ignore[index]
        row["median_cost_r"] = round(  # type: ignore[index]
            sorted(
                MNQ_COST_R_AT_MEDIAN * med_stop / obs[i].features["stop_pct"]
                for i in members
            )[len(members) // 2],
            5,
        )

    # ---- the ordinary-winner contrast ----
    ordinary = [
        i for i, o in enumerate(obs) if o.gross_r > 0 and o.exit_reason != "target"
    ]
    contrast: dict[str, object] = {}
    for name in (
        "or_pct",
        "or_pctile_250",
        "expansion_ratio",
        "mfe_r_session",
        "mae_r_session",
        "bars_held",
        "momentum_persistence",
        "rvol_pctile_250",
        "atr_pctile_250",
        "day_range_pct",
    ):
        if name not in columns:
            continue
        t = [columns[name][i] for i in tail_index]
        w = [columns[name][i] for i in ordinary]
        t.sort()
        w.sort()
        contrast[name] = {
            "tail_median": round(t[len(t) // 2], 5),
            "ordinary_winner_median": round(w[len(w) // 2], 5),
            "n_tail": len(t),
            "n_ordinary_winners": len(w),
        }

    result = {
        "seed": SEED,
        "permutations": PERMUTATIONS,
        "tail_definition": definition,
        "family_wise_test": family,
        "comparisons": [
            {
                "feature": c.feature,
                "kind": c.kind,
                "description": REGISTRY.get(c.feature, ("", "a regime indicator"))[1],
                "n_tail": c.n_tail,
                "n_rest": c.n_rest,
                "median_tail": round(c.median_tail, 6),
                "median_rest": round(c.median_rest, 6),
                "is_binary": c.feature.startswith("regime_")
                or c.feature in {"narrowest_of_7", "direction_is_long"},
                "mean_tail": round(c.mean_tail, 6),
                "mean_rest": round(c.mean_rest, 6),
                "cliffs_delta": round(c.cliffs_delta, 4),
                "delta_ci95": [round(c.delta_ci_low, 4), round(c.delta_ci_high, 4)],
                "magnitude": c.magnitude,
                "z": round(c.z, 3),
                "p_raw": c.p_raw,
                "p_bonferroni": c.p_bonferroni,
                "p_bh": round(c.p_bh, 6),
                "survives": c.survives,
            }
            for c in comparisons
        ],
        "temporal": temporal,
        "regime_composition": regime_table,
        "tail_rate_by_regime": hit_rate,
        "tail_rate_by_opening_range_quintile": or_quintiles,
        "tie_slice_stability": tie_stability,
        "direction_split": direction,
        "clustering": cluster,
        "concentration_family": concentration_family,
        "mechanical_decomposition": decompose(obs, tail_index),
        "tail_vs_ordinary_winners": contrast,
    }
    (OUT / "tail-intelligence.json").write_text(
        json.dumps(result, indent=2, default=str)
    )

    # ---------------- report ----------------
    print("=" * 78)
    print("P805 — TAIL TRADE INTELLIGENCE")
    print("=" * 78)
    print(
        f"\nFAMILY-WISE TEST across {family['features']} features, "
        f"{family['permutations']:,} label permutations"
    )
    print(
        f"   largest |z| observed: {family['observed_max_abs_z']:.3f}   "
        f"p(family) = {family['p_family']:.5f}"
    )

    survivors = [c for c in comparisons if c.survives]
    print(
        f"\nSURVIVING FEATURES — Bonferroni p<0.05 and at least a small effect: "
        f"{len(survivors)} of {len(comparisons)}"
    )
    print(
        f"   {'feature':30s} {'kind':6s} {'tail med':>11s} {'rest med':>11s} "
        f"{'delta':>7s} {'95% CI':>17s} {'size':>10s}"
    )
    for c in survivors:
        binary = c.feature.startswith("regime_") or c.feature in {
            "narrowest_of_7",
            "direction_is_long",
        }
        # A median of a 0/1 column is always 0 or 1 and says nothing; for
        # those the rate is the summary that means something.
        a = c.mean_tail if binary else c.median_tail
        b = c.mean_rest if binary else c.median_rest
        print(
            f"   {c.feature:30s} {c.kind:6s} {a:>11.4f} "
            f"{b:>11.4f} {c.cliffs_delta:>+7.3f} "
            f"[{c.delta_ci_low:>+6.3f},{c.delta_ci_high:>+6.3f}] {c.magnitude:>10s}"
            f"{'  (rates)' if binary else ''}"
        )
    pre = [c for c in survivors if c.kind == PRE]
    print(f"\n   of those, knowable before the entry: {len(pre)}")
    for c in pre:
        print(f"      {c.feature:30s} delta {c.cliffs_delta:+.3f} ({c.magnitude})")

    print(
        "\nREJECTED — measured and failed validation: "
        f"{len(comparisons) - len(survivors)}"
    )

    print("\nCLUSTERING IN TIME")
    print(
        f"   neighbour pairs within +/-{cluster['window_sessions']} sessions: "
        f"{cluster['observed_neighbour_pairs']} observed vs "
        f"{cluster['expected_under_random']} expected  "
        f"(ratio {cluster['ratio']}, p={cluster['p_permutation']:.4f})"
    )
    print(
        f"   index of dispersion over {cluster['block_sessions']}-session blocks: "
        f"{cluster['index_of_dispersion']} (1.0 would be random)"
    )

    print("\nTEMPORAL SPREAD")
    for dimension in TEMPORAL:
        t = temporal[dimension]
        print(
            f"   {dimension:15s} chi2 {t['chi_square']:8.2f}  "  # type: ignore[index]
            f"p(perm) {t['p_permutation']:.4f}"
        )  # type: ignore[index]
    print(
        "\n   CONCENTRATION FAMILY — six questions about when the tail falls,"
        " corrected together"
    )
    for name, raw_p in concentration_family["raw_p"].items():  # type: ignore[union-attr]
        adj = concentration_family["bonferroni_p"][name]  # type: ignore[index]
        print(
            f"      {name:22s} raw {raw_p:.4f}  Bonferroni {adj:.4f}  "
            f"{'SURVIVES' if adj < 0.05 else 'rejected'}"
        )

    print("\nTAIL RATE BY OPENING-RANGE QUINTILE (the narrowest opening ranges first)")
    for q in range(5):
        row = or_quintiles[f"Q{q + 1}"]
        lo, hi = row["opening_range_percentile_range"]  # type: ignore[index]
        print(
            f"   Q{q + 1}  percentile {lo:.3f}-{hi:.3f}  "
            f"{row['tail_trades']:>3}/{row['trades']:>4} = "  # type: ignore[index]
            f"{row['tail_rate']:.4f}"
        )  # type: ignore[index]
    t = or_quintiles["test_Q1_vs_Q5"]
    print(
        f"   narrowest over widest: {or_quintiles['concentration_ratio_Q1_over_Q5']}x  "
        f"(difference {t['difference']:+.4f}, p {t['p_value']:.2e})"
    )  # type: ignore[index]
    print("\n   WHAT EACH QUINTILE EARNS — the same narrow ranges cost the most")
    print(
        f"      {'Q':3s} {'tail rate':>10s} {'gross R':>9s} {'median cost_r':>14s} {'net R':>9s}"
    )
    for q in range(5):
        row = or_quintiles[f"Q{q + 1}"]
        print(
            f"      Q{q + 1}  {row['tail_rate']:>10.4f} "  # type: ignore[index]
            f"{row['gross_expectancy_r']:>+9.4f} {row['median_cost_r']:>14.4f} "  # type: ignore[index]
            f"{row['net_expectancy_r']:>+9.4f}"
        )  # type: ignore[index]
    print(
        f"\n   DIRECTION: tail is {direction['tail_long']} long / "
        f"{direction['tail_short']} short "
        f"({direction['p_tail']:.3f} long vs {direction['p_rest']:.3f} in the rest, "
        f"p {direction['p_value']:.4f})"
    )
    print(
        f"\n   TIE-SLICE STABILITY: drawing {tie_stability['one_percent_cut']} of "
        f"{tie_stability['tie_size']} at random, 1,000 times"
    )
    print(f"      {tie_stability['statistic']}")
    print(
        f"      whole tie {tie_stability['whole_tie_value']:.3f}; "
        f"drawn subsets median {tie_stability['median']:.3f}, "
        f"90% of draws in [{tie_stability['p05']:.3f}, {tie_stability['p95']:.3f}]"
    )

    print("\nMECHANICAL DECOMPOSITION")
    dec = result["mechanical_decomposition"]
    print(f"   {dec['identity']}")  # type: ignore[index]
    print(
        f"   total log gap {dec['log_gap_total']:+.4f}  =  "  # type: ignore[index]
        f"{dec['from_a_bigger_day']:+.4f} from a bigger day  "  # type: ignore[index]
        f"{dec['from_a_smaller_opening_range']:+.4f} from a smaller opening range"
    )  # type: ignore[index]
    print(
        f"   share from a bigger day: {dec['share_from_a_bigger_day']:.1%}   "  # type: ignore[index]
        f"from a smaller opening range: {dec['share_from_a_smaller_opening_range']:.1%}"
    )  # type: ignore[index]

    print(f"\nwritten: {OUT / 'tail-intelligence.json'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

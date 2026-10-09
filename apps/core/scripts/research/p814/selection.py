"""P814 selection — pricing the fact that 43 exits were tried, not one.

The exit table has a winner. That is guaranteed: any 43 candidates
measured on one sample produce a best one, and its measured advantage
is its true advantage plus whatever noise happened to favour it. P813
built a whole false-discovery register out of exactly this mistake, so
the winner is not reported until the selection has been paid for.

Four payments are made, in ascending order of how much they hurt.

**Paired differences, not levels.** Every candidate is scored against
the published ten-R target on the *same trades*, so the enormous
common variance of the underlying strategy cancels. The quantity of
interest is d = R(alternative) - R(published) per trade, and its mean
is what a switch would actually be worth.

**A family-wise null over all 43.** The maximum studentised paired
difference is compared against the maximum obtained under a null in
which the exit makes no difference. The null flips the sign of d in
whole calendar months, the same flip applied to every candidate at
once, so serial correlation within a month and the correlation between
candidates both survive and only the link is destroyed. Unlike P813's
circular shift, the sign-flip space is 2^M and cannot be enumerated,
so it is sampled and the p-value floor is reported alongside the
p-value.

**The pre-registered split.** Discovery (2008-2016) is allowed to
choose. Validation and holdout are then simply read off. Whatever
discovery picks is what gets reported, including when discovery picks
badly - this is the number a researcher in 2017 would actually have
had, and no later knowledge is permitted to improve it.

**Walk-forward selection.** Each year, the exit is re-chosen from every
trade that had already happened and applied to the year that followed.
This is the only test that simulates use, and it prices the instability
of the choice itself as well as the instability of the edge.

A candidate that beats the published rule on the discovery sample and
then fails any of these is a selection artefact and is reported as one.
"""

from __future__ import annotations

import math
import random
from collections import defaultdict

SEED = 814_0003
DRAWS = 5000
BASELINE = "target 10R"


# ------------------------------------------------------------------ basics

def _mean_se(v: list[float]) -> tuple[float, float]:
    n = len(v)
    if n < 2:
        return (v[0] if v else 0.0), float("nan")
    m = sum(v) / n
    sd = math.sqrt(sum((x - m) ** 2 for x in v) / (n - 1))
    return m, sd / math.sqrt(n)


def realise(paths, catalogue, *, cents: float) -> dict[str, list[float]]:
    """Net R per trade for every candidate, in one pass over the paths.

    Held as parallel lists in the population's own order so that any
    subset - a year, an instrument, a permutation block - can be taken
    by index without re-running a single exit rule.
    """
    out = {name: [] for name in catalogue}
    for p in paths:
        burden = p.burden_per_cent() * 100.0
        for name, rule in catalogue.items():
            r, reason, _bar = rule(p)
            legs = 2.0 if reason in ("stop_after_partial", "scaled_out") else 1.0
            out[name].append(r - cents * legs * burden)
    return out


def paired(realised: dict[str, list[float]], *, baseline: str = BASELINE
           ) -> dict[str, list[float]]:
    """d = candidate - baseline, trade by trade."""
    base = realised[baseline]
    return {
        name: [a - b for a, b in zip(v, base, strict=True)]
        for name, v in realised.items() if name != baseline
    }


def table(diffs: dict[str, list[float]]) -> list[dict]:
    rows = []
    for name, d in diffs.items():
        m, se = _mean_se(d)
        rows.append({
            "exit": name,
            "mean_difference": round(m, 5),
            "se": round(se, 5),
            "t": round(m / se, 3) if se and not math.isnan(se) else None,
            "share_improved": round(sum(1 for x in d if x > 0) / len(d), 4),
            "share_worsened": round(sum(1 for x in d if x < 0) / len(d), 4),
            "share_identical": round(sum(1 for x in d if x == 0) / len(d), 4),
        })
    rows.sort(key=lambda r: -(r["t"] or -99))
    return rows


# ------------------------------------------------- family-wise sign-flip null

def _month_blocks(paths) -> list[list[int]]:
    by_month: dict[str, list[int]] = defaultdict(list)
    for i, p in enumerate(paths):
        by_month[p.day[:7]].append(i)
    return [by_month[k] for k in sorted(by_month)]


def family_wise(paths, diffs: dict[str, list[float]], *, draws: int = DRAWS,
                seed: int = SEED) -> dict:
    """Max studentised paired difference against a month-block sign flip.

    The same sign pattern is applied to every candidate in a draw. That
    is deliberate: the candidates are enormously correlated with one
    another - a trailing stop at 1R and at 1.5R agree on most trades -
    and a null that broke that correlation would be far too generous.

    Done naively this is a hundred billion multiplications. It is not
    done naively. A sign flip that is constant within a month leaves
    the mean a signed sum of M month totals rather than of n trades,
    and leaves the sum of squares exactly unchanged, since every term
    is squared. So each candidate needs one precomputed vector of
    month totals and one precomputed sum of squares, after which a
    draw costs M multiply-adds instead of n, and the studentised
    statistic follows in closed form. The result is identical to the
    naive computation, not an approximation of it.
    """
    blocks = _month_blocks(paths)
    names = list(diffs)
    n = len(paths)

    totals: dict[str, list[float]] = {}
    sq: dict[str, float] = {}
    for name in names:
        d = diffs[name]
        totals[name] = [math.fsum(d[i] for i in b) for b in blocks]
        sq[name] = math.fsum(x * x for x in d)

    inv_n = 1.0 / n
    denom = n - 1

    def max_t(sign: list[float] | None) -> tuple[float, str]:
        best, who = -1e18, ""
        for name in names:
            tot = totals[name]
            if sign is None:
                m = math.fsum(tot) * inv_n
            else:
                m = math.fsum(tot[k] * sign[k] for k in range(len(tot))) * inv_n
            var = (sq[name] - n * m * m) / denom
            if var <= 0.0:
                continue
            t = m / math.sqrt(var * inv_n)
            if t > best:
                best, who = t, name
        return best, who

    observed, winner = max_t(None)
    rng = random.Random(seed)
    null = []
    for _ in range(draws):
        sign = [1.0 if rng.random() < 0.5 else -1.0 for _ in blocks]
        null.append(max_t(sign)[0])
    null.sort()
    beat = sum(1 for x in null if x >= observed)
    return {
        "candidates": len(names),
        "month_blocks": len(blocks),
        "draws": draws,
        "observed_max_t": round(observed, 4),
        "observed_winner": winner,
        "null_max_t_median": round(null[len(null) // 2], 4),
        "null_max_t_p95": round(null[int(0.95 * len(null))], 4),
        "p_family_wise": round((beat + 1) / (draws + 1), 5),
        "p_floor": round(1 / (draws + 1), 5),
        "clears_05": (beat + 1) / (draws + 1) < 0.05,
        "null": "sign flip in whole calendar months, one pattern for all "
                "candidates; the space is 2^M and is sampled, not enumerated",
    }


def block_interval(paths, d: list[float], *, draws: int = 2000,
                   seed: int = SEED + 1) -> dict:
    """A month-block bootstrap interval for one candidate's advantage."""
    blocks = _month_blocks(paths)
    sums = [math.fsum(d[i] for i in b) for b in blocks]
    sizes = [len(b) for b in blocks]
    nb = len(blocks)
    rng = random.Random(seed)
    means = []
    for _ in range(draws):
        tot, cnt = 0.0, 0
        for _ in range(nb):
            k = rng.randrange(nb)
            tot += sums[k]
            cnt += sizes[k]
        means.append(tot / cnt if cnt else 0.0)
    means.sort()
    return {
        "draws": draws,
        "mean": round(sum(means) / len(means), 5),
        "lo95": round(means[int(0.025 * draws)], 5),
        "hi95": round(means[int(0.975 * draws)], 5),
        "share_above_zero": round(sum(1 for x in means if x > 0) / draws, 4),
    }


# ------------------------------------------------- the pre-registered split

def split_choice(paths, realised: dict[str, list[float]], *,
                 baseline: str = BASELINE) -> dict:
    """Let discovery choose; read validation and holdout off afterwards.

    Nothing after 2016 informs the choice. The reported holdout figure
    is therefore what the choice was worth, not what the best available
    choice would have been worth.
    """
    idx: dict[str, list[int]] = defaultdict(list)
    for i, p in enumerate(paths):
        idx[p.split].append(i)

    def on(name: str, split: str) -> dict:
        v = [realised[name][i] for i in idx[split]]
        if len(v) < 30:
            return {"n": len(v)}
        m, se = _mean_se(v)
        return {"n": len(v), "mean": round(m, 5), "se": round(se, 5),
                "t": round(m / se, 3) if se else None}

    scored = sorted(
        ((on(name, "discovery").get("mean", -99), name) for name in realised),
        reverse=True,
    )
    picked = scored[0][1]
    rows = []
    for name in realised:
        rows.append({
            "exit": name,
            "discovery": on(name, "discovery"),
            "validation": on(name, "validation"),
            "holdout": on(name, "holdout"),
        })
    rows.sort(key=lambda r: -(r["discovery"].get("mean") or -99))

    def advantage(name: str, split: str) -> float | None:
        a, b = on(name, split), on(baseline, split)
        if "mean" not in a or "mean" not in b:
            return None
        return round(a["mean"] - b["mean"], 5)

    return {
        "discovery_pick": picked,
        "baseline": baseline,
        "pick_discovery": on(picked, "discovery"),
        "pick_validation": on(picked, "validation"),
        "pick_holdout": on(picked, "holdout"),
        "baseline_discovery": on(baseline, "discovery"),
        "baseline_validation": on(baseline, "validation"),
        "baseline_holdout": on(baseline, "holdout"),
        "advantage_discovery": advantage(picked, "discovery"),
        "advantage_validation": advantage(picked, "validation"),
        "advantage_holdout": advantage(picked, "holdout"),
        "all": rows,
    }


# -------------------------------------------------------- walk-forward choice

def walk_forward(paths, realised: dict[str, list[float]], *,
                 baseline: str = BASELINE, min_history: int = 1500) -> dict:
    """Re-choose the exit every year from the past, apply it to the next.

    This is the number that matters, because it is the only one a
    trader could have earned. It charges for the instability of the
    choice: a year in which the past picked badly shows up as a loss
    against the baseline, and those losses are not allowed to be
    quietly dropped.
    """
    years = sorted({p.day[:4] for p in paths})
    by_year: dict[str, list[int]] = defaultdict(list)
    for i, p in enumerate(paths):
        by_year[p.day[:4]].append(i)

    rows, chosen_total, base_total, n_total = [], 0.0, 0.0, 0
    history: list[int] = []
    picks: dict[str, int] = defaultdict(int)
    for y in years:
        if len(history) >= min_history:
            best_name, best_mean = baseline, -1e18
            for name, v in realised.items():
                m = sum(v[i] for i in history) / len(history)
                if m > best_mean:
                    best_name, best_mean = name, m
            live = by_year[y]
            got = sum(realised[best_name][i] for i in live) / len(live)
            base = sum(realised[baseline][i] for i in live) / len(live)
            picks[best_name] += 1
            chosen_total += got * len(live)
            base_total += base * len(live)
            n_total += len(live)
            rows.append({
                "year": y, "n": len(live), "chosen_from_past": best_name,
                "chosen_mean": round(got, 5), "baseline_mean": round(base, 5),
                "lift": round(got - base, 5),
                "history_trades": len(history),
            })
        history.extend(by_year[y])
    wins = sum(1 for r in rows if r["lift"] > 0)
    return {
        "years_traded": len(rows),
        "years_the_choice_beat_the_baseline": wins,
        "pooled_chosen": round(chosen_total / n_total, 5) if n_total else None,
        "pooled_baseline": round(base_total / n_total, 5) if n_total else None,
        "pooled_lift": round((chosen_total - base_total) / n_total, 5)
        if n_total else None,
        "picks": dict(sorted(picks.items(), key=lambda kv: -kv[1])),
        "distinct_picks": len(picks),
        "rows": rows,
    }


# ------------------------------------------------------------- destruction

def destroy(paths, d: list[float]) -> dict:
    """Leave out each year, each instrument, and each half, on one candidate."""
    def sub(keep) -> tuple[float, int]:
        v = [d[i] for i, p in enumerate(paths) if keep(p)]
        return (sum(v) / len(v) if v else float("nan")), len(v)

    years = sorted({p.day[:4] for p in paths})
    syms = sorted({p.symbol for p in paths})
    drop_year = {y: round(sub(lambda p, y=y: p.day[:4] != y)[0], 5) for y in years}
    drop_sym = {s: round(sub(lambda p, s=s: p.symbol != s)[0], 5) for s in syms}
    mid = years[len(years) // 2]
    first, n1 = sub(lambda p: p.day[:4] < mid)
    second, n2 = sub(lambda p: p.day[:4] >= mid)
    half = syms[: len(syms) // 2]
    sa, na = sub(lambda p: p.symbol in half)
    sb, nb = sub(lambda p: p.symbol not in half)
    only_year = {}
    for y in years:
        v = [d[i] for i, p in enumerate(paths) if p.day[:4] == y]
        if len(v) >= 100:
            only_year[y] = round(sum(v) / len(v), 5)
    return {
        "worst_year_to_drop": min(drop_year, key=lambda k: drop_year[k]),
        "min_after_dropping_a_year": min(drop_year.values()),
        "worst_instrument_to_drop": min(drop_sym, key=lambda k: drop_sym[k]),
        "min_after_dropping_an_instrument": min(drop_sym.values()),
        "first_half": round(first, 5), "first_half_n": n1,
        "second_half": round(second, 5), "second_half_n": n2,
        "instrument_half_a": round(sa, 5), "instrument_half_a_n": na,
        "instrument_half_b": round(sb, 5), "instrument_half_b_n": nb,
        "per_year": only_year,
        "years_positive": sum(1 for v in only_year.values() if v > 0),
        "years_measured": len(only_year),
        "survives": (
            min(drop_year.values()) > 0 and min(drop_sym.values()) > 0
            and first > 0 and second > 0 and sa > 0 and sb > 0
        ),
    }

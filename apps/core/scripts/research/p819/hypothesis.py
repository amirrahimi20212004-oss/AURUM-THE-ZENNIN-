"""P819 Phase 3 — six explanations, each with a prediction that can fail.

A hypothesis that explains the edge whichever way the data comes out is
not a hypothesis. So each of the six is reduced to a statement about a
sign or an ordering that could have come out the other way, and the
entry records what would have refuted it as well as what did or did not.

The general tool is a **nested-model comparison**. "Does X contain
information beyond Y" is answered by fitting Y alone, fitting Y and X
together, and asking whether the out-of-sample information coefficient
improved — not by looking at whether X correlates with the outcome,
which it may do entirely through Y. The improvement is then compared
against the improvement the same procedure produces when X is shuffled,
because adding columns to a regression raises in-sample fit by
construction and can raise out-of-sample fit by luck.
"""

from __future__ import annotations

import random

from model import rolling_ic, spearman

# A permutation p-value cannot fall below 1/(draws+1). At eight draws
# the smallest attainable p is 0.111, so a test at that setting can
# never clear a 0.05 threshold however real the effect -- which is how
# the first run of Phase 3 reported a genuine gain in magnitude
# information as refuted. Forty draws is the floor here.
MIN_DRAWS = 40


def incremental_ic(rows, base, extra, target, *, draws: int = MIN_DRAWS,
                   seed: int = 819, **kw) -> dict:
    """Does `extra` add out-of-sample information over `base` alone?

    The control shuffles the extra columns across rows, keeping the base
    columns, the target and the block structure intact. That isolates
    the one thing being asked about: whether the *alignment* of the
    extra columns to the outcome carries anything, as opposed to their
    mere presence widening the model.
    """
    a = rolling_ic(rows, base, target, **kw)
    b = rolling_ic(rows, base + extra, target, **kw)
    if not (a.get("ran") and b.get("ran")):
        return {"ran": False}
    gain = b["ic"] - a["ic"]
    rng = random.Random(seed)
    null = []
    for _ in range(max(draws, MIN_DRAWS)):
        idx = list(range(len(rows)))
        rng.shuffle(idx)
        sh = [{**rows[i], **{n: rows[j].get(n) for n in extra}}
              for i, j in enumerate(idx)]
        c = rolling_ic(sh, base + extra, target, **kw)
        if c.get("ic") is not None:
            null.append(c["ic"] - a["ic"])
    out = {"ran": True, "base_ic": a["ic"], "full_ic": b["ic"],
           "gain": round(gain, 5), "n": b["n"],
           "base_features": len(base), "extra_features": len(extra)}
    if null:
        null.sort()
        k = sum(1 for x in null if x >= gain)
        out["null_gain_p95"] = round(null[int(0.95 * len(null))], 5)
        out["p"] = round((k + 1) / (len(null) + 1), 4)
        out["clears"] = (k + 1) / (len(null) + 1) < 0.05
    return out


def signed_relation(rows, x, y, *, expect: str,
                    min_n: int = 100) -> dict:
    """A rank correlation with its predicted sign declared in advance.

    `expect` is "positive" or "negative" and is fixed by the hypothesis
    before the number is computed, so a result with the wrong sign
    counts against the hypothesis instead of being reinterpreted.
    """
    pairs = [(r[x], r[y]) for r in rows
             if r.get(x) is not None and r.get(y) is not None]
    if len(pairs) < min_n:
        return {"ran": False, "n": len(pairs)}
    rho = spearman([p[0] for p in pairs], [p[1] for p in pairs])
    if rho is None:
        return {"ran": False}
    n = len(pairs)
    # Fisher's z for the standard error; the serial dependence in this
    # panel means it understates, so the block bootstrap in the driver
    # is what the verdict rests on.
    se = 1.0 / (n - 3) ** 0.5
    agrees = (rho > 0) if expect == "positive" else (rho < 0)
    return {"ran": True, "n": n, "rho": round(rho, 5),
            "expected": expect, "sign_agrees": agrees,
            "approx_se": round(se, 5),
            "approx_t": round(rho / se, 2) if se > 0 else None}


def conditional_edge(rows, split_on, outcome, *, bins: int = 4,
                     expect: str = "increasing") -> dict:
    """Is the outcome ordered across bins of the splitting variable?

    Several hypotheses predict not a correlation but an ordering — the
    edge should be larger where the mechanism is more active. This bins
    the splitter and reports the outcome in each bin, plus whether the
    ordering came out as predicted.
    """
    vals = sorted(r[split_on] for r in rows if r.get(split_on) is not None)
    if len(vals) < bins * 100:
        return {"ran": False, "n": len(vals)}
    edges = [vals[int(i * len(vals) / bins)] for i in range(1, bins)]
    groups: dict[int, list[float]] = {}
    for r in rows:
        v, o = r.get(split_on), r.get(outcome)
        if v is None or o is None:
            continue
        b = sum(1 for e in edges if v >= e)
        groups.setdefault(b, []).append(o)
    if len(groups) < bins:
        return {"ran": False}
    means = {b: sum(g) / len(g) for b, g in sorted(groups.items())}
    seq = [means[b] for b in sorted(means)]
    up = all(seq[i] <= seq[i + 1] for i in range(len(seq) - 1))
    down = all(seq[i] >= seq[i + 1] for i in range(len(seq) - 1))
    agrees = up if expect == "increasing" else down
    return {"ran": True, "expected": expect,
            "bin_means": {str(b): round(m, 5) for b, m in means.items()},
            "bin_counts": {str(b): len(g) for b, g in sorted(groups.items())},
            "monotone_increasing": up, "monotone_decreasing": down,
            "ordering_agrees": agrees,
            "top_minus_bottom": round(seq[-1] - seq[0], 5)}


# The six, with the prediction each makes and what would refute it. The
# text is fixed here, in the module, before the driver runs any of them.
HYPOTHESES = {
    "A_institutional_repositioning": {
        "claim": "ORB works because institutions reposition at the open",
        "prediction": "the opening move should CONTINUE rather than "
                      "revert, and continuation should be stronger when "
                      "opening participation is higher",
        "refuted_if": "continuation is absent, or is not stronger when "
                      "opening volume is elevated",
    },
    "B_overnight_inventory": {
        "claim": "ORB works because overnight inventory must rebalance",
        "prediction": "the regular session should move AGAINST the "
                      "overnight move: a negative relation between the "
                      "overnight return and the rest-of-session move",
        "refuted_if": "the relation is positive, which would be "
                      "continuation rather than rebalancing",
    },
    "C_dealer_hedging": {
        "claim": "ORB works because of dealer hedging",
        "prediction": "gamma notional traded at the open should relate to "
                      "the magnitude of the session's subsequent move",
        "refuted_if": "no relation, on the sixty-five sessions of options "
                      "flow that exist",
    },
    "D_liquidity_migration": {
        "claim": "ORB works because of liquidity migration",
        "prediction": "the post-range excursion should be LARGER when the "
                      "opening range leaves reference levels untouched, "
                      "because untouched levels are what price runs to",
        "refuted_if": "excursion is unrelated to, or smaller with, "
                      "untouched levels",
    },
    "E_volatility_clustering": {
        "claim": "ORB works because volatility clusters at the open",
        "prediction": "two things, and the second is the real test: "
                      "opening volatility predicts session volatility, "
                      "AND the ORB edge is larger in high-opening-"
                      "volatility sessions",
        "refuted_if": "volatility clusters but the edge does not "
                      "concentrate in the volatile sessions, which would "
                      "make clustering real and irrelevant",
    },
    "F_opening_volume_information": {
        "claim": "ORB works because opening volume contains information",
        "prediction": "adding volume features to a price-only model "
                      "should raise the out-of-sample information "
                      "coefficient",
        "refuted_if": "the gain is not distinguishable from the gain "
                      "obtained by shuffling the same volume columns",
    },
}

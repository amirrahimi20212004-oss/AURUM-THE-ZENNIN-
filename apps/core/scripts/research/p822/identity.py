"""P822 Q0 — an accounting identity for the edge that closes exactly.

The brief demands no residual. That is a strong constraint and it
rules out the obvious approach: you cannot measure "signal quality"
and "selection quality" on different samples and subtract them,
because the difference of two averages over different rows is not a
decomposition of anything.

So the identity is built as a **telescoping chain of nested
populations**, each one a subset or a re-weighting of the last, and
each term is the difference between two consecutive links measured on
the rows they share. A chain like that closes by construction:

    net(final) = net(base) + sum of the step differences

and the steps are the economic story. Writing it out:

    A  coin-flip baseline   a trade with the same geometry whose
                            DIRECTION is randomised, gross of cost.
                            This is what the structure earns from
                            path shape alone, with no view.

    B  direction            taking the side that actually broke,
                            rather than a coin flip. Gross.

    C  selection            trading only the sessions a causal model
                            ranks highest, rather than all of them.

    D  state                conditioning further on a state that
                            survived P821's geometry control.

    E  spread               the measured half-spread, twice.

    F  stop gap             what a stop order actually pays past its
                            level, measured at one second.

    G  structural           everything the above does not cover and
                            the identity needs to close: the residual
                            is REPORTED rather than absorbed, because
                            a residual that is small is evidence the
                            decomposition is right and one that is
                            large is evidence it is wrong.

The last line is the honesty mechanism. A decomposition with a free
parameter can always be made to close; this one computes the residual
and prints it, and if it is not near zero the chain is wrong.

ONE UNIT, AND IT IS THE TRADE
-----------------------------
Every link's level is mean R **per trade**, and the populations passed
in must be trade-level for that to be true. The first build of this
chain got it wrong in a way worth recording, because the error is the
one this programme keeps making.

The coin-flip link was built by averaging the two forced sides within
each session and then averaging those session numbers equally. But a
session only offers the second side if price came back to the other
edge, so the number of sides is not a property of the session, it is
an OUTCOME of the session. Sessions offering one side average +0.494 R
(price left and never returned); sessions offering two average -0.290 R.
Weighting both equally therefore pays the baseline for trending days,
and the "coin flip" read +0.1298 R at t +47 -- a null with a t of 47.

Pooled per trade the same rule is -0.0043 R, and a flip that commits to
a side before the session and trades it only if touched realises
-0.0034 R at t -1.00. That is what a null looks like. Pass trade-level
rows, one row per fill.
"""

from __future__ import annotations

from math import sqrt

STEPS = ("coin_flip", "direction", "selection", "state",
         "spread", "stop_gap", "residual")

LABELS = {
    "coin_flip": "the structure with a randomised side, gross",
    "direction": "taking the side that actually broke",
    "selection": "trading only the model's top quartile",
    "state": "conditioning on a state that survived the geometry control",
    "spread": "the measured effective spread, crossed twice",
    "stop_gap": "what a stop order pays past its level",
    "residual": "what the chain does not explain",
}


def mean_t(v):
    n = len(v)
    if n < 2:
        return {"n": n, "mean": None, "t": None, "se": None}
    m = sum(v) / n
    sd = sqrt(sum((x - m) ** 2 for x in v) / (n - 1))
    se = sd / sqrt(n)
    return {"n": n, "mean": m, "sd": sd, "se": se,
            "t": (m / se) if se > 0 else None}


def chain(links) -> dict:
    """Turn an ordered list of (name, population, value_key) into steps.

    Each link is a dict with `rows`, `key` and a label. The step value
    is the difference in mean between consecutive links. Because the
    populations differ, each step also records how many rows it kept,
    so a step that looks large because it dropped most of the sample
    is visible as such rather than as an effect.
    """
    out, prev = [], None
    for name, rows, key in links:
        v = [r[key] for r in rows if r.get(key) is not None]
        st = mean_t(v)
        step = (st["mean"] - prev["mean"]) if (prev and st["mean"] is not None
                                               and prev["mean"] is not None) \
            else None
        out.append({"link": name, "level": st["mean"], "t": st["t"],
                    "n": st["n"], "step": step,
                    "kept_share": (st["n"] / prev["n"]) if prev and prev["n"]
                    else 1.0})
        prev = st
    return {"links": out,
            "total": (out[-1]["level"] - out[0]["level"])
            if len(out) > 1 and out[-1]["level"] is not None else None}


def close(gross_level: float, cost_terms: dict, net_observed: float) -> dict:
    """Check that gross minus the named costs equals the observed net.

    The residual is the point of this function. It is the part of the
    gap between a gross outcome and a realised one that the named
    components do not account for, and it is reported in the same
    units as everything else so a reader can see immediately whether
    the decomposition is doing its job.
    """
    named = sum(cost_terms.values())
    implied = gross_level - named
    resid = net_observed - implied
    return {"gross": gross_level, "named_costs": cost_terms,
            "named_total": named, "implied_net": implied,
            "observed_net": net_observed, "residual": resid,
            "residual_share_of_gross": (abs(resid) / abs(gross_level))
            if gross_level else None}


def win_rate_gap(win_rate: float, cost_r: float) -> dict:
    """Where the required-versus-observed win rate gap comes from.

    For a symmetric one-R target against a one-R stop, expected net is
    2p - 1 - c, so breakeven is at p = (1 + c) / 2. The required
    premium over a coin flip is therefore EXACTLY half the cost, which
    means the whole of the required edge is friction and none of it is
    anything else. That is worth stating as an identity rather than
    discovering numerically.
    """
    required = (1.0 + cost_r) / 2.0
    return {
        "observed_win_rate": win_rate,
        "required_win_rate": required,
        "gap": required - win_rate,
        "premium_required_over_coin_flip": required - 0.5,
        "edge_over_coin_flip_observed": win_rate - 0.5,
        "identity": "required = (1 + cost) / 2, so the premium is cost / 2",
        "cost_r": cost_r,
    }

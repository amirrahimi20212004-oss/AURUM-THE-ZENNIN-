"""P820 Phase 6 — parameters as latent variables, learned walk-forward.

Nine milestones have searched for fixed opening-range parameters and
every one of them found a different best cell. The brief's instruction
is to stop doing that and treat the parameters as something the system
learns, so this is a contextual bandit over the parameter grid with a
hard rule: **an arm's reward is only ever observed on blocks that have
already happened.**

Two learners, because they fail differently and the gap between them
is diagnostic.

**Thompson sampling** keeps a Normal-Inverse-Gamma posterior per arm
and pulls the arm with the highest sampled mean. It explores in
proportion to its uncertainty, so an arm with few observations keeps
being tried. If the parameter surface is stable, Thompson converges on
one cell and stays.

**A sliding-window argmax** keeps no posterior and simply plays last
window's best arm. It is the naive adaptive strategy the programme has
implicitly assumed, and it is included because P818 found that
adaptive lost to static -- if a learner cannot beat "always play one
fixed arm", that is the finding, and it needs a baseline that is bad
in a specific identifiable way rather than a strawman.

The reward is **signal-to-friction**, not gross R. P820's Phase 3
showed that the stop width moves gross and cost together, so a learner
rewarded on gross will walk straight to the tightest stop and the
largest cost. Rewarding the ratio is what makes the search answer the
question the brief actually asks.
"""

from __future__ import annotations

import random
from math import sqrt


class Arm:
    """A Normal posterior over one parameter cell's mean reward.

    Conjugate Normal-Inverse-Gamma with a weak prior: the mean starts
    at zero with one pseudo-observation, so an arm that has never been
    played is drawn from a wide distribution and gets explored rather
    than written off.
    """

    __slots__ = ("key", "m2", "mean", "n")

    def __init__(self, key):
        self.key = key
        self.n = 0
        self.mean = 0.0
        self.m2 = 0.0

    def update(self, x: float):
        self.n += 1
        d = x - self.mean
        self.mean += d / self.n
        self.m2 += d * (x - self.mean)

    @property
    def sd(self) -> float:
        return sqrt(self.m2 / (self.n - 1)) if self.n > 1 else 1.0

    def sample(self, rng) -> float:
        """A draw from the posterior over this arm's mean."""
        if self.n == 0:
            return rng.gauss(0.0, 1.0)
        se = self.sd / sqrt(self.n)
        return rng.gauss(self.mean, max(se, 1e-9))


def thompson(blocks, keys, *, seed: int = 820) -> dict:
    """Play one arm per block, learning only from blocks already seen.

    `blocks` is a list of {arm_key: reward} -- the reward every arm
    WOULD have returned in that block. The learner may only read the
    entry for the arm it chose, which is what makes this a bandit
    rather than a hindsight sweep; the full row is passed in so the
    regret against the best-in-hindsight arm can be reported.
    """
    rng = random.Random(seed)
    arms = {k: Arm(k) for k in keys}
    played, earned, best_possible = [], [], []
    for blk in blocks:
        avail = [k for k in keys if blk.get(k) is not None]
        if not avail:
            continue
        pick = max(avail, key=lambda k: arms[k].sample(rng))
        played.append(pick)
        earned.append(blk[pick])
        best_possible.append(max(blk[k] for k in avail))
        arms[pick].update(blk[pick])
    return _summarise(played, earned, best_possible, arms)


def _recent_mean(recent, k) -> float:
    v = [h[k] for h in recent if h.get(k) is not None]
    return sum(v) / len(v) if v else -9e9


def window_argmax(blocks, keys, *, window: int = 3) -> dict:
    """Play whatever was best over the last `window` blocks."""
    hist: list[dict] = []
    played, earned, best_possible = [], [], []
    for blk in blocks:
        avail = [k for k in keys if blk.get(k) is not None]
        if not avail:
            continue
        if not hist:
            pick = avail[0]
        else:
            recent = hist[-window:]
            pick = max(avail, key=lambda k: _recent_mean(recent, k))
        played.append(pick)
        earned.append(blk[pick])
        best_possible.append(max(blk[k] for k in avail))
        hist.append(blk)
    return _summarise(played, earned, best_possible, None)


def static_best(blocks, keys) -> dict:
    """The single arm with the best average across every block.

    This is in-sample by construction and is the number the learners
    have to be compared against honestly: it is what a researcher would
    have picked knowing the whole history, so a learner that merely
    matches it has not demonstrated adaptivity.
    """
    tot = {}
    for k in keys:
        v = [b[k] for b in blocks if b.get(k) is not None]
        if v:
            tot[k] = sum(v) / len(v)
    if not tot:
        return {"ran": False}
    k = max(tot, key=lambda x: tot[x])
    return {"ran": True, "arm": k, "mean_reward": tot[k],
            "n_arms": len(tot)}


def _summarise(played, earned, best_possible, arms) -> dict:
    if not earned:
        return {"ran": False}
    n = len(earned)
    mean = sum(earned) / n
    regret = sum(b - e for b, e in zip(best_possible, earned, strict=True)) / n
    switches = sum(1 for i in range(1, len(played)) if played[i] != played[i-1])
    counts: dict = {}
    for k in played:
        counts[k] = counts.get(k, 0) + 1
    top = max(counts, key=lambda k: counts[k])
    return {
        "ran": True, "blocks": n, "mean_reward": mean,
        "mean_regret_vs_hindsight": regret,
        "switches": switches, "switch_rate": switches / max(n - 1, 1),
        "modal_arm": top, "modal_share": counts[top] / n,
        "distinct_arms_played": len(counts),
        "posterior": ({k: {"n": a.n, "mean": a.mean, "sd": a.sd}
                       for k, a in arms.items() if a.n}
                      if arms else None),
    }


def stability(blocks, keys) -> dict:
    """How much the best arm moves between blocks.

    This is the question underneath Phase 6. If the best cell is the
    same every block, a learner is unnecessary and a constant will do.
    If it is different every block, a learner cannot help either,
    because by the time an arm is identified it has stopped being best.
    Only the middle case justifies adaptation, and it is rare.
    """
    best = []
    for blk in blocks:
        avail = [k for k in keys if blk.get(k) is not None]
        if avail:
            best.append(max(avail, key=lambda k: blk[k]))
    if not best:
        return {"ran": False}
    counts: dict = {}
    for k in best:
        counts[k] = counts.get(k, 0) + 1
    repeats = sum(1 for i in range(1, len(best)) if best[i] == best[i - 1])
    return {"ran": True, "blocks": len(best),
            "distinct_winners": len(counts),
            "modal_winner": max(counts, key=lambda k: counts[k]),
            "modal_share": max(counts.values()) / len(best),
            "consecutive_repeat_rate": repeats / max(len(best) - 1, 1)}

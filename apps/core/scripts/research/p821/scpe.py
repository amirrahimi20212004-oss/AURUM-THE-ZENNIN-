"""P821 — the State-Conditioned Probability Engine.

Named `scpe` rather than `engine` because P818 already has an
`engine` module and every research driver puts several of these
directories on `sys.path`; a second `engine.py` shadows the first
depending on insertion order, which is how P819 lost a run to a
duplicated `conditional`. This one shadowed P818's and broke the
skill test before being renamed.

Not a signal. A forecast of the whole cascade, re-issued at each clock
time, with a size attached and every number carrying the calibration
that earned it.

The engine holds, per clock and per node, a ridge score model and an
isotonic recalibrator fitted strictly on earlier blocks. At forecast
time it walks the cascade, multiplies the conditional probabilities
into cumulative ones, prices the trade with P820's measured friction,
and converts the result into one of five sizes.

**Sizing is a function of expected net R and of how much the engine
should be believed, not of probability alone.** A node forecast with a
Brier skill score at or below zero is not better than the base rate,
and the engine is required to fall back to the base rate when that is
true rather than to act on an ordering it cannot calibrate. That rule
is what stops the whole structure from being an elaborate way of
trading noise, and it is checked at forecast time, not at build time.

**The payoff is P820's structure, fixed.** One leg, a stop at one and
a half opening-range widths, a one-R target, flat at the close. P821
is forbidden from searching for parameters and the parameter was
already chosen on evidence: the stop width is where signal-to-friction
peaks, because it sets the risk and the cost together.
"""

from __future__ import annotations

from math import sqrt

from calibrate import Isotonic, reliability
from tree import NODES, PARENT

ACTIONS = ("NO TRADE", "REDUCED SIZE", "NORMAL SIZE", "INCREASED SIZE",
           "MAXIMUM ALLOWED SIZE")

# Expected net R per unit risk at which each size begins. The ladder is
# in units of R rather than probability because a probability means
# different things at different costs, and the account is judged in R.
SIZE_THRESHOLDS = (0.0, 0.01, 0.03, 0.06)

MIN_SKILL = 0.0      # a node below this is replaced by its base rate


class Node:
    """One cascade node at one clock: a score model and its calibration."""

    __slots__ = ("base_rate", "beta", "iso", "names", "skill", "stats")

    def __init__(self, names):
        self.names = list(names)
        self.beta = None
        self.iso = Isotonic()
        self.base_rate = None
        self.skill = None
        self.stats: dict = {}

    def usable(self) -> bool:
        """Whether this node's model beats always predicting the base rate."""
        return (self.beta is not None and self.skill is not None
                and self.skill > MIN_SKILL)

    def probability(self, x) -> float:
        """Calibrated P, or the base rate when the model has no skill."""
        if not self.usable():
            return self.base_rate if self.base_rate is not None else 0.5
        s = sum(b * v for b, v in zip(self.beta, x, strict=True))
        p = self.iso(s)
        return min(max(p, 1e-4), 1 - 1e-4)


class SCPE:
    """The engine. One instance holds every clock and every node."""

    def __init__(self, clocks, nodes=NODES):
        self.clocks = list(clocks)
        self.nodes = list(nodes)
        self.cells: dict = {}
        self.excursion: dict = {}
        self.cost_model = None

    def put(self, clock: str, node: str, cell: Node):
        self.cells[(clock, node)] = cell

    # -- forecasting ----------------------------------------------------

    def cascade(self, clock: str, x) -> dict:
        """Conditional and cumulative probabilities for every node."""
        out, cum = {}, 1.0
        for n in self.nodes:
            cell = self.cells.get((clock, n))
            if cell is None:
                out[n] = {"p": None, "cumulative": None, "skill": None}
                continue
            p = cell.probability(x)
            cum *= p
            out[n] = {"p": p, "cumulative": cum, "parent": PARENT[n],
                      "skill": cell.skill, "base_rate": cell.base_rate,
                      "from_model": cell.usable()}
        return out

    def forecast(self, clock: str, x, *, burden: float, spread_bp: float,
                 gap_r: float, break_up_share: float = 0.5) -> dict:
        """The full tree plus the derived quantities and an action.

        `burden` is the session's own price over its stop width over
        1e4 -- the R lost per basis point -- so the cost is specific to
        the instrument and the day rather than a panel average.
        """
        c = self.cascade(clock, x)
        p_break = c["break"]["p"]
        p_1r = c["r10"]["cumulative"]
        p_2r = c["r20"]["cumulative"]
        p_3r = c["r30"]["cumulative"]

        cost = 2.0 * spread_bp * burden + gap_r

        # Expected R under the fixed structure, conditional on a trade.
        # Reaching 1R is a win of one; not reaching it is the stop.
        p_win = (p_1r / p_break) if (p_break and p_break > 0) else None
        exp_r = (p_win - (1 - p_win)) if p_win is not None else None
        exp_net = (exp_r - cost) if exp_r is not None else None
        # Per calendar session rather than per trade: a day with no
        # break costs nothing and earns nothing.
        exp_session = (p_break * exp_net) if exp_net is not None else None

        ex = {}
        for k, cell in self.excursion.items():
            if cell.get("beta") is not None:
                ex[k] = sum(b * v for b, v in zip(cell["beta"], x,
                                                  strict=True)) \
                    + cell.get("intercept", 0.0)

        usable = [n for n in self.nodes
                  if (self.cells.get((clock, n)) or Node([])).usable()]
        action, size = self._size(exp_net, len(usable))

        return {
            "clock": clock,
            "tree": c,
            "p_break": p_break,
            "p_break_up": (p_break * break_up_share) if p_break else None,
            "p_break_down": (p_break * (1 - break_up_share))
            if p_break else None,
            "p_no_break": (1 - p_break) if p_break is not None else None,
            "p_continuation_given_break": p_win,
            "p_failure_given_break": (1 - p_win) if p_win is not None
            else None,
            "p_half_r": c["r05"]["cumulative"],
            "p_1r": p_1r, "p_2r": p_2r, "p_3r": p_3r,
            "expected_cost_r": cost,
            "expected_r_per_trade": exp_r,
            "expected_net_r_per_trade": exp_net,
            "expected_net_r_per_session": exp_session,
            "expected_excursion": ex,
            "nodes_with_skill": usable,
            "nodes_falling_back_to_base_rate":
                [n for n in self.nodes if n not in usable],
            "action": action, "size_multiple": size,
        }

    @staticmethod
    def _size(exp_net, n_usable: int) -> tuple[str, float]:
        """Five sizes, and a hard floor when nothing has skill.

        If not one node beats its base rate the engine has no opinion,
        and an engine with no opinion must say so rather than trade the
        base rate with confidence.
        """
        if exp_net is None or n_usable == 0:
            return "NO TRADE", 0.0
        lo, a, b, c = SIZE_THRESHOLDS
        if exp_net <= lo:
            return "NO TRADE", 0.0
        if exp_net < a:
            return "REDUCED SIZE", 0.5
        if exp_net < b:
            return "NORMAL SIZE", 1.0
        if exp_net < c:
            return "INCREASED SIZE", 1.5
        return "MAXIMUM ALLOWED SIZE", 2.0


def fit_node(rows, names, target, *, train: int, step: int,
             standardise, ridge, predict) -> tuple[Node, dict]:
    """Fit one cell on a rolling origin and measure whether it has skill.

    The skill figure is out of sample and is the gate the engine reads
    at forecast time, so it is computed here rather than asserted.
    """
    rs = sorted([r for r in rows if r.get(target) is not None],
                key=lambda r: r["_day"])
    if len(rs) < train + 2 * step:
        return Node(names), {"ran": False, "n": len(rs)}
    X, _st = standardise(rs, names, ref=rs[:train])
    y = [r[target] for r in rs]
    preds, actual, prev = [], [], None
    for s in range(train, len(rs) - 1, step):
        beta = ridge(X[:s], y[:s], 10.0)
        if beta is None:
            continue
        blk = [(predict(X[i], beta), y[i])
               for i in range(s, min(s + step, len(rs)))]
        if prev is not None:
            iso = Isotonic().fit([p for p, _a in prev],
                                 [a for _p, a in prev])
            preds += [iso(p) for p, _a in blk]
            actual += [a for _p, a in blk]
        prev = blk
    if len(preds) < 1000:
        return Node(names), {"ran": False, "n": len(preds)}
    rel = reliability(preds, actual, bins=10)
    cell = Node(names)
    cell.beta = ridge(X, y, 10.0)
    cell.iso = Isotonic().fit([p for p, _a in prev], [a for _p, a in prev])
    cell.base_rate = sum(y) / len(y)
    cell.skill = rel.get("brier_skill_score")
    cell.stats = {k: v for k, v in rel.items() if k != "bins"}
    return cell, {"ran": True, "n": len(preds), "reliability": rel}


def expected_value_curve(preds, realised, *, bins: int = 10) -> list:
    """Realised net R by forecast decile — the engine's own honesty check.

    If the engine is worth anything, sorting sessions by its forecast
    sorts them by what actually happened. This is the table a reader
    should look at before any of the probabilities.
    """
    ps = sorted((p, r) for p, r in zip(preds, realised, strict=True)
                if p is not None and r is not None)
    if len(ps) < bins * 30:
        return []
    n = len(ps)
    out = []
    for b in range(bins):
        g = ps[b * n // bins:(b + 1) * n // bins]
        if not g:
            continue
        rs = [r for _p, r in g]
        m = sum(rs) / len(rs)
        sd = sqrt(sum((x - m) ** 2 for x in rs) / (len(rs) - 1)) \
            if len(rs) > 1 else 0.0
        out.append({"decile": b, "n": len(g),
                    "forecast": sum(p for p, _r in g) / len(g),
                    "realised_net_r": m,
                    "t": m / (sd / sqrt(len(rs))) if sd > 0 else None})
    return out

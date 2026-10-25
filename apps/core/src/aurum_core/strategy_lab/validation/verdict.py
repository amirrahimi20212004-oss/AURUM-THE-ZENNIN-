"""Pre-registered evidence rules: experiment results -> research status.

Written down *before* any real result exists, so no threshold can be
tuned to a result. Every number is an UNVALIDATED research default in
the docs/84 parameter register; changing one is a versioned event
(`VERDICT_RULES_VERSION`), and results record the version they were
judged under.

Stages:

* **development** — exploration. Can only produce FAILED, INCONCLUSIVE
  or *eligible for validation*. Never PROMISING on its own (one window
  is not evidence, BARAR-ZENIN P-04).
* **validation** — one pre-selected candidate per (family, instrument),
  evaluated once on a disjoint window. Can produce PROMISING.
* **holdout** — only after a named human unlocks it. Can produce
  VALIDATED. The research loop never reaches this stage on its own.
"""

from __future__ import annotations

from dataclasses import dataclass, field

VERDICT_RULES_VERSION = "verdict-rules-v1"

MIN_TRADES_DEV = 30
MIN_TRADES_VALIDATION = 20
MIN_TRADES_HOLDOUT = 20
MIN_ECONOMIC_EDGE_R = 0.05
"""Net expectancy below 0.05R per trade is treated as economically
insignificant even if statistically positive: it is inside the error of
the cost assumptions themselves."""
ALPHA = 0.05
FDR_Q = 0.10
MIN_CONTROLS = 39
"""With K matched random-entry controls the smallest attainable
permutation p-value is 1/(K+1); 39 controls give 0.025 < ALPHA."""
STRESS_COST_MULTIPLIER = 1.5
MAX_AMBIGUOUS_SHARE = 0.25
"""Above this share of ambiguous trades, the conservative/optimistic gap
is the result; the bar data cannot support a verdict either way."""


@dataclass(frozen=True, slots=True)
class Evidence:
    stage: str
    n_trades: int
    net_r: float | None
    """Conservative net expectancy at the base cost (multiplier 1)."""
    stress_net_r: float | None
    """Net expectancy at STRESS_COST_MULTIPLIER."""
    gross_r: float | None
    bootstrap_p: float | None
    ci_low: float | None
    control_p: float | None
    """Permutation p-value against matched random-entry controls."""
    adjusted_q: float | None = None
    """BH q-value across every trial counted for the family."""
    ambiguous_share: float | None = None
    frictionless: bool = False
    year_concentration: float | None = None
    """Largest single-year share of total positive R (1.0 = all from one
    year). None when trades span fewer than two calendar years."""
    n_controls: int = 0


@dataclass(slots=True)
class Verdict:
    status: str
    eligible_for_next_stage: bool
    reasons: list[str] = field(default_factory=list)
    rules_version: str = VERDICT_RULES_VERSION
    diagnosis: list[str] = field(default_factory=list)


def judge(e: Evidence) -> Verdict:
    reasons: list[str] = []
    diag: list[str] = []
    if e.frictionless:
        return Verdict(
            "INCONCLUSIVE", False, ["frictionless run: diagnostic only (DOC-11 §5)"]
        )
    minimum = {
        "development": MIN_TRADES_DEV,
        "validation": MIN_TRADES_VALIDATION,
        "holdout": MIN_TRADES_HOLDOUT,
    }[e.stage]
    if e.n_trades < minimum or e.net_r is None:
        return Verdict(
            "INCONCLUSIVE",
            False,
            [f"{e.n_trades} trades < {minimum} required"],
            diagnosis=["insufficient_sample"],
        )
    if e.ambiguous_share is not None and e.ambiguous_share > MAX_AMBIGUOUS_SHARE:
        return Verdict(
            "INCONCLUSIVE",
            False,
            [
                f"{e.ambiguous_share:.0%} of trades ambiguous intrabar (> {MAX_AMBIGUOUS_SHARE:.0%})"
            ],
            diagnosis=["intrabar_ambiguity"],
        )
    if e.gross_r is not None and e.gross_r > 0 >= e.net_r:
        diag.append("cost_sensitive")
    if e.net_r <= 0:
        reasons.append(f"net expectancy {e.net_r:+.3f}R <= 0 after costs")
        return Verdict("FAILED", False, reasons, diagnosis=diag or ["no_edge"])
    if e.net_r < MIN_ECONOMIC_EDGE_R:
        reasons.append(
            f"net {e.net_r:+.3f}R below economic floor {MIN_ECONOMIC_EDGE_R}R"
        )
        diag.append("economically_insignificant")
    if e.stress_net_r is not None and e.stress_net_r <= 0:
        reasons.append(
            f"edge disappears at {STRESS_COST_MULTIPLIER}x costs ({e.stress_net_r:+.3f}R)"
        )
        diag.append("cost_sensitive")
    if e.bootstrap_p is None or e.bootstrap_p >= ALPHA:
        reasons.append(f"block-bootstrap p={e.bootstrap_p} >= {ALPHA}")
    if e.n_controls < MIN_CONTROLS:
        reasons.append(
            f"only {e.n_controls} random-entry controls; {MIN_CONTROLS} needed to test at {ALPHA}"
        )
        diag.append("insufficient_controls")
    elif e.control_p is None or e.control_p >= ALPHA:
        reasons.append(f"does not beat matched random entries (p={e.control_p})")
        diag.append("not_better_than_random")
    if e.adjusted_q is not None and e.adjusted_q >= FDR_Q:
        reasons.append(f"multiple-testing q={e.adjusted_q:.3f} >= {FDR_Q}")
        diag.append("multiple_testing")
    if e.year_concentration is not None and e.year_concentration > 0.6:
        reasons.append(f"{e.year_concentration:.0%} of positive R from one year")
        diag.append("structural_instability")
    passed = not reasons
    if e.stage == "development":
        return Verdict(
            "INCONCLUSIVE",
            passed,
            reasons
            or [
                "development evidence clears every pre-registered rule; validation pending"
            ],
            diagnosis=diag,
        )
    if e.stage == "validation":
        if passed:
            return Verdict(
                "PROMISING",
                True,
                ["replicated on a disjoint validation window"],
                diagnosis=diag,
            )
        # Positive but not convincing out of sample.
        return Verdict("INCONCLUSIVE", False, reasons, diagnosis=diag)
    if passed:
        return Verdict(
            "VALIDATED",
            False,
            ["holdout passed every pre-registered rule"],
            diagnosis=diag,
        )
    return Verdict(
        "FAILED", False, ["holdout did not confirm", *reasons], diagnosis=diag
    )

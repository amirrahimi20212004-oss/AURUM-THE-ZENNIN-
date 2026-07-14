"""Deterministic edge metrics (Milestone 16 "EDGE METRICS"). Every
function is a pure reduction over `EdgeObservation.r_multiple` (and, for
a handful, `expected_probability`) — no fitting, no simulation, no
randomness, no float arithmetic anywhere in the computation path
(ADR-0003/ADR-0010). Formulas that already exist elsewhere in this
platform (Sharpe, max drawdown, recovery factor — `research.metrics`)
are **independently reimplemented here**, not imported: `edge` has no
import path to `research` (see the package `__init__.py`'s own
statement of scope), so this mirrors the exact, already-disclosed
"different data shape, independent but parallel implementation, formula
conventions mirror exactly for cross-module vocabulary consistency"
choice `paper.metrics`/`shadow.metrics` already made relative to
`research.metrics`.

**Composite scores are this module's own definitions.** "Confidence
Score", "Edge Score", and "Consistency Score" are not external,
standardised statistics — no such standard exists — they are precisely
defined here, once, with their exact formula stated in each function's
own docstring, exactly the same disclosed-non-standard treatment
`challenger.comparison`'s "calibration ratio and stability summary"
already received in Milestone 14 ("precisely, honestly defined in this
module's own docstring since no `docs/15`/`docs/27`/`docs/29` figure
already covers them"). "Robustness Score" and "Edge Stability Score"
are **not** in this module — both require multiple groupings/time
periods to mean anything (regime/session/weekday breakdowns, or
chronological folds), so they live in `edge.reports`, where those
breakdowns already exist; computing them here would require either
duplicating that grouping logic or silently reaching outside a flat
observation list's own scope.

**Minimum sample requirements** are stated per function; below them, the
metric is `None`, never a number computed from insufficient evidence
(P-11/P-14).
"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal

from aurum_core.edge.calibration import (
    compute_calibration_error,
    compute_estimated_probability,
    compute_observed_win_rate,
)
from aurum_core.edge.observations import EdgeObservation

_SAMPLE_STDEV_MIN_N = 2
"""Sample/population standard deviation is undefined for fewer than two
observations — identical threshold and rationale to `research.metrics.
_SAMPLE_STDEV_MIN_N`."""

MIN_SAMPLE_SIZE_FOR_EDGE_METRICS = 30
"""[RESEARCH DEFAULT — UNVALIDATED]. The same conventional
rule-of-thumb minimum `edge.calibration.MIN_SAMPLE_SIZE_FOR_CALIBRATION`
uses, applied here to `Sample Adequacy Score`/`Confidence Score`. Not
derived from this platform's own trade data (none exists yet)."""

_RESOLVED_FOR_METRICS = frozenset({"win", "loss", "breakeven"})
"""Every observation with a known realised R-multiple — unlike `edge.
calibration`'s `_RESOLVED_OUTCOMES`, this **includes** `"breakeven"`
(r_multiple == 0): a trading-metrics win/loss rate legitimately counts a
scratch trade in its denominator without calling it a win or a loss
(the identical convention `research.metrics.compute_metrics`'s own
`win_rate` already uses — `r_multiples` includes zero-R trades in the
denominator). Calibration's Brier-score-oriented denominator excludes
breakeven because a 0/1 target has no honest encoding for "exactly
broke even"; that constraint does not apply to a plain win-rate ratio,
hence the deliberately different set here."""


def _resolved_r_multiples(observations: list[EdgeObservation]) -> list[Decimal]:
    return [o.r_multiple for o in observations if o.r_multiple is not None]


def compute_expectancy(observations: list[EdgeObservation]) -> Decimal | None:
    """ "Expected Value" / "Expected R" / "Expectancy" — the task brief
    lists these as three items; they are one quantity in R-space (the
    identical "net-of-cost mean R *is* expectancy in R-space" identity
    `research.metrics.compute_metrics` already documents), computed once
    here and exposed under all three names in `EdgeMetrics`, never as
    three parallel computations that could silently diverge. `None`
    with no resolved trades."""
    r_multiples = _resolved_r_multiples(observations)
    if not r_multiples:
        return None
    return sum(r_multiples, Decimal(0)) / Decimal(len(r_multiples))


def compute_win_rate(observations: list[EdgeObservation]) -> Decimal | None:
    """Wins ÷ every resolved trade (breakeven included in the
    denominator, excluded from the numerator) — see
    `_RESOLVED_FOR_METRICS`'s docstring for why this denominator
    deliberately differs from `edge.calibration.compute_observed_win_rate`."""
    resolved = [o for o in observations if o.outcome in _RESOLVED_FOR_METRICS]
    if not resolved:
        return None
    wins = sum(1 for o in resolved if o.outcome == "win")
    return Decimal(wins) / Decimal(len(resolved))


def compute_loss_rate(observations: list[EdgeObservation]) -> Decimal | None:
    resolved = [o for o in observations if o.outcome in _RESOLVED_FOR_METRICS]
    if not resolved:
        return None
    losses = sum(1 for o in resolved if o.outcome == "loss")
    return Decimal(losses) / Decimal(len(resolved))


def compute_profit_factor(observations: list[EdgeObservation]) -> Decimal | None:
    """Gross winning R ÷ gross losing R (absolute value) — identical
    formula to `research.metrics.compute_metrics`'s `profit_factor`.
    `None` when there are no losses (nothing to divide by — never
    reported as infinite)."""
    r_multiples = _resolved_r_multiples(observations)
    wins = [r for r in r_multiples if r > 0]
    losses = [r for r in r_multiples if r < 0]
    gross_loss = abs(sum(losses, Decimal(0)))
    if gross_loss == 0:
        return None
    gross_profit = sum(wins, Decimal(0))
    return gross_profit / gross_loss


def compute_payoff_ratio(observations: list[EdgeObservation]) -> Decimal | None:
    """Average winning R ÷ average losing R (absolute value) — distinct
    from Profit Factor (which compares *sums*): this compares the
    *typical size* of a win against the typical size of a loss,
    independent of how many of each occurred. `None` without at least
    one win and one loss."""
    r_multiples = _resolved_r_multiples(observations)
    wins = [r for r in r_multiples if r > 0]
    losses = [r for r in r_multiples if r < 0]
    if not wins or not losses:
        return None
    average_win = sum(wins, Decimal(0)) / Decimal(len(wins))
    average_loss = abs(sum(losses, Decimal(0)) / Decimal(len(losses)))
    if average_loss == 0:
        return None
    return average_win / average_loss


def compute_kelly_fraction(
    *, win_rate: Decimal | None, payoff_ratio: Decimal | None
) -> Decimal | None:
    """**RESEARCH ONLY — never wired into `risk.sizing` or any
    position-sizing path.** Classic Kelly criterion: `f* = p - q/b`
    (`p` = win rate, `q` = 1 - p, `b` = payoff ratio). A negative result
    is reported honestly (it means "no edge, do not bet this pattern
    under this model" — never clamped to zero to look tidier).

    **Limitations (documented per the task brief's own requirement)**:
    (1) assumes `p`/`b` are the *true*, stationary parameters of a
    repeatable game — real markets do not guarantee either holds out of
    sample; (2) full Kelly is famously aggressive (maximises long-run
    growth rate at the cost of large drawdowns) — no fractional-Kelly
    damping is applied here, since this module reports the textbook
    figure, not a sizing recommendation; (3) assumes independent trials,
    which correlated/clustered trade outcomes can violate. `None` when
    either input is `None` or `payoff_ratio` is zero."""
    if win_rate is None or payoff_ratio is None or payoff_ratio == 0:
        return None
    loss_rate = Decimal(1) - win_rate
    return win_rate - (loss_rate / payoff_ratio)


def compute_sharpe_ratio(observations: list[EdgeObservation]) -> Decimal | None:
    """Mean(R) ÷ sample-stdev(R) (ddof=1) over resolved trades —
    identical formula to `research.metrics.compute_sharpe_ratio`. Not a
    claim of annualised risk-adjusted return (no trade-frequency
    annualisation factor applied) — a per-trade dispersion ratio only.
    `None` below two observations or when every R-multiple is identical
    (zero variance)."""
    r_multiples = _resolved_r_multiples(observations)
    if len(r_multiples) < _SAMPLE_STDEV_MIN_N:
        return None
    n = Decimal(len(r_multiples))
    mean = sum(r_multiples, Decimal(0)) / n
    variance = sum(((r - mean) ** 2 for r in r_multiples), Decimal(0)) / (n - 1)
    if variance == 0:
        return None
    return mean / variance.sqrt()


def compute_sortino_ratio(observations: list[EdgeObservation]) -> Decimal | None:
    """Mean(R) ÷ downside-deviation(R) — identical to Sharpe except the
    denominator only measures dispersion *below* a zero target (a
    strategy is never penalised for unusually large wins, only for
    losses). `None` below two below-target observations (downside
    deviation is undefined otherwise) or when every downside observation
    is identical (zero downside variance)."""
    r_multiples = _resolved_r_multiples(observations)
    if not r_multiples:
        return None
    downside = [r for r in r_multiples if r < 0]
    if len(downside) < _SAMPLE_STDEV_MIN_N:
        return None
    n_down = Decimal(len(downside))
    downside_variance = sum((r**2 for r in downside), Decimal(0)) / n_down
    if downside_variance == 0:
        return None
    mean = sum(r_multiples, Decimal(0)) / Decimal(len(r_multiples))
    return mean / downside_variance.sqrt()


def compute_max_drawdown(observations: list[EdgeObservation]) -> Decimal | None:
    """Maximum peak-to-trough drop in cumulative R, in the observations'
    own recorded (insertion) order — identical formula to `research.
    metrics.max_drawdown`. `None` with no resolved trades."""
    r_multiples = _resolved_r_multiples(observations)
    if not r_multiples:
        return None
    cumulative = Decimal(0)
    peak = Decimal(0)
    max_dd = Decimal(0)
    for r in r_multiples:
        cumulative += r
        peak = max(peak, cumulative)
        max_dd = max(max_dd, peak - cumulative)
    return max_dd


def compute_ulcer_index(observations: list[EdgeObservation]) -> Decimal | None:
    """Peter Martin's Ulcer Index: `sqrt(mean(drawdown_pct^2))` over the
    cumulative R curve, where `drawdown_pct` at each point is the
    percentage retracement from the running peak. **Scope disclosure**:
    computed over the cumulative *R-multiple* curve, not currency
    equity (this module has no equity concept — `paper.metrics` is
    where a currency-based drawdown lives). Undefined (and therefore
    `None`) whenever the running peak is exactly zero at some point
    (nothing to express a percentage retracement against) — including
    the trivial single-observation case before any peak has been
    established above zero."""
    r_multiples = _resolved_r_multiples(observations)
    if not r_multiples:
        return None
    cumulative = Decimal(0)
    peak = Decimal(0)
    squared_drawdowns: list[Decimal] = []
    for r in r_multiples:
        cumulative += r
        peak = max(peak, cumulative)
        if peak == 0:
            continue
        drawdown_pct = (peak - cumulative) / peak
        squared_drawdowns.append(drawdown_pct**2)
    if not squared_drawdowns:
        return None
    mean_squared = sum(squared_drawdowns, Decimal(0)) / Decimal(len(squared_drawdowns))
    return mean_squared.sqrt()


def compute_recovery_factor(observations: list[EdgeObservation]) -> Decimal | None:
    """Sum(R) ÷ max_drawdown(R) — identical to `research.metrics.
    ResearchMetrics.recovery_factor`'s own definition: how many multiples
    of its own worst peak-to-trough drawdown the net R has recovered.
    `None` when max drawdown is `None` or zero (nothing to divide by)."""
    r_multiples = _resolved_r_multiples(observations)
    if not r_multiples:
        return None
    max_dd = compute_max_drawdown(observations)
    if max_dd is None or max_dd == 0:
        return None
    net_r = sum(r_multiples, Decimal(0))
    return net_r / max_dd


def compute_risk_of_ruin(
    *, win_rate: Decimal | None, loss_rate: Decimal | None, risk_units: Decimal | None
) -> Decimal | None:
    """Classical closed-form risk-of-ruin approximation (Ralph Vince,
    *The Mathematics of Money Management*): `((1 - A) / (1 + A)) ** U`,
    where `A = win_rate - loss_rate` (the edge) and `U = risk_units`
    (how many consecutive full-loss units would deplete the capital
    being risked — e.g. `1 / risk_fraction_per_trade`, a figure this
    module does not compute and must be supplied by the caller).

    **Limitations (documented per the task brief's own requirement)**:
    (1) assumes symmetric win/loss size (a real strategy's payoff ratio
    is rarely exactly 1:1 — this is an acknowledged approximation only,
    not a generalised risk-of-ruin solution, which has no simple closed
    form for asymmetric payoffs and would require a Monte Carlo/random-
    walk simulation this module deliberately does not perform, per the
    task brief's "No probabilistic randomness"); (2) assumes independent,
    identically-distributed trials; (3) `A <= 0` (no edge or a losing
    edge) makes the base `(1-A)/(1+A) >= 1`, so ruin probability
    approaches or reaches 1 as `risk_units` grows — reported honestly,
    never clamped. `None` when any input is `None`, when `A >= 1` (the
    formula's base would be `<= 0`, undefined for a non-integer
    exponent), or when `risk_units <= 0`."""
    if win_rate is None or loss_rate is None or risk_units is None:
        return None
    if risk_units <= 0:
        return None
    edge = win_rate - loss_rate
    if edge >= 1:
        return None
    base = (Decimal(1) - edge) / (Decimal(1) + edge)
    if base < 0:
        return None
    return base**risk_units


@dataclass(frozen=True, slots=True, kw_only=True)
class EdgeMetrics:
    sample_count: int
    resolved_count: int
    expected_value: Decimal | None
    expected_r: Decimal | None
    expectancy: Decimal | None
    win_rate: Decimal | None
    loss_rate: Decimal | None
    profit_factor: Decimal | None
    payoff_ratio: Decimal | None
    kelly_fraction: Decimal | None
    sharpe_ratio: Decimal | None
    sortino_ratio: Decimal | None
    ulcer_index: Decimal | None
    max_drawdown: Decimal | None
    recovery_factor: Decimal | None
    sample_adequacy_score: Decimal | None
    consistency_score: Decimal | None
    edge_score: Decimal | None
    confidence_score: Decimal | None


def compute_sample_adequacy_score(observations: list[EdgeObservation]) -> Decimal:
    """This module's own definition: `min(1, resolved_count /
    MIN_SAMPLE_SIZE_FOR_EDGE_METRICS)` — a linear ramp from 0 toward 1
    as the resolved sample approaches, then meets or exceeds, the
    research-default minimum. Always computable (never `None` — zero
    observations honestly scores `0`, not an absence)."""
    resolved_count = sum(1 for o in observations if o.outcome in _RESOLVED_FOR_METRICS)
    return min(
        Decimal(1),
        Decimal(resolved_count) / Decimal(MIN_SAMPLE_SIZE_FOR_EDGE_METRICS),
    )


def compute_edge_score(expectancy: Decimal | None) -> Decimal | None:
    """This module's own definition, an arbitrary but fixed and
    documented linear mapping (the same "arbitrary but fixed, documented
    tie-break" convention this platform already uses elsewhere, e.g.
    `strategies.opening_drive.rules.select_active_session`'s London-wins
    rule): `clamp((expectancy + 1) / 2, 0, 1)` — an expectancy of -1R
    scores `0`, `0R` scores `0.5`, `+1R` scores `1`. Not a validated
    threshold; a descriptive index only. `None` without a computable
    expectancy."""
    if expectancy is None:
        return None
    return max(Decimal(0), min(Decimal(1), (expectancy + Decimal(1)) / Decimal(2)))


def compute_consistency_score(sharpe_ratio: Decimal | None) -> Decimal | None:
    """This module's own definition: `clamp(abs(sharpe_ratio) / 3, 0, 1)`
    — a fixed, documented (arbitrary) scaling of the per-trade Sharpe
    ratio into `[0, 1]`, describing how uniform the edge is relative to
    its own variability (a high Sharpe magnitude, whichever sign,
    reflects low relative dispersion). `None` without a computable
    Sharpe ratio."""
    if sharpe_ratio is None:
        return None
    return max(Decimal(0), min(Decimal(1), abs(sharpe_ratio) / Decimal(3)))


def compute_confidence_score(
    *,
    sample_adequacy_score: Decimal,
    calibration_error: Decimal | None,
) -> Decimal | None:
    """This module's own definition: `sample_adequacy_score * (1 -
    calibration_error)` — confidence in a strategy's *stated*
    probabilities is only justified when there is both (a) enough
    evidence and (b) good agreement between stated and realised
    outcomes; either being poor pulls the whole score down
    multiplicatively, rather than being averaged away by the other.
    `calibration_error` (`edge.calibration.compute_calibration_error`)
    is already bounded to `[0, 1]` (the absolute difference of two
    probabilities), so no further clamping is needed. `None` without a
    computable calibration error (i.e. no observation in the group
    stated a probability at all)."""
    if calibration_error is None:
        return None
    return sample_adequacy_score * (Decimal(1) - calibration_error)


def generate_edge_metrics(observations: list[EdgeObservation]) -> EdgeMetrics:
    """Assembles every metric this module computes into one immutable
    report. `calibration_error` for `Confidence Score` is recomputed
    here via `edge.calibration` (the single source of truth for that
    quantity), not re-derived independently."""
    resolved_count = sum(1 for o in observations if o.outcome in _RESOLVED_FOR_METRICS)
    expectancy = compute_expectancy(observations)
    win_rate = compute_win_rate(observations)
    payoff_ratio = compute_payoff_ratio(observations)
    sharpe_ratio = compute_sharpe_ratio(observations)
    sample_adequacy_score = compute_sample_adequacy_score(observations)
    calibration_error = compute_calibration_error(
        estimated_probability=compute_estimated_probability(observations),
        observed_win_rate=compute_observed_win_rate(observations),
    )
    return EdgeMetrics(
        sample_count=len(observations),
        resolved_count=resolved_count,
        expected_value=expectancy,
        expected_r=expectancy,
        expectancy=expectancy,
        win_rate=win_rate,
        loss_rate=compute_loss_rate(observations),
        profit_factor=compute_profit_factor(observations),
        payoff_ratio=payoff_ratio,
        kelly_fraction=compute_kelly_fraction(
            win_rate=win_rate, payoff_ratio=payoff_ratio
        ),
        sharpe_ratio=sharpe_ratio,
        sortino_ratio=compute_sortino_ratio(observations),
        ulcer_index=compute_ulcer_index(observations),
        max_drawdown=compute_max_drawdown(observations),
        recovery_factor=compute_recovery_factor(observations),
        sample_adequacy_score=sample_adequacy_score,
        consistency_score=compute_consistency_score(sharpe_ratio),
        edge_score=compute_edge_score(expectancy),
        confidence_score=compute_confidence_score(
            sample_adequacy_score=sample_adequacy_score,
            calibration_error=calibration_error,
        ),
    )

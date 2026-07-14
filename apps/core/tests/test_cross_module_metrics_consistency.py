"""Milestone 15 Part C: a deterministic cross-module metric-consistency
test proving `research.metrics` and `paper.metrics` agree on the shared
statistical semantics both modules' own docstrings already claim to
share (`paper.metrics`'s docstring: "Formula conventions (win rate,
profit factor, expectancy, consecutive streaks) mirror `research.metrics`
exactly for cross-module vocabulary consistency") — but which, before
this file, no test actually verified across the two independent
implementations.

Drives one canonical, synthetic economic-outcome sequence (`_OUTCOMES`)
through each module's own native input type — `TradeResult` for
research, a real Postgres-backed paper session's closed positions for
paper — and asserts the two modules' results agree *with each other*,
never against a hand-computed literal (which could itself be wrong).
Every closed outcome's currency PnL is `r_multiple * _DOLLARS_PER_R`,
a fixed proportional scaling — this is what makes `profit_factor`
(computed from currency PnL in `paper`, from raw R in `research`)
land on the exact same `Decimal` on both sides: a ratio of two sums is
invariant under multiplying every term by the same constant.

`shadow.metrics` is deliberately excluded from this comparison: shadow
observes *proposed* decisions before execution (`DailyShadowMetrics`
counts opportunities/approvals/vetoes), never a realized win/loss —
there is no shared "did this trade win" semantic to compare against
research/paper. `test_shadow_metrics_intentionally_has_no_trade_outcome_concept`
below turns that boundary into an executable assertion rather than a
comment that could silently rot.

Requires a real Postgres with migrations applied (paper session
round-trip).
"""

from collections.abc import Sequence
from dataclasses import dataclass, fields
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from uuid import uuid4

from aurum_contracts import DecimalValue

from aurum_core.paper.metrics import (
    compute_metrics as paper_compute_metrics,
)
from aurum_core.paper.metrics import (
    compute_regime_breakdown as paper_compute_regime_breakdown,
)
from aurum_core.paper.metrics import (
    compute_strategy_breakdown as paper_compute_strategy_breakdown,
)
from aurum_core.paper.positions import record_position_closed, record_position_opened
from aurum_core.paper.session import start_paper_session
from aurum_core.research.execution import TradeResult
from aurum_core.research.metrics import (
    compute_metrics as research_compute_metrics,
)
from aurum_core.research.metrics import (
    compute_regime_breakdown as research_compute_regime_breakdown,
)
from aurum_core.research.metrics import (
    compute_strategy_breakdown as research_compute_strategy_breakdown,
)
from aurum_core.shadow.metrics import DailyShadowMetrics

_T0 = datetime(2026, 1, 8, 0, 0, tzinfo=UTC)
_STARTING_BALANCE = Decimal("100000.00")
_DOLLARS_PER_R = Decimal("250.00")
_BULL_TREND_REF = "regime-ref-bull-trend"


@dataclass(frozen=True, slots=True)
class _SyntheticOutcome:
    strategy_id: str
    regime_ref: str | None
    r_multiple: Decimal | None
    outcome: str


_OUTCOMES: tuple[_SyntheticOutcome, ...] = (
    _SyntheticOutcome("strat-a", _BULL_TREND_REF, Decimal("2.0"), "CLOSED_TARGET"),
    _SyntheticOutcome("strat-b", None, Decimal("1.0"), "CLOSED_TARGET"),
    _SyntheticOutcome("strat-a", _BULL_TREND_REF, Decimal("-1.0"), "CLOSED_STOP"),
    _SyntheticOutcome("strat-a", None, Decimal("1.5"), "CLOSED_TARGET"),
    _SyntheticOutcome("strat-b", None, Decimal("-1.0"), "CLOSED_STOP"),
    _SyntheticOutcome("strat-a", _BULL_TREND_REF, Decimal("-1.0"), "CLOSED_STOP"),
    _SyntheticOutcome("strat-a", None, Decimal("-0.5"), "CLOSED_STOP"),
    # A breakeven exit: proves both modules' streak counters reset to
    # zero (never extend either streak) on a zero-valued outcome.
    _SyntheticOutcome("strat-a", None, Decimal("0"), "CLOSED_TARGET"),
    # Never filled / no defined win-or-loss: proves both modules count
    # it in `trade_count` but exclude it from `closed_trade_count` and
    # every win/loss statistic.
    _SyntheticOutcome("strat-a", None, None, "UNRESOLVED_DATA_ENDED"),
)


def _to_trade_result(outcome: _SyntheticOutcome, *, index: int) -> TradeResult:
    at = _T0 + timedelta(minutes=index)
    return TradeResult(
        correlation_id=f"c{index}",
        candidate_params_hash=f"h{index}",
        strategy_id=outcome.strategy_id,
        strategy_version="v1",
        regime_record_ref=outcome.regime_ref,
        direction="long",
        outcome=outcome.outcome,  # type: ignore[arg-type]
        entry_fill_price=(
            Decimal("1900") if outcome.outcome != "EXPIRED_UNFILLED" else None
        ),
        exit_price=(
            Decimal("1900") + (outcome.r_multiple * 5)
            if outcome.r_multiple is not None
            else None
        ),
        entry_time=at,
        exit_time=at,
        r_multiple=outcome.r_multiple,
        mae=None,
        mfe=None,
        is_frictionless=False,
        source_candle_ids=(f"c{index}",),
    )


def _new_paper_session_id() -> str:
    session = start_paper_session(
        provider="fixture",
        instrument=f"XAU/USD-XMODULE-{uuid4().hex[:8]}",
        strategy_versions={"strat-a": "v1", "strat-b": "v1"},
        feature_engine_version="fe-v1",
        feature_vector_schema_version="fv-v3",
        risk_profile_version=f"test-{uuid4().hex[:8]}",
        system_version="aurum-core-v1",
        application_commit_hash="deadbeef",
        starting_balance=DecimalValue.from_str(str(_STARTING_BALANCE)),
        account_currency="USD",
        instrument_metadata_ref=f"instr-ref-{uuid4().hex[:8]}",
        cost_assumptions_ref=f"cost-ref-{uuid4().hex[:8]}",
        max_staleness_seconds=600,
        start_time=_T0,
    )
    return session.session_id


def _record_paper_outcome(
    session_id: str, *, index: int, outcome: _SyntheticOutcome
) -> None:
    position_id = f"pos-{index}"
    closed_at = _T0 + timedelta(minutes=index)
    net_realized_pnl = (
        outcome.r_multiple * _DOLLARS_PER_R
        if outcome.r_multiple is not None
        else Decimal("0.00")
    )
    record_position_opened(
        session_id=session_id,
        correlation_id=f"corr-{position_id}",
        order_id=f"order-{position_id}",
        position_id=position_id,
        candidate_params_hash=f"hash-{position_id}",
        strategy_id=outcome.strategy_id,
        strategy_version="v1",
        regime_record_ref=outcome.regime_ref,
        provider="fixture",
        market_session="london",
        instrument="XAU/USD",
        direction="long",
        average_price=Decimal("1900.00"),
        stop_price=Decimal("1895.00"),
        target_price=Decimal("1910.00"),
        size=Decimal("0.5"),
        margin_reserved=Decimal("1000.00"),
        opened_at=closed_at - timedelta(seconds=600),
    )
    record_position_closed(
        session_id=session_id,
        correlation_id=f"corr-{position_id}",
        position_id=position_id,
        outcome=outcome.outcome,  # type: ignore[arg-type]
        exit_price=Decimal("1910.00"),
        closed_at=closed_at,
        holding_time_seconds=600,
        gross_realized_pnl=net_realized_pnl,
        commission=Decimal("0"),
        net_realized_pnl=net_realized_pnl,
        r_multiple=outcome.r_multiple,
    )


def _build_both(
    outcomes: Sequence[_SyntheticOutcome],
) -> tuple[list[TradeResult], str]:
    trades = [_to_trade_result(o, index=i) for i, o in enumerate(outcomes)]
    session_id = _new_paper_session_id()
    for i, o in enumerate(outcomes):
        _record_paper_outcome(session_id, index=i, outcome=o)
    return trades, session_id


def test_win_rate_agrees_between_research_and_paper() -> None:
    trades, session_id = _build_both(_OUTCOMES)
    research_metrics = research_compute_metrics(trades)
    paper_metrics = paper_compute_metrics(
        session_id, starting_balance=_STARTING_BALANCE
    )
    assert research_metrics.win_rate == paper_metrics.win_rate


def test_profit_factor_agrees_between_research_and_paper() -> None:
    """Proves the ratio survives currency-vs-R scaling exactly (see
    module docstring): a ratio of two sums is invariant under
    multiplying every term by the same constant (`_DOLLARS_PER_R`)."""
    trades, session_id = _build_both(_OUTCOMES)
    research_metrics = research_compute_metrics(trades)
    paper_metrics = paper_compute_metrics(
        session_id, starting_balance=_STARTING_BALANCE
    )
    assert research_metrics.profit_factor == paper_metrics.profit_factor


def test_average_r_and_expectancy_agree_between_research_and_paper() -> None:
    trades, session_id = _build_both(_OUTCOMES)
    research_metrics = research_compute_metrics(trades)
    paper_metrics = paper_compute_metrics(
        session_id, starting_balance=_STARTING_BALANCE
    )
    assert research_metrics.average_r == paper_metrics.average_r
    assert research_metrics.expectancy == paper_metrics.expectancy
    assert research_metrics.expectancy == research_metrics.average_r
    assert paper_metrics.expectancy == paper_metrics.average_r


def test_max_consecutive_streaks_agree_between_research_and_paper() -> None:
    """Covers the zero-valued-outcome case (`_OUTCOMES`' breakeven
    entry): both modules must reset, never extend, either streak on a
    push, and must agree on the resulting maxima."""
    trades, session_id = _build_both(_OUTCOMES)
    research_metrics = research_compute_metrics(trades)
    paper_metrics = paper_compute_metrics(
        session_id, starting_balance=_STARTING_BALANCE
    )
    assert research_metrics.max_consecutive_wins == paper_metrics.max_consecutive_wins
    assert (
        research_metrics.max_consecutive_losses == paper_metrics.max_consecutive_losses
    )


def test_closed_trade_count_and_trade_count_agree_between_research_and_paper() -> None:
    """Covers the never-filled/unresolved outcome: present in
    `trade_count`, absent from `closed_trade_count` and every win/loss
    statistic, identically in both modules."""
    trades, session_id = _build_both(_OUTCOMES)
    research_metrics = research_compute_metrics(trades)
    paper_metrics = paper_compute_metrics(
        session_id, starting_balance=_STARTING_BALANCE
    )
    assert research_metrics.trade_count == paper_metrics.trade_count
    assert research_metrics.closed_trade_count == paper_metrics.closed_trade_count
    assert research_metrics.trade_count > research_metrics.closed_trade_count


def test_strategy_breakdown_grouping_and_ordering_agree_between_research_and_paper() -> (
    None
):
    trades, session_id = _build_both(_OUTCOMES)
    research_breakdown = research_compute_strategy_breakdown(trades)
    paper_breakdown = paper_compute_strategy_breakdown(session_id)

    assert list(research_breakdown.keys()) == list(paper_breakdown.keys())
    assert set(research_breakdown.keys()) == {"strat-a", "strat-b"}

    for strategy_id in research_breakdown:
        research_group = research_breakdown[strategy_id]
        paper_group = paper_breakdown[strategy_id]
        assert research_group.closed_trade_count == paper_group.closed_trade_count
        assert research_group.win_rate == paper_group.win_rate
        assert research_group.profit_factor == paper_group.profit_factor
        assert research_group.max_consecutive_wins == paper_group.max_consecutive_wins
        assert (
            research_group.max_consecutive_losses == paper_group.max_consecutive_losses
        )


def test_regime_breakdown_unknown_fallback_agrees_between_research_and_paper() -> None:
    """Both modules group a trade with no resolvable regime reference
    under the literal label `"unknown"` — never silently dropping it
    (`research.metrics`/`paper.metrics` docstrings, Milestone 11 Part C
    / docs/29 §7)."""
    trades, session_id = _build_both(_OUTCOMES)
    regime_by_ref = {_BULL_TREND_REF: "bull_trend"}
    research_breakdown = research_compute_regime_breakdown(
        trades, regime_by_ref=regime_by_ref
    )
    paper_breakdown = paper_compute_regime_breakdown(
        session_id, regime_by_ref=regime_by_ref
    )

    assert set(research_breakdown.keys()) == {"bull_trend", "unknown"}
    assert set(paper_breakdown.keys()) == {"bull_trend", "unknown"}

    for label in research_breakdown:
        research_group = research_breakdown[label]
        paper_group = paper_breakdown[label]
        assert research_group.closed_trade_count == paper_group.closed_trade_count
        assert research_group.win_rate == paper_group.win_rate


def test_empty_input_is_identically_honest_in_both_modules() -> None:
    """No trades at all: both modules must report the same honest
    absence — `None` averages/ratios and zero counters, never a
    fabricated default."""
    research_metrics = research_compute_metrics([])
    paper_session_id = _new_paper_session_id()
    paper_metrics = paper_compute_metrics(
        paper_session_id, starting_balance=_STARTING_BALANCE
    )

    assert research_metrics.closed_trade_count == paper_metrics.closed_trade_count == 0
    assert research_metrics.win_rate is paper_metrics.win_rate is None
    assert research_metrics.profit_factor is paper_metrics.profit_factor is None
    assert research_metrics.average_r is paper_metrics.average_r is None
    assert (
        research_metrics.max_consecutive_wins == paper_metrics.max_consecutive_wins == 0
    )
    assert (
        research_metrics.max_consecutive_losses
        == paper_metrics.max_consecutive_losses
        == 0
    )
    assert research_compute_strategy_breakdown([]) == {}
    assert paper_compute_strategy_breakdown(paper_session_id) == {}


def test_shadow_metrics_intentionally_has_no_trade_outcome_concept() -> None:
    """Documents the deliberate scope boundary (module docstring):
    shadow measures the decision funnel (opportunities/approvals/
    vetoes) over *proposed* trades, never a realized win/loss — so it
    has no `win_rate`/streak concept to compare against research/paper.
    An executable assertion, not just a comment, so adding such a field
    to `DailyShadowMetrics` forces a conscious re-evaluation of this
    file's scope rather than a silent, stale assumption."""
    shadow_metric_field_names = {f.name for f in fields(DailyShadowMetrics)}
    assert "win_rate" not in shadow_metric_field_names
    assert "max_consecutive_wins" not in shadow_metric_field_names
    assert "max_consecutive_losses" not in shadow_metric_field_names
    assert "profit_factor" not in shadow_metric_field_names

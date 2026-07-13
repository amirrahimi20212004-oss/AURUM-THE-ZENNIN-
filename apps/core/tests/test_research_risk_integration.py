"""Integration: `research.backtest.run_backtest` driven by a real
`risk.DeterministicRiskEvaluator` (`docs/09` §7/§8) instead of the
test-only always-approve fixture — proving the real sizing/veto
arithmetic genuinely runs inside the same code path live/backtest share
(P-03), and that `research.risk_reporting`'s parity outputs (Part I)
summarise its decisions correctly.

Requires a real Postgres with migrations applied.
"""

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest
from aurum_contracts import DecimalValue

import aurum_core.pipeline.coordinator as coordinator_module
from aurum_core.marketdata.adapters.base import HistoricalBar
from aurum_core.registry import ensure_dataset_snapshot_manifest
from aurum_core.research import (
    CostModel,
    RiskDecisionRecorder,
    compute_risk_run_metrics,
    run_backtest,
)
from aurum_core.risk import (
    AccountState,
    DeterministicRiskEvaluator,
    InstrumentMetadata,
    PortfolioState,
)
from aurum_core.risk.account import CostAssumptions
from aurum_core.risk.decisions import RiskApproval
from aurum_core.risk.profile import research_risk_profile
from aurum_core.strategies.framework import (
    Direction,
    NoTrade,
    SetupCandidate,
    StrategyContext,
)
from support.fixture_strategies import ensure_fixture_strategy_registered
from support.verified_candles import prepare_verified_candles

_INSTRUMENT = "XAU/USD-RISK-INTEGRATION-TEST"
_LOOKBACK = timedelta(minutes=5)
_VALIDITY = timedelta(minutes=5)


@dataclass(frozen=True, slots=True, kw_only=True)
class _RewardRiskTwoStrategy:
    """A minimal fixture strategy (test-only, mirrors
    `support.fixture_strategies.NullEffectStrategy`'s shape) whose
    target is *twice* its stop distance -- satisfies `docs/09` RSK-07's
    2.0 >= 1.5 minimum reward:risk, so real approvals are reachable
    through `DeterministicRiskEvaluator` (`NullEffectStrategy`'s own
    symmetric 1:1 geometry never would be)."""

    strategy_id: str = "fixture-reward-risk-two"
    strategy_version: str = "v1"
    distance_fraction: Decimal = Decimal("0.001")

    def evaluate(self, context: StrategyContext) -> SetupCandidate | NoTrade:
        recent = context.market_view.candles(
            instrument=context.instrument,
            timeframe="5m",
            start=context.evaluation_time - _LOOKBACK,
        )
        if not recent:
            return NoTrade(
                strategy_id=self.strategy_id,
                strategy_version=self.strategy_version,
                reason_codes=("NO_CANDLE",),
                evaluation_time=context.evaluation_time,
            )
        current = recent[-1]
        close = Decimal(current.close.mantissa).scaleb(-current.close.scale)
        direction: Direction = (
            "long" if (context.evaluation_time.minute // 5) % 2 == 0 else "short"
        )
        distance = close * self.distance_fraction
        if direction == "long":
            entry, stop, target = close, close - distance, close + 2 * distance
        else:
            entry, stop, target = close, close + distance, close - 2 * distance
        return SetupCandidate(
            strategy_id=self.strategy_id,
            strategy_version=self.strategy_version,
            direction=direction,
            entry_type="market",
            entry_price=DecimalValue.from_decimal(entry, scale=4),
            stop_price=DecimalValue.from_decimal(stop, scale=4),
            target_price=DecimalValue.from_decimal(target, scale=4),
            entry_valid_until=context.evaluation_time + _VALIDITY,
            trigger_candle_id=current.candle_id,
            source_candle_ids=(current.candle_id,),
            rule_trace=("REWARD_RISK_TWO_FIXTURE",),
            parameters_used=(),
            regime_record_ref=None,
            feature_vector_ref=None,
            evaluation_time=context.evaluation_time,
        )


def _generate_varying_bars(
    instrument: str, start: datetime, end: datetime
) -> list[HistoricalBar]:
    bars: list[HistoricalBar] = []
    price = Decimal("1900.00")
    direction = 1
    current = start
    minute_index = 0
    while current < end:
        if minute_index % 8 == 0:
            direction *= -1
        open_ = price
        close_ = price + Decimal("1.00") * direction
        high_ = max(open_, close_) + Decimal("0.75")
        low_ = min(open_, close_) - Decimal("0.75")
        bars.append(
            HistoricalBar(
                vendor="fake-test-vendor",
                instrument=instrument,
                resolution="1m",
                open_time=current,
                open=str(open_),
                high=str(high_),
                low=str(low_),
                close=str(close_),
                volume="100",
                raw_payload={
                    "open": str(open_),
                    "high": str(high_),
                    "low": str(low_),
                    "close": str(close_),
                    "volume": "100",
                },
            )
        )
        price = close_
        current += timedelta(minutes=1)
        minute_index += 1
    return bars


def _seed_and_manifest(start: datetime, end: datetime, *, suffix: str) -> str:
    prepare_verified_candles(
        _INSTRUMENT, start, end, bars=_generate_varying_bars(_INSTRUMENT, start, end)
    )
    return ensure_dataset_snapshot_manifest(
        instrument=_INSTRUMENT,
        content_hash=f"risk-integration-test-{suffix}",
        row_count=1,
        created_by="test-suite",
    )


def _enable_strategy(monkeypatch: pytest.MonkeyPatch, config_version: str) -> None:
    ensure_fixture_strategy_registered("fixture-reward-risk-two")
    monkeypatch.setattr(
        coordinator_module,
        "ensure_phase1_empty_configuration_version",
        lambda: config_version,
    )
    monkeypatch.setattr(
        coordinator_module,
        "get_configuration_version_payload",
        lambda _v: {"enabled_strategies": ["fixture-reward-risk-two"]},
    )


def _real_deterministic_evaluator(*, as_of: datetime) -> RiskDecisionRecorder:
    """`docs/09` §7: research/backtest may construct the real evaluator
    with an explicit research risk profile and `docs/08` §3.1/§4.1
    synthetic account/instrument snapshot. `as_of=<end of the backtest
    window>` (disclosed v1 simplification, docs/09 §7): this evaluator
    uses one static account/cost snapshot for the whole run rather than
    a live-updating one, so `as_of` is anchored to the *latest* instant
    the run will ever evaluate, keeping every candle within the RSK-11/
    RSK-12 freshness window instead of only the first one."""
    account = AccountState(
        account_id="test-integration-account",
        account_currency="USD",
        account_balance=DecimalValue.from_str("100000.00"),
        account_equity=DecimalValue.from_str("100000.00"),
        unrealised_pnl=DecimalValue.from_str("0.00"),
        realised_pnl_today=DecimalValue.from_str("0.00"),
        daily_start_equity=DecimalValue.from_str("100000.00"),
        used_margin=DecimalValue.from_str("0.00"),
        leverage=DecimalValue.from_str("20"),
        trading_state="active",
        as_of=as_of,
    )
    instrument = InstrumentMetadata(
        instrument=_INSTRUMENT,
        contract_size=DecimalValue.from_str("100"),
        tick_size=DecimalValue.from_str("0.01"),
        min_size=DecimalValue.from_str("0.01"),
        max_size=DecimalValue.from_str("50"),
        size_increment=DecimalValue.from_str("0.01"),
        margin_requirement_rate=DecimalValue.from_str("0.05"),
    )
    portfolio = PortfolioState(
        as_of=as_of,
        open_positions=(),
        weekly_start_equity=DecimalValue.from_str("100000.00"),
        weekly_realised_pnl=DecimalValue.from_str("0.00"),
        full_risk_losses_today=0,
    )
    cost = CostAssumptions(
        spread=DecimalValue.from_str("0.02"),
        slippage=DecimalValue.from_str("0.01"),
        as_of=as_of,
    )
    evaluator = DeterministicRiskEvaluator(
        risk_profile=research_risk_profile(),
        instrument_metadata=instrument,
        account_state=account,
        portfolio_state=portfolio,
        cost_assumptions=cost,
    )
    return RiskDecisionRecorder(wrapped=evaluator)


def test_backtest_with_real_evaluator_produces_genuine_approvals_and_sizing(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    start = datetime(2026, 1, 7, 0, 0, tzinfo=UTC)
    end = start + timedelta(hours=1)
    manifest_id = _seed_and_manifest(start, end, suffix="approvals")
    _enable_strategy(monkeypatch, "risk-integration-test-config-approvals")

    recorder = _real_deterministic_evaluator(as_of=end)
    summary = run_backtest(
        instrument=_INSTRUMENT,
        timeframe="5m",
        start=start,
        end=end,
        dataset_manifest_id=manifest_id,
        strategy_registry={"fixture-reward-risk-two": _RewardRiskTwoStrategy()},
        risk_evaluator=recorder,
        cost_model=CostModel(
            spread=DecimalValue.from_str("0.02"), slippage=DecimalValue.from_str("0.01")
        ),
    )

    assert summary.events_emitted > 0
    assert len(recorder.decisions) > 0

    approvals = [d for _, d in recorder.decisions if isinstance(d, RiskApproval)]
    assert approvals, "expected at least one genuine risk approval"
    for approval in approvals:
        assert approval.approved_size.to_decimal() > 0
        assert approval.cash_risk.as_decimal_string() == "250.00"
        assert approval.risk_fraction == DecimalValue.from_str("0.0025")

    metrics = compute_risk_run_metrics(
        recorder.decisions,
        risk_profile=research_risk_profile(),
        account_state=AccountState(
            account_id="metrics-check",
            account_currency="USD",
            account_balance=DecimalValue.from_str("100000.00"),
            account_equity=DecimalValue.from_str("100000.00"),
            unrealised_pnl=DecimalValue.from_str("0.00"),
            realised_pnl_today=DecimalValue.from_str("0.00"),
            daily_start_equity=DecimalValue.from_str("100000.00"),
            used_margin=DecimalValue.from_str("0.00"),
            leverage=DecimalValue.from_str("20"),
            trading_state="active",
            as_of=end,
        ),
    )
    assert metrics.evaluation_count == len(recorder.decisions)
    assert metrics.approval_count == len(approvals)
    assert metrics.total_approved_cash_risk is not None
    assert metrics.cash_risk_by_strategy.get("fixture-reward-risk-two") is not None


def test_backtest_with_real_evaluator_is_deterministically_replayable(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    start = datetime(2026, 1, 7, 2, 0, tzinfo=UTC)
    end = start + timedelta(minutes=30)
    manifest_id = _seed_and_manifest(start, end, suffix="replay")
    _enable_strategy(monkeypatch, "risk-integration-test-config-replay")

    def _run() -> tuple[str, ...]:
        recorder = _real_deterministic_evaluator(as_of=end)
        run_backtest(
            instrument=_INSTRUMENT,
            timeframe="5m",
            start=start,
            end=end,
            dataset_manifest_id=manifest_id,
            strategy_registry={"fixture-reward-risk-two": _RewardRiskTwoStrategy()},
            risk_evaluator=recorder,
            cost_model=CostModel(
                spread=DecimalValue.from_str("0.02"),
                slippage=DecimalValue.from_str("0.01"),
            ),
        )
        return tuple(
            (
                d.calculation_fingerprint
                if isinstance(d, RiskApproval)
                else "|".join(d.reason_codes)
            )
            for _, d in recorder.decisions
        )

    first = _run()
    second = _run()
    assert first == second
    assert len(first) > 0

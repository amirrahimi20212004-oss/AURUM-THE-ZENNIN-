#!/usr/bin/env python3
"""Operator CLI — descriptive regime validation report over
already-persisted `RegimeRecord`s (Milestone 68 deliverable, docs/10 §9
step 2 / docs/17 §12).

    python scripts/regime_validation_report.py \\
        --instrument "EUR/USD" \\
        --start 2026-06-30T20:00:00 --end 2026-07-15T00:00:00 \\
        --trades-from-backtest --timeframe 1h

Prints a machine-readable JSON report to stdout. Read-only with respect
to already-persisted data; the optional `--trades-from-backtest` flag
runs a real backtest first (Trend Pullback, docs/14) so the report's
`strategy_performance_by_regime` section is populated from genuinely
observed trades rather than left empty. See
`aurum_core.research.regime_validation` for what each field means, and
docs/10's Milestone 68 addendum for the observational-only framing this
report must be read under.
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import UTC, datetime
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from aurum_core.research.execution import TradeResult
from aurum_core.research.regime_validation import (
    build_regime_validation_report,
    serialise_regime_validation_report,
)


def _parse_utc(text: str) -> datetime:
    value = datetime.fromisoformat(text)
    return value if value.tzinfo is not None else value.replace(tzinfo=UTC)


def _run_backtest_for_trades(
    *, instrument: str, timeframe: str, start: datetime, end: datetime
) -> tuple[TradeResult, ...]:
    """Enables Trend Pullback for one real backtest run over
    `[start, end)`, exactly as Milestone 68's own verification script
    does (`unittest.mock.patch` on the same two `pipeline.coordinator`
    names `test_research_backtest.py`'s `_enable_null_effect` patches —
    the sanctioned, test-established technique for a non-pytest caller,
    not a new mechanism)."""
    import hashlib
    import json as _json

    from aurum_contracts import DecimalValue
    from sqlalchemy import select

    import aurum_core.pipeline.coordinator as coordinator_module
    from aurum_core.marketdata.db import session_scope as marketdata_session_scope
    from aurum_core.marketdata.models import Candle
    from aurum_core.pipeline.strategy_bootstrap import (
        bootstrap_strategy_registry,
        build_strategy_registry,
        resolve_trend_pullback_parameters,
    )
    from aurum_core.registry import ensure_dataset_snapshot_manifest
    from aurum_core.research import CostModel, RiskDecisionRecorder, run_backtest
    from aurum_core.risk import (
        AccountState,
        DeterministicRiskEvaluator,
        InstrumentMetadata,
        PortfolioState,
    )
    from aurum_core.risk.account import CostAssumptions
    from aurum_core.risk.profile import research_risk_profile
    from aurum_core.strategies.trend_pullback import (
        STRATEGY_ID as TREND_PULLBACK_STRATEGY_ID,
    )

    with marketdata_session_scope() as session:
        rows = session.execute(
            select(
                Candle.candle_id,
                Candle.open_time,
                Candle.open_mantissa,
                Candle.high_mantissa,
                Candle.low_mantissa,
                Candle.close_mantissa,
            )
            .where(
                Candle.instrument == instrument,
                Candle.timeframe == timeframe,
                Candle.open_time >= start,
                Candle.open_time < end,
                Candle.is_synthetic.is_(False),
            )
            .order_by(Candle.open_time)
        ).all()
    canonical = [
        {
            "candle_id": r.candle_id,
            "open_time": r.open_time.isoformat(),
            "o": r.open_mantissa,
            "h": r.high_mantissa,
            "l": r.low_mantissa,
            "c": r.close_mantissa,
        }
        for r in rows
    ]
    content_hash = hashlib.sha256(
        _json.dumps(canonical, sort_keys=True).encode("utf-8")
    ).hexdigest()
    manifest_id = ensure_dataset_snapshot_manifest(
        instrument=instrument,
        content_hash=content_hash,
        row_count=len(rows),
        created_by="milestone-68-regime-validation-cli",
        start_time=start,
        end_time=end,
        candle_build_version="v1",
        normalisation_version="v1",
    )

    bootstrap_strategy_registry()
    config_version = f"m68-cli-config-{instrument}-{timeframe}"
    with (
        patch.object(
            coordinator_module,
            "ensure_phase1_empty_configuration_version",
            lambda: config_version,
        ),
        patch.object(
            coordinator_module,
            "get_configuration_version_payload",
            lambda _v: {"enabled_strategies": [TREND_PULLBACK_STRATEGY_ID]},
        ),
    ):
        account = AccountState(
            account_id="m68-cli-account",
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
        )
        instrument_metadata = InstrumentMetadata(
            instrument=instrument,
            contract_size=DecimalValue.from_str("100"),
            tick_size=DecimalValue.from_str("0.01"),
            min_size=DecimalValue.from_str("0.01"),
            max_size=DecimalValue.from_str("50"),
            size_increment=DecimalValue.from_str("0.01"),
            margin_requirement_rate=DecimalValue.from_str("0.05"),
        )
        portfolio = PortfolioState(
            as_of=end,
            open_positions=(),
            weekly_start_equity=DecimalValue.from_str("100000.00"),
            weekly_realised_pnl=DecimalValue.from_str("0.00"),
            full_risk_losses_today=0,
        )
        cost = CostAssumptions(
            spread=DecimalValue.from_str("0.02"),
            slippage=DecimalValue.from_str("0.01"),
            as_of=end,
        )
        recorder = RiskDecisionRecorder(
            wrapped=DeterministicRiskEvaluator(
                risk_profile=research_risk_profile(),
                instrument_metadata=instrument_metadata,
                account_state=account,
                portfolio_state=portfolio,
                cost_assumptions=cost,
            )
        )
        summary = run_backtest(
            instrument=instrument,
            timeframe=timeframe,
            start=start,
            end=end,
            dataset_manifest_id=manifest_id,
            strategy_registry=build_strategy_registry(),
            risk_evaluator=recorder,
            cost_model=CostModel(
                spread=DecimalValue.from_str("0.02"),
                slippage=DecimalValue.from_str("0.01"),
            ),
            strategy_parameters={
                TREND_PULLBACK_STRATEGY_ID: resolve_trend_pullback_parameters()
            },
        )
    return summary.trades


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--instrument", required=True)
    parser.add_argument("--start", required=True, type=_parse_utc)
    parser.add_argument("--end", required=True, type=_parse_utc)
    parser.add_argument(
        "--trades-from-backtest",
        action="store_true",
        help="Run a real Trend Pullback backtest first and populate "
        "strategy_performance_by_regime from its trades.",
    )
    parser.add_argument(
        "--timeframe",
        default="5m",
        help="Only used with --trades-from-backtest (primary candle timeframe).",
    )
    parser.add_argument("--json-out", type=Path, default=None)
    args = parser.parse_args(argv)

    trades: tuple[TradeResult, ...] = ()
    if args.trades_from_backtest:
        trades = _run_backtest_for_trades(
            instrument=args.instrument,
            timeframe=args.timeframe,
            start=args.start,
            end=args.end,
        )

    report = build_regime_validation_report(
        instrument=args.instrument,
        window_start=args.start,
        window_end=args.end,
        trades=trades,
    )
    report_json = json.dumps(
        serialise_regime_validation_report(report), indent=2, sort_keys=True
    )
    print(report_json)
    if args.json_out is not None:
        args.json_out.write_text(report_json)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

"""Proves the `portfolio` -> `risk` capital-budget injection point end
to end (`docs/09` §9a, `docs/42` §7, ADR-0026): a real budget computed
by `portfolio.allocation.compute_and_record_allocation` is applied via
`risk.with_assigned_capital_budget` and produces sizing output
byte-identical to `risk.research_risk_profile()`'s own RSK-01 default,
for the single-strategy case -- proving the sizing formula
(`risk.sizing`/`risk.evaluator`) is genuinely unchanged and that `risk`
requires no import of `portfolio` to consume its output. Requires a
real Postgres with migrations applied.
"""

from datetime import UTC, datetime
from decimal import Decimal
from uuid import uuid4

from aurum_contracts import DecimalValue

from aurum_core.challenger import seed_initial_champion
from aurum_core.edge import record_edge_observation
from aurum_core.portfolio.allocation import compute_and_record_allocation
from aurum_core.portfolio.registry import register_strategy
from aurum_core.risk import (
    AccountState,
    CostAssumptions,
    DeterministicRiskEvaluator,
    InstrumentMetadata,
    PortfolioState,
    RiskApproval,
    RiskProfile,
    research_risk_profile,
    with_assigned_capital_budget,
)

_NOW = datetime(2026, 7, 24, 12, 0, tzinfo=UTC)


class _Candidate:
    strategy_id = "trend-pullback"
    strategy_version = "v1"
    direction = "long"
    entry_price = DecimalValue.from_str("1900.00")
    stop_price = DecimalValue.from_str("1895.00")
    target_price = DecimalValue.from_str("1910.00")

    @property
    def planned_r_multiple(self) -> Decimal:
        return Decimal("2")


def _instrument() -> InstrumentMetadata:
    return InstrumentMetadata(
        instrument="XAU/USD",
        contract_size=DecimalValue.from_str("100"),
        tick_size=DecimalValue.from_str("0.01"),
        min_size=DecimalValue.from_str("0.01"),
        max_size=DecimalValue.from_str("50"),
        size_increment=DecimalValue.from_str("0.01"),
        margin_requirement_rate=DecimalValue.from_str("0.05"),
    )


def _account() -> AccountState:
    return AccountState(
        account_id="acct-1",
        account_currency="USD",
        account_balance=DecimalValue.from_str("100000.00"),
        account_equity=DecimalValue.from_str("100000.00"),
        unrealised_pnl=DecimalValue.from_str("0.00"),
        realised_pnl_today=DecimalValue.from_str("0.00"),
        daily_start_equity=DecimalValue.from_str("100000.00"),
        used_margin=DecimalValue.from_str("0.00"),
        leverage=DecimalValue.from_str("20"),
        trading_state="active",
        as_of=_NOW,
    )


def _portfolio_state() -> PortfolioState:
    return PortfolioState(
        as_of=_NOW,
        open_positions=(),
        weekly_start_equity=DecimalValue.from_str("100000.00"),
        weekly_realised_pnl=DecimalValue.from_str("0.00"),
        full_risk_losses_today=0,
    )


def _cost() -> CostAssumptions:
    return CostAssumptions(
        spread=DecimalValue.from_str("0.02"),
        slippage=DecimalValue.from_str("0.01"),
        as_of=_NOW,
    )


def _evaluate(profile: RiskProfile) -> RiskApproval:
    evaluator = DeterministicRiskEvaluator(
        risk_profile=profile,
        instrument_metadata=_instrument(),
        account_state=_account(),
        portfolio_state=_portfolio_state(),
        cost_assumptions=_cost(),
    )
    decision = evaluator.evaluate(_Candidate(), evaluation_time=_NOW)
    assert isinstance(decision, RiskApproval)
    return decision


def test_single_strategy_portfolio_budget_sizes_identically_to_rsk01_default() -> None:
    strategy_id = f"portfolio-risk-integ-{uuid4().hex[:12]}"
    register_strategy(
        strategy_id=strategy_id,
        instrument="XAU/USD",
        asset_class="metals",
        registered_by="test-suite",
        registered_at=_NOW,
    )
    seed_initial_champion(
        strategy_id=strategy_id,
        strategy_version="v1",
        parameter_values={"lookback": DecimalValue.from_str("14")},
        created_by="test-suite",
    )
    record_edge_observation(
        source_reference=f"risk-integ-{uuid4().hex[:8]}",
        strategy_id=strategy_id,
        setup_type="test-setup",
        direction="long",
        session="london",
        entry_time=datetime(2026, 7, 1, 9, 0, tzinfo=UTC),
        r_multiple=Decimal("1.0"),
    )

    allocation = compute_and_record_allocation(
        trigger="MANUAL",
        as_of=_NOW,
        computed_by="test-suite",
        strategy_ids=(strategy_id,),
    )
    budget = allocation.budgets[strategy_id]

    baseline_profile = research_risk_profile()
    budgeted_profile = with_assigned_capital_budget(
        baseline_profile, risk_per_trade_fraction=budget
    )

    # The budget is numerically identical to RSK-01's own default (the
    # single-strategy identity, docs/42 §6) even though its DecimalValue
    # scale differs from the registry's own scale-4 representation.
    assert budget.to_decimal() == baseline_profile.risk_per_trade_fraction.to_decimal()

    baseline_decision = _evaluate(baseline_profile)
    budgeted_decision = _evaluate(budgeted_profile)

    # Every sizing output is exactly equal -- the formula (risk.sizing,
    # risk.evaluator) is genuinely unchanged; only the *source* of the
    # per-trade risk fraction differs.
    assert budgeted_decision.approved_size == baseline_decision.approved_size
    assert budgeted_decision.cash_risk == baseline_decision.cash_risk
    assert budgeted_decision.margin_requirement == baseline_decision.margin_requirement
    assert (
        budgeted_decision.resulting_total_open_risk
        == baseline_decision.resulting_total_open_risk
    )
    assert (
        budgeted_decision.estimated_execution_cost
        == baseline_decision.estimated_execution_cost
    )
    # risk_fraction itself legitimately differs in DecimalValue.scale
    # (it is the field that was substituted) but never in numeric value.
    assert (
        budgeted_decision.risk_fraction.to_decimal()
        == baseline_decision.risk_fraction.to_decimal()
    )


def test_risk_module_does_not_import_portfolio() -> None:
    """Structural proof accompanying the import-linter contract: `risk`
    has no import of `portfolio` anywhere -- required to avoid the
    cycle `portfolio -> challenger/research/edge/discovery -> risk`."""
    import ast
    import pathlib

    import aurum_core.risk as risk_package

    risk_dir = pathlib.Path(risk_package.__file__).parent
    for path in risk_dir.glob("*.py"):
        tree = ast.parse(path.read_text(), filename=str(path))
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom) and node.module:
                assert "portfolio" not in node.module, f"{path} imports {node.module}"
            if isinstance(node, ast.Import):
                for alias in node.names:
                    assert "portfolio" not in alias.name, f"{path} imports {alias.name}"

"""`portfolio.registry` tests. Requires a real Postgres with migrations
applied.
"""

from datetime import UTC, datetime
from uuid import uuid4

import pytest

from aurum_core.portfolio.registry import (
    PortfolioRegistrationError,
    get_registration,
    list_registered_strategies,
    register_strategy,
    retire_strategy,
)


def _strategy_id() -> str:
    return f"portfolio-test-strat-{uuid4().hex[:12]}"


def test_register_strategy_returns_active_status() -> None:
    strategy_id = _strategy_id()
    registration = register_strategy(
        strategy_id=strategy_id,
        instrument="XAU/USD",
        asset_class="metals",
        registered_by="test-suite",
        registered_at=datetime.now(UTC),
    )
    assert registration.strategy_id == strategy_id
    assert registration.status == "active"


def test_register_strategy_is_idempotent() -> None:
    strategy_id = _strategy_id()
    now = datetime.now(UTC)
    first = register_strategy(
        strategy_id=strategy_id,
        instrument="XAU/USD",
        asset_class="metals",
        registered_by="test-suite",
        registered_at=now,
    )
    second = register_strategy(
        strategy_id=strategy_id,
        instrument="XAU/USD",
        asset_class="metals",
        registered_by="test-suite",
        registered_at=now,
    )
    assert first.strategy_id == second.strategy_id


def test_register_strategy_rejects_conflicting_re_registration() -> None:
    strategy_id = _strategy_id()
    register_strategy(
        strategy_id=strategy_id,
        instrument="XAU/USD",
        asset_class="metals",
        registered_by="test-suite",
        registered_at=datetime.now(UTC),
    )
    with pytest.raises(PortfolioRegistrationError):
        register_strategy(
            strategy_id=strategy_id,
            instrument="EUR/USD",
            asset_class="forex",
            registered_by="test-suite",
            registered_at=datetime.now(UTC),
        )


def test_retire_strategy_changes_derived_status() -> None:
    strategy_id = _strategy_id()
    register_strategy(
        strategy_id=strategy_id,
        instrument="XAU/USD",
        asset_class="metals",
        registered_by="test-suite",
        registered_at=datetime.now(UTC),
    )
    retire_strategy(
        strategy_id=strategy_id, retired_by="test-suite", retired_at=datetime.now(UTC)
    )
    registration = get_registration(strategy_id)
    assert registration.status == "retired"


def test_retire_strategy_is_idempotent() -> None:
    strategy_id = _strategy_id()
    register_strategy(
        strategy_id=strategy_id,
        instrument="XAU/USD",
        asset_class="metals",
        registered_by="test-suite",
        registered_at=datetime.now(UTC),
    )
    retire_strategy(
        strategy_id=strategy_id, retired_by="test-suite", retired_at=datetime.now(UTC)
    )
    retire_strategy(
        strategy_id=strategy_id, retired_by="test-suite", retired_at=datetime.now(UTC)
    )
    assert get_registration(strategy_id).status == "retired"


def test_retire_strategy_requires_existing_registration() -> None:
    with pytest.raises(LookupError):
        retire_strategy(
            strategy_id=_strategy_id(),
            retired_by="test-suite",
            retired_at=datetime.now(UTC),
        )


def test_get_registration_requires_existing_strategy() -> None:
    with pytest.raises(LookupError):
        get_registration(_strategy_id())


def test_list_registered_strategies_excludes_retired_by_default() -> None:
    active_id = _strategy_id()
    retired_id = _strategy_id()
    register_strategy(
        strategy_id=active_id,
        instrument="XAU/USD",
        asset_class="metals",
        registered_by="test-suite",
        registered_at=datetime.now(UTC),
    )
    register_strategy(
        strategy_id=retired_id,
        instrument="XAU/USD",
        asset_class="metals",
        registered_by="test-suite",
        registered_at=datetime.now(UTC),
    )
    retire_strategy(
        strategy_id=retired_id, retired_by="test-suite", retired_at=datetime.now(UTC)
    )

    active_ids = {r.strategy_id for r in list_registered_strategies(active_only=True)}
    assert active_id in active_ids
    assert retired_id not in active_ids

    all_ids = {r.strategy_id for r in list_registered_strategies(active_only=False)}
    assert active_id in all_ids
    assert retired_id in all_ids

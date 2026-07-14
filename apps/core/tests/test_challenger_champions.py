"""Champion immutability and lineage (task brief "Champion": immutable,
versioned, cannot be edited, cannot be overwritten, can only be
replaced by promotion). Requires a real Postgres with migrations
applied.
"""

from uuid import uuid4

import pytest
from aurum_contracts import DecimalValue

from aurum_core.challenger import (
    ChampionError,
    create_promoted_champion,
    get_champion,
    get_current_champion,
    list_champions_for_strategy,
    seed_initial_champion,
)


def _strategy_id() -> str:
    return f"challenger-test-strategy-{uuid4().hex[:12]}"


def test_seed_initial_champion_is_champion_number_one() -> None:
    strategy_id = _strategy_id()
    champion = seed_initial_champion(
        strategy_id=strategy_id,
        strategy_version="v1",
        parameter_values={"FP-9001": DecimalValue.from_str("0.40")},
        created_by="test-suite",
    )
    assert champion.champion_number == 1
    assert champion.source == "seed"
    assert champion.source_challenger_id is None
    assert (
        champion.parameter_values["FP-9001"].to_decimal()
        == DecimalValue.from_str("0.40").to_decimal()
    )


def test_seed_initial_champion_refuses_a_second_seed() -> None:
    strategy_id = _strategy_id()
    seed_initial_champion(
        strategy_id=strategy_id,
        strategy_version="v1",
        parameter_values={"FP-9001": DecimalValue.from_str("0.40")},
        created_by="test-suite",
    )
    with pytest.raises(ChampionError, match="already has a champion"):
        seed_initial_champion(
            strategy_id=strategy_id,
            strategy_version="v1",
            parameter_values={"FP-9001": DecimalValue.from_str("0.55")},
            created_by="test-suite",
        )


def test_seed_initial_champion_refuses_empty_parameter_values() -> None:
    with pytest.raises(ChampionError, match="parameter_values"):
        seed_initial_champion(
            strategy_id=_strategy_id(),
            strategy_version="v1",
            parameter_values={},
            created_by="test-suite",
        )


def test_create_promoted_champion_refuses_without_an_existing_champion() -> None:
    with pytest.raises(ChampionError, match="no existing champion"):
        create_promoted_champion(
            strategy_id=_strategy_id(),
            strategy_version="v1",
            parameter_values={"FP-9001": DecimalValue.from_str("0.55")},
            source_challenger_id="nonexistent-challenger",
            created_by="test-suite",
        )


def test_champion_is_never_mutated_only_replaced_by_a_new_row() -> None:
    strategy_id = _strategy_id()
    first = seed_initial_champion(
        strategy_id=strategy_id,
        strategy_version="v1",
        parameter_values={"FP-9001": DecimalValue.from_str("0.40")},
        created_by="test-suite",
    )
    second = create_promoted_champion(
        strategy_id=strategy_id,
        strategy_version="v1",
        parameter_values={"FP-9001": DecimalValue.from_str("0.55")},
        source_challenger_id="fake-challenger-id",
        created_by="researcher-a",
    )
    assert second.champion_number == 2
    assert second.source == "promoted_from_challenger"
    assert second.source_challenger_id == "fake-challenger-id"

    # The first champion's own row is untouched — still retrievable,
    # still reporting its original value.
    reloaded_first = get_champion(first.champion_id)
    assert (
        reloaded_first.parameter_values["FP-9001"].to_decimal()
        == DecimalValue.from_str("0.40").to_decimal()
    )

    current = get_current_champion(strategy_id)
    assert current.champion_id == second.champion_id


def test_list_champions_for_strategy_returns_every_champion_in_order() -> None:
    strategy_id = _strategy_id()
    first = seed_initial_champion(
        strategy_id=strategy_id,
        strategy_version="v1",
        parameter_values={"FP-9001": DecimalValue.from_str("0.40")},
        created_by="test-suite",
    )
    second = create_promoted_champion(
        strategy_id=strategy_id,
        strategy_version="v1",
        parameter_values={"FP-9001": DecimalValue.from_str("0.55")},
        source_challenger_id="fake-challenger-id",
        created_by="researcher-a",
    )
    lineage = list_champions_for_strategy(strategy_id)
    assert [c.champion_id for c in lineage] == [first.champion_id, second.champion_id]


def test_get_current_champion_raises_for_unknown_strategy() -> None:
    with pytest.raises(LookupError):
        get_current_champion(_strategy_id())


def test_champion_fingerprint_is_deterministic_over_key_order() -> None:
    strategy_id = _strategy_id()
    champion = seed_initial_champion(
        strategy_id=strategy_id,
        strategy_version="v1",
        parameter_values={
            "FP-9001": DecimalValue.from_str("0.40"),
            "FP-9002": DecimalValue.from_str("1.5"),
        },
        created_by="test-suite",
    )
    reloaded = get_champion(champion.champion_id)
    assert reloaded.fingerprint == champion.fingerprint

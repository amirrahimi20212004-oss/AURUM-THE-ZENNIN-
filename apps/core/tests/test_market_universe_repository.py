"""`market_universe.repository` tests. Requires a real Postgres with
migrations applied.
"""

from datetime import UTC, datetime
from decimal import Decimal
from uuid import uuid4

import pytest

from aurum_core.market_universe.events import record_relationship_event
from aurum_core.market_universe.repository import (
    DuplicateMarketError,
    DuplicateRelationshipError,
    assemble_market,
    assemble_relationship,
    find_market_by_symbol,
    insert_market,
    insert_relationship,
    list_by_market,
    list_by_min_confidence,
    list_by_relationship_type,
    list_by_status,
    list_markets,
    list_markets_by_asset_class,
    list_markets_by_currency,
    list_markets_by_exchange,
    list_nearing_decay,
    list_recently_validated,
    list_relationships,
    list_relationships_by_asset_class,
)

_NOW = datetime.now(UTC)


def _id() -> str:
    return f"mu-repo-test-{uuid4().hex[:12]}"


def _symbol() -> str:
    return f"MU-REPO-{uuid4().hex[:10].upper()}"


def _insert_market(**overrides: object) -> str:
    market_id = str(overrides.pop("market_id", _id()))
    kwargs: dict[str, object] = {
        "market_id": market_id,
        "symbol": _symbol(),
        "name": "Test Market",
        "asset_class": "fx",
        "exchange": "FOREX",
        "currency": "USD",
        "country": "Global",
        "created_at": _NOW,
    }
    kwargs.update(overrides)
    insert_market(**kwargs)  # type: ignore[arg-type]
    return market_id


def test_insert_market_creates_row_with_no_events_yet() -> None:
    market_id = _id()
    symbol = _symbol()
    insert_market(
        market_id=market_id,
        symbol=symbol,
        name="Gold Spot",
        asset_class="commodity",
        exchange="FOREX",
        currency="USD",
        country="Global",
        sector="Metals",
        industry="Precious Metals",
        created_at=_NOW,
    )
    market = assemble_market(market_id)
    assert market.symbol == symbol
    assert market.status == "active"
    assert market.sector == "Metals"
    assert market.industry == "Precious Metals"


def test_insert_market_rejects_duplicate_market_id() -> None:
    market_id = _id()
    insert_market(
        market_id=market_id,
        symbol=_symbol(),
        name="a",
        asset_class="fx",
        exchange="FOREX",
        currency="USD",
        country="Global",
        created_at=_NOW,
    )
    with pytest.raises(DuplicateMarketError):
        insert_market(
            market_id=market_id,
            symbol=_symbol(),
            name="b",
            asset_class="fx",
            exchange="FOREX",
            currency="USD",
            country="Global",
            created_at=_NOW,
        )


def test_insert_market_rejects_blank_symbol() -> None:
    with pytest.raises(ValueError, match="symbol"):
        insert_market(
            market_id=_id(),
            symbol="  ",
            name="a",
            asset_class="fx",
            exchange="FOREX",
            currency="USD",
            country="Global",
            created_at=_NOW,
        )


def test_insert_market_rejects_naive_datetime() -> None:
    with pytest.raises(ValueError, match="created_at"):
        insert_market(
            market_id=_id(),
            symbol=_symbol(),
            name="a",
            asset_class="fx",
            exchange="FOREX",
            currency="USD",
            country="Global",
            created_at=datetime(2024, 1, 1),
        )


def test_assemble_market_unknown_id_raises() -> None:
    with pytest.raises(LookupError):
        assemble_market(_id())


def test_find_market_by_symbol_normalizes_case() -> None:
    market_id = _id()
    symbol = _symbol()
    insert_market(
        market_id=market_id,
        symbol=symbol,
        name="a",
        asset_class="fx",
        exchange="FOREX",
        currency="USD",
        country="Global",
        created_at=_NOW,
    )
    found = find_market_by_symbol(symbol.lower())
    assert found is not None
    assert found.market_id == market_id


def test_find_market_by_symbol_unknown_returns_none() -> None:
    assert find_market_by_symbol(_symbol()) is None


def test_list_markets_includes_created_market() -> None:
    market_id = _insert_market()
    assert market_id in {m.market_id for m in list_markets()}


def test_list_markets_by_asset_class_filters() -> None:
    marker = f"asset-class-{uuid4().hex[:8]}"
    market_id = _insert_market(asset_class=marker)
    found = list_markets_by_asset_class(marker)
    assert [m.market_id for m in found] == [market_id]


def test_list_markets_by_exchange_filters() -> None:
    marker = f"exchange-{uuid4().hex[:8]}"
    market_id = _insert_market(exchange=marker)
    found = list_markets_by_exchange(marker)
    assert [m.market_id for m in found] == [market_id]


def test_list_markets_by_currency_filters() -> None:
    marker = f"currency-{uuid4().hex[:8]}"
    market_id = _insert_market(currency=marker)
    found = list_markets_by_currency(marker)
    assert [m.market_id for m in found] == [market_id]


def test_insert_relationship_rejects_duplicate_id() -> None:
    market_a = _insert_market()
    market_b = _insert_market()
    relationship_id = _id()
    insert_relationship(
        relationship_id=relationship_id,
        market_a_id=market_a,
        market_b_id=market_b,
        relationship_type="correlation",
        discovered_at=_NOW,
    )
    with pytest.raises(DuplicateRelationshipError):
        insert_relationship(
            relationship_id=relationship_id,
            market_a_id=market_a,
            market_b_id=market_b,
            relationship_type="correlation",
            discovered_at=_NOW,
        )


def test_insert_relationship_rejects_blank_type() -> None:
    market_a = _insert_market()
    market_b = _insert_market()
    with pytest.raises(ValueError, match="relationship_type"):
        insert_relationship(
            relationship_id=_id(),
            market_a_id=market_a,
            market_b_id=market_b,
            relationship_type=" ",
            discovered_at=_NOW,
        )


def test_assemble_relationship_unknown_id_raises() -> None:
    with pytest.raises(LookupError):
        assemble_relationship(_id())


def test_status_and_scores_resolve_from_latest_event() -> None:
    market_a = _insert_market()
    market_b = _insert_market()
    relationship_id = _id()
    insert_relationship(
        relationship_id=relationship_id,
        market_a_id=market_a,
        market_b_id=market_b,
        relationship_type="correlation",
        discovered_at=_NOW,
    )
    record_relationship_event(
        relationship_id=relationship_id,
        kind="DISCOVERED",
        payload={"confidence_score": "0.4"},
        recorded_at=_NOW,
    )
    relationship = assemble_relationship(relationship_id)
    assert relationship.status == "discovered"
    assert relationship.confidence_score == Decimal("0.4")
    assert relationship.last_validated_at is None

    record_relationship_event(
        relationship_id=relationship_id,
        kind="VALIDATED",
        payload={"confidence_score": "0.6", "stability_score": "0.5"},
        recorded_at=_NOW,
    )
    relationship = assemble_relationship(relationship_id)
    assert relationship.status == "validated"
    assert relationship.confidence_score == Decimal("0.6")
    assert relationship.stability_score == Decimal("0.5")
    assert relationship.last_validated_at is not None

    record_relationship_event(
        relationship_id=relationship_id,
        kind="ACTIVATED",
        payload={"activated_by": "tester"},
        recorded_at=_NOW,
    )
    assert assemble_relationship(relationship_id).status == "active"

    record_relationship_event(
        relationship_id=relationship_id,
        kind="WEAKENED",
        payload={"stability_score": "0.2"},
        recorded_at=_NOW,
    )
    relationship = assemble_relationship(relationship_id)
    assert relationship.status == "weakening"
    assert relationship.stability_score == Decimal("0.2")

    record_relationship_event(
        relationship_id=relationship_id,
        kind="DECAYED",
        payload={"stability_score": "0.05"},
        recorded_at=_NOW,
    )
    assert assemble_relationship(relationship_id).status == "decayed"

    record_relationship_event(
        relationship_id=relationship_id,
        kind="RETIRED",
        payload={"reason": "stale"},
        recorded_at=_NOW,
    )
    assert assemble_relationship(relationship_id).status == "retired"


def test_evidence_attached_event_never_changes_status() -> None:
    market_a = _insert_market()
    market_b = _insert_market()
    relationship_id = _id()
    insert_relationship(
        relationship_id=relationship_id,
        market_a_id=market_a,
        market_b_id=market_b,
        relationship_type="correlation",
        discovered_at=_NOW,
    )
    record_relationship_event(
        relationship_id=relationship_id,
        kind="EVIDENCE_ATTACHED",
        payload={
            "references": [
                {
                    "kind": "hypothesis_engine",
                    "reference_id": "hyp-1",
                    "description": None,
                }
            ]
        },
        recorded_at=_NOW,
    )
    relationship = assemble_relationship(relationship_id)
    assert relationship.status == "discovered"
    assert len(relationship.evidence_references) == 1


def test_reviewed_event_never_changes_status() -> None:
    market_a = _insert_market()
    market_b = _insert_market()
    relationship_id = _id()
    insert_relationship(
        relationship_id=relationship_id,
        market_a_id=market_a,
        market_b_id=market_b,
        relationship_type="correlation",
        discovered_at=_NOW,
    )
    record_relationship_event(
        relationship_id=relationship_id,
        kind="VALIDATED",
        payload={"confidence_score": "0.5"},
        recorded_at=_NOW,
    )
    record_relationship_event(
        relationship_id=relationship_id,
        kind="REVIEWED",
        payload={"confidence_score": "0.9"},
        recorded_at=_NOW,
    )
    relationship = assemble_relationship(relationship_id)
    assert relationship.status == "validated"
    assert relationship.confidence_score == Decimal("0.9")


def test_list_by_market_filters() -> None:
    market_a = _insert_market()
    market_b = _insert_market()
    relationship_id = _id()
    insert_relationship(
        relationship_id=relationship_id,
        market_a_id=market_a,
        market_b_id=market_b,
        relationship_type="correlation",
        discovered_at=_NOW,
    )
    found_a = list_by_market(market_a)
    found_b = list_by_market(market_b)
    assert [r.relationship_id for r in found_a] == [relationship_id]
    assert [r.relationship_id for r in found_b] == [relationship_id]


def test_list_by_relationship_type_filters() -> None:
    marker = f"type-{uuid4().hex[:8]}"
    market_a = _insert_market()
    market_b = _insert_market()
    relationship_id = _id()
    insert_relationship(
        relationship_id=relationship_id,
        market_a_id=market_a,
        market_b_id=market_b,
        relationship_type=marker,
        discovered_at=_NOW,
    )
    found = list_by_relationship_type(marker)
    assert [r.relationship_id for r in found] == [relationship_id]


def test_list_by_status_filters() -> None:
    market_a = _insert_market()
    market_b = _insert_market()
    discovered_id = _id()
    insert_relationship(
        relationship_id=discovered_id,
        market_a_id=market_a,
        market_b_id=market_b,
        relationship_type="correlation",
        discovered_at=_NOW,
    )
    validated_id = _id()
    insert_relationship(
        relationship_id=validated_id,
        market_a_id=market_a,
        market_b_id=market_b,
        relationship_type="correlation",
        discovered_at=_NOW,
    )
    record_relationship_event(
        relationship_id=validated_id, kind="VALIDATED", payload={}, recorded_at=_NOW
    )

    marker_ids = {discovered_id, validated_id}
    discovered_only = [
        r for r in list_by_status("discovered") if r.relationship_id in marker_ids
    ]
    assert [r.relationship_id for r in discovered_only] == [discovered_id]

    validated_only = [
        r for r in list_by_status("validated") if r.relationship_id in marker_ids
    ]
    assert [r.relationship_id for r in validated_only] == [validated_id]


def test_list_by_min_confidence_filters() -> None:
    market_a = _insert_market()
    market_b = _insert_market()
    relationship_id = _id()
    insert_relationship(
        relationship_id=relationship_id,
        market_a_id=market_a,
        market_b_id=market_b,
        relationship_type="correlation",
        discovered_at=_NOW,
    )
    record_relationship_event(
        relationship_id=relationship_id,
        kind="DISCOVERED",
        payload={"confidence_score": "0.8"},
        recorded_at=_NOW,
    )
    assert relationship_id in {
        r.relationship_id for r in list_by_min_confidence(Decimal("0.5"))
    }
    assert relationship_id not in {
        r.relationship_id for r in list_by_min_confidence(Decimal("0.9"))
    }


def test_list_relationships_by_asset_class_resolves_market_side() -> None:
    marker = f"asset-class-rel-{uuid4().hex[:8]}"
    market_a = _insert_market(asset_class=marker)
    market_b = _insert_market()
    relationship_id = _id()
    insert_relationship(
        relationship_id=relationship_id,
        market_a_id=market_a,
        market_b_id=market_b,
        relationship_type="correlation",
        discovered_at=_NOW,
    )
    found = list_relationships_by_asset_class(marker)
    assert relationship_id in {r.relationship_id for r in found}


def test_list_nearing_decay_is_weakening_status_only() -> None:
    market_a = _insert_market()
    market_b = _insert_market()
    relationship_id = _id()
    insert_relationship(
        relationship_id=relationship_id,
        market_a_id=market_a,
        market_b_id=market_b,
        relationship_type="correlation",
        discovered_at=_NOW,
    )
    record_relationship_event(
        relationship_id=relationship_id, kind="VALIDATED", payload={}, recorded_at=_NOW
    )
    record_relationship_event(
        relationship_id=relationship_id, kind="ACTIVATED", payload={}, recorded_at=_NOW
    )
    record_relationship_event(
        relationship_id=relationship_id, kind="WEAKENED", payload={}, recorded_at=_NOW
    )
    assert relationship_id in {r.relationship_id for r in list_nearing_decay()}


def test_list_recently_validated_filters_by_cutoff() -> None:
    market_a = _insert_market()
    market_b = _insert_market()
    relationship_id = _id()
    insert_relationship(
        relationship_id=relationship_id,
        market_a_id=market_a,
        market_b_id=market_b,
        relationship_type="correlation",
        discovered_at=_NOW,
    )
    record_relationship_event(
        relationship_id=relationship_id, kind="VALIDATED", payload={}, recorded_at=_NOW
    )
    assert relationship_id in {r.relationship_id for r in list_recently_validated(_NOW)}

    future_cutoff = datetime(2999, 1, 1, tzinfo=UTC)
    assert relationship_id not in {
        r.relationship_id for r in list_recently_validated(future_cutoff)
    }


def test_list_relationships_with_no_filters_includes_created_relationship() -> None:
    market_a = _insert_market()
    market_b = _insert_market()
    relationship_id = _id()
    insert_relationship(
        relationship_id=relationship_id,
        market_a_id=market_a,
        market_b_id=market_b,
        relationship_type="correlation",
        discovered_at=_NOW,
    )
    assert relationship_id in {r.relationship_id for r in list_relationships()}

"""`shadow.comparison` tests (`docs/19` §6; ADR-0013 Part F): historical
comparison persists only references (sample ids, feature distances,
dataset/snapshot references) — never a probability or win-rate claim.
Requires a real Postgres with migrations applied.
"""

from datetime import UTC, datetime
from decimal import Decimal
from uuid import uuid4

from aurum_core.research.similarity import HistoricalSample, SimilarityQuery
from aurum_core.shadow.comparison import record_historical_comparison
from aurum_core.shadow.events import list_shadow_events
from aurum_core.shadow.session import start_shadow_session

_AT = datetime(2026, 1, 8, 0, 0, tzinfo=UTC)


def _new_session_id() -> str:
    session = start_shadow_session(
        provider="fixture",
        instrument=f"XAU/USD-COMPARISON-{uuid4().hex[:8]}",
        strategy_versions={"fixture-strategy": "v1"},
        feature_engine_version="fe-v1",
        feature_vector_schema_version="fv-v3",
        risk_profile_version=f"test-{uuid4().hex[:8]}",
        validation_gates_version="gates-v1-research-defaults",
        promotion_logic_version="v1",
        system_version="aurum-core-v1",
        application_commit_hash="deadbeef",
        start_time=_AT,
    )
    return session.session_id


def test_record_historical_comparison_persists_only_references_no_probability() -> None:
    session_id = _new_session_id()
    query = SimilarityQuery(
        strategy_id="strat-a",
        regime="trend",
        session="london",
        volatility_class="normal",
        feature_vector={"atr": Decimal("1.0")},
    )
    pool = [
        HistoricalSample(
            sample_id="s1",
            strategy_id="strat-a",
            regime="trend",
            session="london",
            volatility_class="normal",
            feature_vector={"atr": Decimal("1.05")},
            dataset_reference="ds1",
            snapshot_reference="snap1",
        ),
        HistoricalSample(
            sample_id="s2",
            strategy_id="strat-a",
            regime="trend",
            session="london",
            volatility_class="normal",
            feature_vector={"atr": Decimal("3.00")},
            dataset_reference="ds1",
            snapshot_reference="snap1",
        ),
    ]
    result = record_historical_comparison(
        session_id=session_id,
        correlation_id="corr-1",
        query=query,
        pool=pool,
        at=_AT,
    )
    assert result.historical_sample_count == 2

    events = list_shadow_events(session_id, kind="historical_comparison")
    assert len(events) == 1
    payload = events[0].payload
    assert payload["strategy_id"] == "strat-a"
    assert payload["regime"] == "trend"
    assert payload["historical_sample_count"] == 2
    forbidden_keys = {
        "probability",
        "win_rate",
        "expected_value",
        "edge",
        "confidence",
    }
    assert forbidden_keys.isdisjoint(payload.keys())
    for match in payload["matches"]:
        assert set(match.keys()) == {
            "sample_id",
            "feature_distance",
            "dataset_reference",
            "snapshot_reference",
        }
        assert forbidden_keys.isdisjoint(match.keys())


def test_record_historical_comparison_respects_max_matches() -> None:
    session_id = _new_session_id()
    query = SimilarityQuery(
        strategy_id="strat-a",
        regime="trend",
        session="london",
        volatility_class="normal",
        feature_vector={"atr": Decimal("1.0")},
    )
    pool = [
        HistoricalSample(
            sample_id=f"s{i}",
            strategy_id="strat-a",
            regime="trend",
            session="london",
            volatility_class="normal",
            feature_vector={"atr": Decimal(str(i))},
            dataset_reference="ds1",
            snapshot_reference="snap1",
        )
        for i in range(5)
    ]
    result = record_historical_comparison(
        session_id=session_id,
        correlation_id="corr-2",
        query=query,
        pool=pool,
        at=_AT,
        max_matches=2,
    )
    assert len(result.matches) <= 2
    events = list_shadow_events(session_id, kind="historical_comparison")
    assert len(events[0].payload["matches"]) <= 2

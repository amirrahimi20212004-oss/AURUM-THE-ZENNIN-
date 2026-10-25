"""`research_runner.runner.run_campaign` -- fail-closed behaviour at
every stage (task requirement 1) and one full happy-path integration
test through the real pipeline (mocked LSE HTTP only -- every other
stage is the real, unmodified primitive; no real network call is ever
made, mirroring `test_marketdata_dataset_vendor_lse.py`'s own
established mocking convention). Requires a real Postgres with
migrations applied.
"""

import urllib.request
from datetime import UTC, datetime, timedelta
from typing import Any, Literal
from unittest.mock import patch
from uuid import uuid4

import pytest

from aurum_core.marketdata.instrument_registry import (
    InstrumentMetadata,
    register_instrument_metadata,
)
from aurum_core.research_runner import (
    CampaignNotFoundError,
    ResearchRunnerStageError,
    register_campaign,
    run_campaign,
)
from aurum_core.research_runner.db import session_scope
from aurum_core.research_runner.models import ResearchRunEventRow, ResearchRunRow
from support.verified_candles import prepare_verified_candles


def _register_campaign(
    campaign_id: str, *, window_days: int = 14, inputs: dict[str, Any] | None = None
) -> None:
    register_campaign(
        campaign_id=campaign_id,
        name="Runner Test Campaign",
        purpose="unit test",
        inputs=inputs if inputs is not None else {},
        outputs={},
        assumptions={},
        required_datasets={"window_days": window_days},
        generated_reports={},
        success_criteria={},
        created_by="test-suite",
        created_at=datetime.now(UTC),
    )


def _events_for(run_id: str) -> list[ResearchRunEventRow]:
    with session_scope() as session:
        return (
            session.query(ResearchRunEventRow)
            .filter(ResearchRunEventRow.run_id == run_id)
            .order_by(ResearchRunEventRow.id)
            .all()
        )


def test_run_campaign_raises_for_unregistered_campaign() -> None:
    with pytest.raises(CampaignNotFoundError):
        run_campaign(
            campaign_id=f"never-registered-{uuid4().hex[:8]}", as_of=datetime.now(UTC)
        )


def test_run_campaign_fails_closed_on_malformed_manifest_and_tracks_it() -> None:
    campaign_id = f"test-runner-malformed-{uuid4().hex[:8]}"
    _register_campaign(campaign_id, inputs={})  # missing instrument/timeframe/etc.

    with pytest.raises(ResearchRunnerStageError, match="missing required key"):
        run_campaign(campaign_id=campaign_id, as_of=datetime.now(UTC))

    with session_scope() as session:
        runs = (
            session.query(ResearchRunRow)
            .filter(ResearchRunRow.campaign_id == campaign_id)
            .all()
        )
    assert len(runs) == 1
    assert runs[0].outcome == "failed"
    assert runs[0].failed_stage == "manifest_validation"


def test_run_campaign_skips_cleanly_when_not_ready_no_live_credential_needed() -> None:
    """The readiness gate runs *before* the live-credential-requiring
    import stage -- a not-ready campaign never needs
    `AURUM_MARKETDATA_LSE_API_KEY` at all."""
    instrument = f"TEST-RUNNER-NOTREADY-{uuid4().hex[:8]}"
    campaign_id = f"test-runner-notready-{uuid4().hex[:8]}"
    _register_campaign(
        campaign_id,
        window_days=1,
        inputs={
            "instrument": instrument,
            "asset_class": "forex",
            "timeframe": "1h",
            "source_dataset_id": "test-ds",
            "source_revision": "rev-1",
        },
    )
    # No candles seeded at all for this instrument -- 0/600.

    outcome = run_campaign(campaign_id=campaign_id, as_of=datetime.now(UTC))
    assert outcome.outcome == "skipped_not_ready"
    assert outcome.pipeline_result is None
    assert not outcome.readiness.ready

    events = _events_for(outcome.run_id)
    kinds_and_stages = [(e.kind, e.payload.get("stage")) for e in events]
    assert ("StageSkipped", "readiness_check") in kinds_and_stages
    # import_certify must never have started.
    assert ("StageStarted", "import_certify") not in kinds_and_stages


def test_run_campaign_fails_closed_without_live_lse_credential(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    instrument = f"TEST-RUNNER-NOKEY-{uuid4().hex[:8]}"
    campaign_id = f"test-runner-nokey-{uuid4().hex[:8]}"
    window_start = datetime(2026, 5, 1, 0, 0, tzinfo=UTC)
    prepare_verified_candles(
        instrument,
        window_start - timedelta(hours=620),
        window_start,
        target_timeframe="1h",
    )
    _register_campaign(
        campaign_id,
        window_days=1,
        inputs={
            "instrument": instrument,
            "asset_class": "forex",
            "timeframe": "1h",
            "source_dataset_id": "test-ds",
            "source_revision": "rev-1",
        },
    )

    import aurum_core.common.config as config_module

    config_module.get_settings.cache_clear()
    monkeypatch.delenv("AURUM_MARKETDATA_LSE_API_KEY", raising=False)

    with pytest.raises(ResearchRunnerStageError, match="AURUM_MARKETDATA_LSE_API_KEY"):
        run_campaign(campaign_id=campaign_id, as_of=window_start + timedelta(days=1))
    config_module.get_settings.cache_clear()

    with session_scope() as session:
        runs = (
            session.query(ResearchRunRow)
            .filter(ResearchRunRow.campaign_id == campaign_id)
            .all()
        )
    assert len(runs) == 1
    assert runs[0].failed_stage == "import_certify"


# ---------------------------------------------------------------------------
# Full happy-path integration test: mocked LSE HTTP, every other stage real.
# ---------------------------------------------------------------------------


def _candle_row(ts: str, symbol: str, o: str, h: str, lo: str, c: str) -> str:
    return (
        f'{{"ts": "{ts}", "symbol": "{symbol}", "open": {o}, "high": {h}, '
        f'"low": {lo}, "close": {c}, "volume": "1000"}}'
    )


def _page(rows: list[str]) -> bytes:
    return ("[" + ",".join(rows) + "]").encode("utf-8")


class _FakeResponse:
    def __init__(self, body: bytes) -> None:
        self._body = body

    def read(self) -> bytes:
        return self._body

    def __enter__(self) -> "_FakeResponse":
        return self

    def __exit__(self, *exc: object) -> Literal[False]:
        return False


def test_run_campaign_completes_the_full_real_pipeline_with_mocked_lse_http(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Proves the eight stages actually chain end-to-end through the
    real `marketdata`/`intelligence`/`research` primitives. The *only*
    mock is the LSE HTTP layer (`urllib.request.urlopen`) -- integrity
    verification, candle building, certification, feature generation,
    regime classification, the validation report, and evidence
    persistence are all the real, unmodified code paths."""
    canonical = f"TEST/RUNNER-HAPPY-{uuid4().hex[:8]}"
    symbol = f"SYM{uuid4().hex[:8]}"
    register_instrument_metadata(
        InstrumentMetadata(
            canonical_symbol=canonical,
            metadata_version="v-test-1",
            asset_class="forex",
            series_type="cash_session",
            base_currency=None,
            quote_currency=None,
            price_precision=None,
            tick_size=None,
            trading_timezone=None,
            session_calendar_ref=None,
            weekend_rule=None,
            dst_behavior=None,
            expected_timeframes=("1h",),
            volume_semantics="unknown",
            bid_ask_available=None,
            provider_symbol_map={"london_strategic_edge": symbol},
            requires_provider_verification=True,
            verification_notes="test fixture",
        )
    )

    window_start = datetime(
        2026, 5, 4, 0, 0, tzinfo=UTC
    )  # a Monday: no weekly closure inside
    window_end = window_start + timedelta(hours=24)
    prepare_verified_candles(
        canonical,
        window_start - timedelta(hours=620),
        window_start,
        target_timeframe="1h",
    )

    rows = []
    price = 1.1000
    ts = window_start
    while ts < window_end:
        rows.append(
            _candle_row(
                ts.strftime("%Y-%m-%d %H:%M:%S.%f"),
                symbol,
                f"{price:.4f}",
                f"{price + 0.001:.4f}",
                f"{price - 0.001:.4f}",
                f"{price + 0.0005:.4f}",
            )
        )
        ts += timedelta(hours=1)

    campaign_id = f"test-runner-happy-{uuid4().hex[:8]}"
    _register_campaign(
        campaign_id,
        window_days=1,
        inputs={
            "instrument": canonical,
            "asset_class": "forex",
            "timeframe": "1h",
            "source_dataset_id": "test-happy-ds",
            "source_revision": "rev-1",
        },
    )

    import aurum_core.common.config as config_module

    monkeypatch.setenv("AURUM_MARKETDATA_LSE_API_KEY", "test-key")
    config_module.get_settings.cache_clear()
    try:
        with patch.object(
            urllib.request, "urlopen", side_effect=[_FakeResponse(_page(rows))]
        ):
            outcome = run_campaign(campaign_id=campaign_id, as_of=window_end)
    finally:
        config_module.get_settings.cache_clear()

    assert outcome.outcome == "completed"
    assert outcome.pipeline_result is not None
    assert outcome.pipeline_result.evaluation_count > 0
    assert outcome.pipeline_result.integrity_report.new_state == "verified"
    assert outcome.pipeline_result.dataset_certification.certification_status in (
        "CERTIFIED",
        "CERTIFIED_WITH_WARNINGS",
    )
    assert outcome.pipeline_result.evidence_id

    events = _events_for(outcome.run_id)
    completed_stages = [
        e.payload["stage"] for e in events if e.kind == "StageCompleted"
    ]
    assert completed_stages == [
        "manifest_validation",
        "readiness_check",
        "import_certify",
        "build_candles",
        "integrity_verification",
        "feature_regime_generation",
        "validation_report",
        "research_metrics",
        "persist_evidence",
    ]

    with session_scope() as session:
        run_row = session.get(ResearchRunRow, outcome.run_id)
    assert run_row is not None
    assert run_row.outcome == "completed"

"""Tests for `dataset_vendor_lse` (Milestone 23 + ADR-0024: the London
Strategic Edge adapter). Every test here uses mocked HTTP responses — no
real network call is ever made, except the one clearly-labelled, opt-in
live smoke test at the bottom of this file, which is skipped unless both
`LSE_LIVE_SMOKE_TEST` and `LSE_API_KEY` are set in the environment, and
is never run automatically (not in this suite's default run, not in CI).
"""

import urllib.error
import urllib.request
import uuid
from datetime import UTC, datetime
from email.message import Message
from io import BytesIO
from typing import Any, Literal
from unittest.mock import patch

import pytest

from aurum_core.marketdata import dataset_vendor_lse
from aurum_core.marketdata.dataset_certification import (
    assert_dataset_promotable_for_research,
)
from aurum_core.marketdata.dataset_vendor_lse import (
    LSE_XAU_USD_NORMALIZATION_VERSION,
    LondonStrategicEdgeDatasetConfig,
    LondonStrategicEdgeStreamingNotImplementedError,
    LSERateLimitError,
    LSERequestError,
    fetch_candles,
    import_from_london_strategic_edge,
    open_stream,
)
from aurum_core.marketdata.instrument_registry import (
    InstrumentMetadata,
    register_instrument_metadata,
)
from aurum_core.marketdata.instrument_templates import register_v1_instrument_templates

_START = datetime(2026, 4, 27, 0, 0, tzinfo=UTC)
_END = datetime(2026, 4, 27, 1, 0, tzinfo=UTC)


def _unique(prefix: str) -> str:
    return f"{prefix}-{uuid.uuid4().hex[:12]}"


def _config(**overrides: object) -> LondonStrategicEdgeDatasetConfig:
    defaults: dict[str, object] = {
        "api_key": "test-key",
        "max_retries": 3,
        "retry_base_delay_seconds": 0.001,
        "retry_max_delay_seconds": 0.01,
    }
    defaults.update(overrides)
    return LondonStrategicEdgeDatasetConfig(**defaults)  # type: ignore[arg-type]


def _register_test_instrument(
    canonical: str, provider_symbol: str, *, asset_class: str = "forex"
) -> None:
    register_instrument_metadata(
        InstrumentMetadata(
            canonical_symbol=canonical,
            metadata_version="v-test-1",
            asset_class=asset_class,  # type: ignore[arg-type]
            series_type="cash_session",
            base_currency=None,
            quote_currency=None,
            price_precision=None,
            tick_size=None,
            trading_timezone=None,
            session_calendar_ref=None,
            weekend_rule=None,
            dst_behavior=None,
            expected_timeframes=("1m", "5m", "1h", "1d"),
            volume_semantics="unknown",
            bid_ask_available=None,
            provider_symbol_map={"london_strategic_edge": provider_symbol},
            requires_provider_verification=True,
            verification_notes="test fixture, unconfirmed by design",
        )
    )


def _candle_row(
    ts: str, symbol: str, o: str, h: str, lo: str, c: str, volume: str = "1000"
) -> str:
    return (
        f'{{"ts": "{ts}", "symbol": "{symbol}", "open": {o}, "high": {h}, '
        f'"low": {lo}, "close": {c}, "volume": {volume}}}'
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


def _http_error(code: int, *, retry_after: str | None = None) -> urllib.error.HTTPError:
    headers = Message()
    if retry_after is not None:
        headers.add_header("Retry-After", retry_after)
    return urllib.error.HTTPError(
        url="https://api.londonstrategicedge.com/vault/candles",
        code=code,
        msg="error",
        hdrs=headers,
        fp=BytesIO(b'{"detail": "error"}'),
    )


def _patch_urlopen(*side_effects: object) -> Any:
    return patch.object(urllib.request, "urlopen", side_effect=list(side_effects))


def _patch_sleep() -> Any:
    return patch.object(dataset_vendor_lse, "_sleep")


# ---------------------------------------------------------------------------
# Config validation
# ---------------------------------------------------------------------------


def test_config_rejects_empty_api_key() -> None:
    with pytest.raises(ValueError, match="api_key"):
        LondonStrategicEdgeDatasetConfig(api_key="")


def test_config_rejects_out_of_range_page_limit() -> None:
    with pytest.raises(ValueError, match="page_limit"):
        LondonStrategicEdgeDatasetConfig(api_key="k", page_limit=5001)
    with pytest.raises(ValueError, match="page_limit"):
        LondonStrategicEdgeDatasetConfig(api_key="k", page_limit=0)


def test_config_rejects_negative_max_retries() -> None:
    with pytest.raises(ValueError, match="max_retries"):
        LondonStrategicEdgeDatasetConfig(api_key="k", max_retries=-1)


# ---------------------------------------------------------------------------
# Single-page fetch, pagination
# ---------------------------------------------------------------------------


def test_single_page_fetch() -> None:
    canonical = _unique("TEST/SINGLE")
    symbol = _unique("SYM")
    _register_test_instrument(canonical, symbol)
    rows = _page(
        [
            _candle_row(
                "2026-04-27 00:00:00.000000",
                symbol,
                "1.1000",
                "1.1010",
                "1.0990",
                "1.1005",
            ),
            _candle_row(
                "2026-04-27 00:05:00.000000",
                symbol,
                "1.1005",
                "1.1015",
                "1.0995",
                "1.1010",
            ),
        ]
    )
    with _patch_urlopen(_FakeResponse(rows)):
        result = fetch_candles(
            _config(page_limit=5000),
            canonical_instrument=canonical,
            asset_class="forex",
            timeframe="5m",
            start=_START,
            end=_END,
            source_dataset_id="ds-1",
            source_revision="rev-1",
        )
    assert result.rows_read == 2
    assert len(result.accepted_bars) == 2
    assert result.rejected_rows == ()


def test_pagination_advances_cursor_past_last_bar() -> None:
    canonical = _unique("TEST/PAGED")
    symbol = _unique("SYM")
    _register_test_instrument(canonical, symbol)
    page1 = _page(
        [
            _candle_row(
                f"2026-04-27 00:{5 * i:02d}:00.000000",
                symbol,
                "1.1000",
                "1.1010",
                "1.0990",
                "1.1005",
            )
            for i in range(2)
        ]
    )
    page2 = _page(
        [
            _candle_row(
                "2026-04-27 00:10:00.000000",
                symbol,
                "1.1000",
                "1.1010",
                "1.0990",
                "1.1005",
            )
        ]
    )
    with _patch_urlopen(_FakeResponse(page1), _FakeResponse(page2)) as mock_urlopen:
        result = fetch_candles(
            _config(page_limit=2),
            canonical_instrument=canonical,
            asset_class="forex",
            timeframe="5m",
            start=_START,
            end=_END,
            source_dataset_id="ds-1",
            source_revision="rev-1",
        )
    assert result.rows_read == 3
    assert len(result.accepted_bars) == 3
    assert mock_urlopen.call_count == 2
    second_request = mock_urlopen.call_args_list[1].args[0]
    # page1's last bar is 00:05:00 -> next cursor is 00:05:01.
    assert "start=2026-04-27T00%3A05%3A01" in second_request.full_url


def test_empty_page_ends_pagination() -> None:
    canonical = _unique("TEST/EMPTY")
    symbol = _unique("SYM")
    _register_test_instrument(canonical, symbol)
    with _patch_urlopen(_FakeResponse(_page([]))):
        result = fetch_candles(
            _config(),
            canonical_instrument=canonical,
            asset_class="forex",
            timeframe="5m",
            start=_START,
            end=_END,
            source_dataset_id="ds-1",
            source_revision="rev-1",
        )
    assert result.rows_read == 0
    assert result.accepted_bars == ()


# ---------------------------------------------------------------------------
# Retry / backoff / rate-limit handling
# ---------------------------------------------------------------------------


def test_retries_on_429_with_retry_after_then_succeeds() -> None:
    canonical = _unique("TEST/RATELIMIT")
    symbol = _unique("SYM")
    _register_test_instrument(canonical, symbol)
    success = _FakeResponse(
        _page(
            [
                _candle_row(
                    "2026-04-27 00:00:00.000000", symbol, "1.1", "1.2", "1.0", "1.15"
                )
            ]
        )
    )
    with (
        _patch_urlopen(_http_error(429, retry_after="0.01"), success),
        _patch_sleep() as mock_sleep,
    ):
        result = fetch_candles(
            _config(),
            canonical_instrument=canonical,
            asset_class="forex",
            timeframe="5m",
            start=_START,
            end=_END,
            source_dataset_id="ds-1",
            source_revision="rev-1",
        )
    assert len(result.accepted_bars) == 1
    mock_sleep.assert_called_once()
    assert mock_sleep.call_args.args[0] == pytest.approx(0.01)


def test_retries_on_5xx_transient_then_succeeds() -> None:
    canonical = _unique("TEST/5XX")
    symbol = _unique("SYM")
    _register_test_instrument(canonical, symbol)
    success = _FakeResponse(
        _page(
            [
                _candle_row(
                    "2026-04-27 00:00:00.000000", symbol, "1.1", "1.2", "1.0", "1.15"
                )
            ]
        )
    )
    with _patch_urlopen(_http_error(503), success), _patch_sleep():
        result = fetch_candles(
            _config(),
            canonical_instrument=canonical,
            asset_class="forex",
            timeframe="5m",
            start=_START,
            end=_END,
            source_dataset_id="ds-1",
            source_revision="rev-1",
        )
    assert len(result.accepted_bars) == 1


def test_rate_limit_error_raised_after_exhausted_retries() -> None:
    canonical = _unique("TEST/EXHAUSTED")
    symbol = _unique("SYM")
    _register_test_instrument(canonical, symbol)
    errors = [_http_error(429) for _ in range(4)]  # max_retries=3 -> 4th attempt raises
    with _patch_urlopen(*errors), _patch_sleep(), pytest.raises(LSERateLimitError):
        fetch_candles(
            _config(max_retries=3),
            canonical_instrument=canonical,
            asset_class="forex",
            timeframe="5m",
            start=_START,
            end=_END,
            source_dataset_id="ds-1",
            source_revision="rev-1",
        )


def test_non_retryable_4xx_raises_immediately_without_sleeping() -> None:
    canonical = _unique("TEST/BADREQ")
    symbol = _unique("SYM")
    _register_test_instrument(canonical, symbol)
    with (
        _patch_urlopen(_http_error(403)),
        _patch_sleep() as mock_sleep,
        pytest.raises(LSERequestError, match="403"),
    ):
        fetch_candles(
            _config(),
            canonical_instrument=canonical,
            asset_class="forex",
            timeframe="5m",
            start=_START,
            end=_END,
            source_dataset_id="ds-1",
            source_revision="rev-1",
        )
    mock_sleep.assert_not_called()


def test_transport_error_retried_then_raises_lse_request_error() -> None:
    canonical = _unique("TEST/TRANSPORT")
    symbol = _unique("SYM")
    _register_test_instrument(canonical, symbol)
    errors = [
        OSError("connection reset") for _ in range(3)
    ]  # max_retries=2 -> 3rd raises
    with _patch_urlopen(*errors), _patch_sleep(), pytest.raises(LSERequestError):
        fetch_candles(
            _config(max_retries=2),
            canonical_instrument=canonical,
            asset_class="forex",
            timeframe="5m",
            start=_START,
            end=_END,
            source_dataset_id="ds-1",
            source_revision="rev-1",
        )


# ---------------------------------------------------------------------------
# Decimal-at-the-boundary + XAU/USD-only normalization
# ---------------------------------------------------------------------------


def test_xau_usd_normalization_applied_to_noisy_values() -> None:
    register_v1_instrument_templates()
    rows = _page(
        [
            _candle_row(
                # A genuine bar observed during this milestone's live
                # investigation (ADR-0024): close carries visible
                # IEEE-754 float round-trip noise, high/low/open do not.
                "2026-04-27 00:00:00.000000",
                "XAU/USD",
                "4680.45",
                "4729.63",
                "4667.42",
                "4692.0599999999995",
            )
        ]
    )
    with _patch_urlopen(_FakeResponse(rows)):
        result = fetch_candles(
            _config(),
            canonical_instrument="XAU/USD",
            asset_class="metal",
            timeframe="5m",
            start=_START,
            end=_END,
            source_dataset_id=_unique("ds"),
            source_revision="rev-1",
        )
    (bar,) = result.accepted_bars
    assert bar.mid.low.as_decimal_string() == "4667.420"
    assert bar.mid.close.as_decimal_string() == "4692.060"
    assert bar.mid.open.as_decimal_string() == "4680.450"
    assert bar.mid.high.as_decimal_string() == "4729.630"


def test_non_gold_instrument_passes_through_unchanged_even_if_noisy() -> None:
    """Proves the normalization is scoped to XAU/USD only, per this
    milestone's explicit instruction — a synthetic noisy value on a
    non-gold instrument must never be rounded, regardless of how
    plausible rounding might look."""
    canonical = _unique("TEST/NONGOLD")
    symbol = _unique("SYM")
    _register_test_instrument(canonical, symbol)
    rows = _page(
        [
            _candle_row(
                "2026-04-27 00:00:00.000000",
                symbol,
                "1.10000000001",
                "1.20000000002",
                "1.00000000003",
                "1.15000000004",
            )
        ]
    )
    with _patch_urlopen(_FakeResponse(rows)):
        result = fetch_candles(
            _config(),
            canonical_instrument=canonical,
            asset_class="forex",
            timeframe="5m",
            start=_START,
            end=_END,
            source_dataset_id="ds-1",
            source_revision="rev-1",
        )
    (bar,) = result.accepted_bars
    # Exact, byte-for-byte preserved -- never rounded, never passed through
    # a Python float at any point (a float round-trip of this exact
    # string would not reliably reproduce it digit-for-digit).
    assert bar.mid.close.as_decimal_string() == "1.15000000004"
    assert bar.mid.open.as_decimal_string() == "1.10000000001"


def test_never_float_internally_exactness_proof() -> None:
    """A value with more significant digits than a float64 can represent
    exactly must still round-trip perfectly through this adapter --
    proof that `parse_float=Decimal` is genuinely wired in, not merely
    documented."""
    canonical = _unique("TEST/EXACT")
    symbol = _unique("SYM")
    _register_test_instrument(canonical, symbol)
    tricky = "1.123456789012345678"
    rows = _page(
        [
            _candle_row(
                "2026-04-27 00:00:00.000000", symbol, tricky, tricky, tricky, tricky
            )
        ]
    )
    with _patch_urlopen(_FakeResponse(rows)):
        result = fetch_candles(
            _config(),
            canonical_instrument=canonical,
            asset_class="forex",
            timeframe="5m",
            start=_START,
            end=_END,
            source_dataset_id="ds-1",
            source_revision="rev-1",
        )
    (bar,) = result.accepted_bars
    assert bar.mid.close.as_decimal_string() == tricky


# ---------------------------------------------------------------------------
# Malformed / mismatched rows
# ---------------------------------------------------------------------------


def test_malformed_vendor_row_rejected_not_crashed() -> None:
    canonical = _unique("TEST/MALFORMED")
    symbol = _unique("SYM")
    _register_test_instrument(canonical, symbol)
    bad_row = f'{{"ts": "2026-04-27 00:00:00.000000", "symbol": "{symbol}", "open": 1.1}}'  # missing high/low/close
    with _patch_urlopen(_FakeResponse(_page([bad_row]))):
        result = fetch_candles(
            _config(),
            canonical_instrument=canonical,
            asset_class="forex",
            timeframe="5m",
            start=_START,
            end=_END,
            source_dataset_id="ds-1",
            source_revision="rev-1",
        )
    assert result.accepted_bars == ()
    assert len(result.rejected_rows) == 1
    assert (
        result.rejected_rows[0].reason_code == dataset_vendor_lse.MALFORMED_VENDOR_ROW
    )


def test_vendor_row_symbol_mismatch_rejected() -> None:
    canonical = _unique("TEST/MISMATCH")
    symbol = _unique("SYM")
    other_symbol = _unique("OTHERSYM")
    _register_test_instrument(canonical, symbol)
    row = _candle_row(
        "2026-04-27 00:00:00.000000", other_symbol, "1.1", "1.2", "1.0", "1.15"
    )
    with _patch_urlopen(_FakeResponse(_page([row]))):
        result = fetch_candles(
            _config(),
            canonical_instrument=canonical,
            asset_class="forex",
            timeframe="5m",
            start=_START,
            end=_END,
            source_dataset_id="ds-1",
            source_revision="rev-1",
        )
    assert result.accepted_bars == ()
    assert (
        result.rejected_rows[0].reason_code == dataset_vendor_lse.MALFORMED_VENDOR_ROW
    )


def test_unregistered_instrument_raises_before_any_request() -> None:
    canonical = _unique("TEST/UNREGISTERED")
    with (
        _patch_urlopen() as mock_urlopen,
        pytest.raises(ValueError, match="no registered"),
    ):
        fetch_candles(
            _config(),
            canonical_instrument=canonical,
            asset_class="forex",
            timeframe="5m",
            start=_START,
            end=_END,
            source_dataset_id="ds-1",
            source_revision="rev-1",
        )
    mock_urlopen.assert_not_called()


def test_unsupported_timeframe_rejected_before_any_request() -> None:
    canonical = _unique("TEST/BADTIMEFRAME")
    symbol = _unique("SYM")
    _register_test_instrument(canonical, symbol)
    with (
        _patch_urlopen() as mock_urlopen,
        pytest.raises(ValueError, match="not supported"),
    ):
        fetch_candles(
            _config(),
            canonical_instrument=canonical,
            asset_class="forex",
            timeframe="3m",
            start=_START,
            end=_END,
            source_dataset_id="ds-1",
            source_revision="rev-1",
        )
    mock_urlopen.assert_not_called()


# ---------------------------------------------------------------------------
# Full integration into certify_dataset (real Postgres required)
# ---------------------------------------------------------------------------


def test_import_from_lse_certifies_as_real_market() -> None:
    register_v1_instrument_templates()
    rows = _page(
        [
            _candle_row(
                f"2026-04-27 00:{5 * i:02d}:00.000000",
                "XAU/USD",
                "4680.450",
                "4681.175",
                "4677.765",
                "4679.205",
            )
            for i in range(3)
        ]
    )
    with _patch_urlopen(_FakeResponse(rows)):
        report = import_from_london_strategic_edge(
            _config(),
            canonical_instrument="XAU/USD",
            asset_class="metal",
            timeframe="5m",
            start=_START,
            end=datetime(2026, 4, 27, 0, 15, tzinfo=UTC),
            source_dataset_id=_unique("ds"),
            source_revision="rev-1",
        )
    # Never CERTIFIED outright: this adapter always reports
    # volume_type="unknown" (undocumented vendor semantics, by design —
    # module docstring), which the certification cascade treats as a
    # soft issue (VOLUME_SEMANTICS_UNKNOWN) — still promotable, per
    # deliverable 11's guard, just not "zero issues" clean.
    assert report.certification_status == "CERTIFIED_WITH_WARNINGS"
    assert "VOLUME_SEMANTICS_UNKNOWN" in report.certification_reasons
    assert report.vendor_normalization == LSE_XAU_USD_NORMALIZATION_VERSION
    assert_dataset_promotable_for_research(
        certification_status=report.certification_status, source_origin="real_market"
    )


def test_import_from_lse_non_gold_has_no_vendor_normalization() -> None:
    canonical = _unique("TEST/NONORM")
    symbol = _unique("SYM")
    _register_test_instrument(canonical, symbol)
    rows = _page(
        [
            _candle_row(
                f"2026-04-27 00:{5 * i:02d}:00.000000",
                symbol,
                "1.1000",
                "1.1010",
                "1.0990",
                "1.1005",
            )
            for i in range(3)
        ]
    )
    with _patch_urlopen(_FakeResponse(rows)):
        report = import_from_london_strategic_edge(
            _config(),
            canonical_instrument=canonical,
            asset_class="forex",
            timeframe="5m",
            start=_START,
            end=datetime(2026, 4, 27, 0, 15, tzinfo=UTC),
            source_dataset_id="ds-1",
            source_revision="rev-1",
        )
    assert report.vendor_normalization is None


def test_import_from_lse_dry_run_writes_no_manifest() -> None:
    from sqlalchemy import select

    from aurum_core.marketdata.db import session_scope
    from aurum_core.marketdata.models import DatasetManifest

    canonical = _unique("TEST/DRYRUN")
    symbol = _unique("SYM")
    _register_test_instrument(canonical, symbol)
    rows = _page(
        [_candle_row("2026-04-27 00:00:00.000000", symbol, "1.1", "1.2", "1.0", "1.15")]
    )
    with _patch_urlopen(_FakeResponse(rows)):
        report = import_from_london_strategic_edge(
            _config(),
            canonical_instrument=canonical,
            asset_class="forex",
            timeframe="5m",
            start=_START,
            end=_END,
            source_dataset_id="ds-1",
            source_revision="rev-1",
            dry_run=True,
        )
    assert report.certification_status in ("CERTIFIED", "CERTIFIED_WITH_WARNINGS")
    with session_scope() as session:
        rows_found = (
            session.execute(
                select(DatasetManifest).where(
                    DatasetManifest.canonical_instrument == canonical
                )
            )
            .scalars()
            .all()
        )
    assert rows_found == []


# ---------------------------------------------------------------------------
# Streaming scaffolding
# ---------------------------------------------------------------------------


def test_open_stream_raises_not_implemented_no_network_call() -> None:
    with (
        _patch_urlopen() as mock_urlopen,
        pytest.raises(LondonStrategicEdgeStreamingNotImplementedError),
    ):
        open_stream(_config(), instruments=("XAU/USD",))
    mock_urlopen.assert_not_called()


# ---------------------------------------------------------------------------
# Opt-in-only live smoke test -- never automatic.
# ---------------------------------------------------------------------------


@pytest.mark.skipif(
    not (
        __import__("os").environ.get("LSE_LIVE_SMOKE_TEST")
        and __import__("os").environ.get("LSE_API_KEY")
    ),
    reason=(
        "opt-in only: set both LSE_LIVE_SMOKE_TEST=1 and LSE_API_KEY to run "
        "this against the real vendor. Never runs automatically or in CI."
    ),
)
def test_live_smoke_fetch_real_xau_usd_candle() -> None:  # pragma: no cover
    import os

    register_v1_instrument_templates()
    config = LondonStrategicEdgeDatasetConfig(api_key=os.environ["LSE_API_KEY"])
    result = fetch_candles(
        config,
        canonical_instrument="XAU/USD",
        asset_class="metal",
        timeframe="1d",
        start=datetime(2026, 4, 27, tzinfo=UTC),
        end=datetime(2026, 4, 28, tzinfo=UTC),
        source_dataset_id="live-smoke-test",
        source_revision="rev-1",
    )
    assert len(result.accepted_bars) >= 1

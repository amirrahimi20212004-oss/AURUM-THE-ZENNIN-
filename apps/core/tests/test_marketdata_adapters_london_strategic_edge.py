"""Real-adapter tests for `adapters.london_strategic_edge` (Milestone 65).

Every test here uses mocked HTTP responses — no real network call is ever
made, except the one clearly-labelled, opt-in live smoke test at the
bottom of this file, which is skipped unless both `LSE_LIVE_SMOKE_TEST`
and `LSE_API_KEY` are set in the environment, and is never run
automatically (not in this suite's default run, not in CI) — the exact
same convention `test_marketdata_dataset_vendor_lse.py` already
established.
"""

import os
import urllib.error
import urllib.request
import uuid
from datetime import UTC, datetime
from email.message import Message
from io import BytesIO
from pathlib import Path
from typing import Any, Literal
from unittest.mock import patch

import pytest

from aurum_core.marketdata._lse_http import LSERateLimitError, LSERequestError
from aurum_core.marketdata.adapters import london_strategic_edge
from aurum_core.marketdata.adapters.base import (
    SUPPORTED_TIMEFRAMES,
    HistoricalBar,
    VendorAdapterUnavailableError,
)
from aurum_core.marketdata.adapters.fixture import FixtureFileAdapter
from aurum_core.marketdata.adapters.london_strategic_edge import (
    LondonStrategicEdgeAdapter,
    LondonStrategicEdgeConfig,
)
from aurum_core.marketdata.instrument_registry import (
    InstrumentMetadata,
    register_instrument_metadata,
)
from aurum_core.marketdata.instrument_templates import register_v1_instrument_templates

_FIXTURE_DIR = Path(__file__).resolve().parent / "support" / "fixtures" / "marketdata"

_START = datetime(2026, 4, 27, 0, 0, tzinfo=UTC)
_END = datetime(2026, 4, 27, 1, 0, tzinfo=UTC)


def _unique(prefix: str) -> str:
    return f"{prefix}-{uuid.uuid4().hex[:12]}"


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
            expected_timeframes=("1m", "5m", "1h"),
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
    return patch.object(london_strategic_edge, "_sleep")


def _config(**overrides: object) -> LondonStrategicEdgeConfig:
    defaults: dict[str, object] = {
        "api_key": "test-key",
        "max_retries": 3,
        "retry_base_delay_seconds": 0.001,
        "retry_max_delay_seconds": 0.01,
    }
    defaults.update(overrides)
    return LondonStrategicEdgeConfig(**defaults)  # type: ignore[arg-type]


# ---------------------------------------------------------------------------
# Config validation
# ---------------------------------------------------------------------------


def test_config_allows_no_api_key() -> None:
    LondonStrategicEdgeConfig()  # must not raise — see module docstring


def test_config_rejects_blank_api_key() -> None:
    with pytest.raises(ValueError, match="api_key"):
        LondonStrategicEdgeConfig(api_key="   ")


def test_config_rejects_out_of_range_page_limit() -> None:
    with pytest.raises(ValueError, match="page_limit"):
        LondonStrategicEdgeConfig(api_key="k", page_limit=5001)


def test_config_rejects_negative_max_retries() -> None:
    with pytest.raises(ValueError, match="max_retries"):
        LondonStrategicEdgeConfig(api_key="k", max_retries=-1)


# ---------------------------------------------------------------------------
# Fail-closed without a key (no network call)
# ---------------------------------------------------------------------------


def test_fetch_raises_without_key_and_makes_no_network_call() -> None:
    adapter = LondonStrategicEdgeAdapter(LondonStrategicEdgeConfig())
    with (
        _patch_urlopen() as mock_urlopen,
        pytest.raises(VendorAdapterUnavailableError, match="api_key"),
    ):
        list(
            adapter.fetch_historical_bars(
                instrument="XAU/USD",
                resolution="1m",
                start=_START,
                end=_END,
            )
        )
    mock_urlopen.assert_not_called()


def test_fetch_rejects_unsupported_resolution() -> None:
    adapter = LondonStrategicEdgeAdapter(_config())
    with pytest.raises(ValueError, match="resolution"):
        list(
            adapter.fetch_historical_bars(
                instrument="XAU/USD", resolution="1w", start=_START, end=_END
            )
        )


def test_fetch_rejects_end_before_start() -> None:
    adapter = LondonStrategicEdgeAdapter(_config())
    with pytest.raises(ValueError, match="after"):
        list(
            adapter.fetch_historical_bars(
                instrument="XAU/USD", resolution="1m", start=_END, end=_START
            )
        )


def test_fetch_raises_for_unregistered_instrument() -> None:
    adapter = LondonStrategicEdgeAdapter(_config())
    unknown = _unique("NOT/REGISTERED")
    with pytest.raises(VendorAdapterUnavailableError, match="no registered"):
        list(
            adapter.fetch_historical_bars(
                instrument=unknown, resolution="1m", start=_START, end=_END
            )
        )


def test_fetch_raises_when_instrument_has_no_lse_symbol_mapping() -> None:
    canonical = _unique("TEST/NOMAP")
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
            expected_timeframes=("1m",),
            volume_semantics="unknown",
            bid_ask_available=None,
            provider_symbol_map={"some_other_vendor": "X"},
            requires_provider_verification=True,
            verification_notes="test fixture, unconfirmed by design",
        )
    )
    adapter = LondonStrategicEdgeAdapter(_config())
    with pytest.raises(VendorAdapterUnavailableError, match="provider_symbol_map"):
        list(
            adapter.fetch_historical_bars(
                instrument=canonical, resolution="1m", start=_START, end=_END
            )
        )


# ---------------------------------------------------------------------------
# Real fetch (mocked HTTP)
# ---------------------------------------------------------------------------


def test_fetch_returns_bars_with_string_prices_never_float() -> None:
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
    adapter = LondonStrategicEdgeAdapter(_config())
    with _patch_urlopen(_FakeResponse(rows)):
        bars = list(
            adapter.fetch_historical_bars(
                instrument=canonical, resolution="5m", start=_START, end=_END
            )
        )
    assert len(bars) == 2
    for bar in bars:
        assert isinstance(bar, HistoricalBar)
        assert bar.vendor == "london_strategic_edge"
        assert bar.instrument == canonical
        assert bar.resolution == "5m"
        assert isinstance(bar.open, str)
        assert isinstance(bar.high, str)
        assert isinstance(bar.low, str)
        assert isinstance(bar.close, str)
        assert isinstance(bar.volume, str)
    assert [bar.open_time for bar in bars] == sorted(bar.open_time for bar in bars)
    assert bars[0].open == "1.1000"


def test_fetch_paginates_across_multiple_pages() -> None:
    canonical = _unique("TEST/PAGED")
    symbol = _unique("SYM")
    _register_test_instrument(canonical, symbol)
    page1 = _page(
        [
            _candle_row(
                "2026-04-27 00:00:00.000000", symbol, "1.10", "1.11", "1.09", "1.10"
            )
        ]
    )
    page2 = _page(
        [
            _candle_row(
                "2026-04-27 00:05:00.000000", symbol, "1.10", "1.11", "1.09", "1.10"
            )
        ]
    )
    adapter = LondonStrategicEdgeAdapter(_config(page_limit=1))
    with _patch_urlopen(
        _FakeResponse(page1), _FakeResponse(page2), _FakeResponse(b"[]")
    ):
        bars = list(
            adapter.fetch_historical_bars(
                instrument=canonical, resolution="5m", start=_START, end=_END
            )
        )
    assert len(bars) == 2


def test_fetch_is_deterministic_across_calls() -> None:
    canonical = _unique("TEST/DETERMINISTIC")
    symbol = _unique("SYM")
    _register_test_instrument(canonical, symbol)
    rows = _page(
        [
            _candle_row(
                "2026-04-27 00:00:00.000000", symbol, "1.10", "1.11", "1.09", "1.10"
            )
        ]
    )
    adapter = LondonStrategicEdgeAdapter(_config())

    def _fetch() -> list[tuple[object, str, str]]:
        with _patch_urlopen(_FakeResponse(rows)):
            return [
                (b.open_time, b.open, b.close)
                for b in adapter.fetch_historical_bars(
                    instrument=canonical, resolution="5m", start=_START, end=_END
                )
            ]

    assert _fetch() == _fetch()


def test_fetch_propagates_rate_limit_error() -> None:
    canonical = _unique("TEST/RATELIMIT")
    symbol = _unique("SYM")
    _register_test_instrument(canonical, symbol)
    errors = [_http_error(429) for _ in range(4)]  # max_retries=3 -> 4th raises
    adapter = LondonStrategicEdgeAdapter(_config(max_retries=3))
    with _patch_urlopen(*errors), _patch_sleep(), pytest.raises(LSERateLimitError):
        list(
            adapter.fetch_historical_bars(
                instrument=canonical, resolution="5m", start=_START, end=_END
            )
        )


def test_fetch_raises_immediately_on_non_retryable_4xx() -> None:
    canonical = _unique("TEST/BADKEY")
    symbol = _unique("SYM")
    _register_test_instrument(canonical, symbol)
    adapter = LondonStrategicEdgeAdapter(_config())
    with (
        _patch_urlopen(_http_error(401)),
        _patch_sleep() as mock_sleep,
        pytest.raises(LSERequestError, match="401"),
    ):
        list(
            adapter.fetch_historical_bars(
                instrument=canonical, resolution="5m", start=_START, end=_END
            )
        )
    mock_sleep.assert_not_called()


# ---------------------------------------------------------------------------
# XAU/USD precision correction (ADR-0024), applied but disclosed
# ---------------------------------------------------------------------------


def test_xau_usd_prices_are_corrected_but_raw_payload_preserves_original() -> None:
    # normalize_lse_price's correction is keyed on the literal canonical
    # symbol "XAU/USD" (ADR-0024) — a uuid-suffixed test symbol can't
    # exercise it. Seeding a *fake* metadata version for the real
    # "XAU/USD" symbol would shadow the real, already-registered
    # "v2-lse-verified" row for every other consumer of this shared,
    # persistent test database (a real bug this milestone found and
    # fixed — see the M65 completion report). Use the real, idempotent
    # seeding function instead: it already provides a real
    # "london_strategic_edge" -> "XAU/USD" mapping for "XAU/USD".
    register_v1_instrument_templates()
    rows = _page(
        [
            _candle_row(
                "2026-04-27 00:00:00.000000",
                "XAU/USD",
                "4692.0599999999995",
                "4693.0",
                "4691.0",
                "4692.5",
            )
        ]
    )
    adapter = LondonStrategicEdgeAdapter(_config())
    with _patch_urlopen(_FakeResponse(rows)):
        bars = list(
            adapter.fetch_historical_bars(
                instrument="XAU/USD", resolution="5m", start=_START, end=_END
            )
        )
    assert len(bars) == 1
    bar = bars[0]
    # L1-consumable field: corrected to the confirmed 3dp value.
    assert bar.open == "4692.060"
    # raw_payload: the vendor's original, uncorrected value, preserved
    # verbatim for lineage/audit (docs/04 §1).
    assert bar.raw_payload["open"] == "4692.0599999999995"


def test_non_gold_instrument_passes_through_unchanged() -> None:
    canonical = _unique("TEST/CLEAN")
    symbol = _unique("SYM")
    _register_test_instrument(canonical, symbol)
    rows = _page(
        [
            _candle_row(
                "2026-04-27 00:00:00.000000",
                symbol,
                "1.10055",
                "1.101",
                "1.099",
                "1.1005",
            )
        ]
    )
    adapter = LondonStrategicEdgeAdapter(_config())
    with _patch_urlopen(_FakeResponse(rows)):
        bars = list(
            adapter.fetch_historical_bars(
                instrument=canonical, resolution="5m", start=_START, end=_END
            )
        )
    assert bars[0].open == "1.10055"
    assert bars[0].raw_payload["open"] == "1.10055"


# ---------------------------------------------------------------------------
# Fixture vs. vendor adapter: schema-identical L0 output
# ---------------------------------------------------------------------------


def test_fixture_and_vendor_adapters_produce_schema_identical_bars() -> None:
    canonical = _unique("TEST/PARITY")
    symbol = _unique("SYM")
    _register_test_instrument(canonical, symbol)
    rows = _page(
        [
            _candle_row(
                "2024-01-02 00:00:00.000000",
                symbol,
                "1.1000",
                "1.1010",
                "1.0990",
                "1.1005",
            )
        ]
    )
    vendor_adapter = LondonStrategicEdgeAdapter(_config())
    with _patch_urlopen(_FakeResponse(rows)):
        vendor_bars = list(
            vendor_adapter.fetch_historical_bars(
                instrument=canonical,
                resolution="1m",
                start=datetime(2024, 1, 2, 0, 0, tzinfo=UTC),
                end=datetime(2024, 1, 2, 0, 1, tzinfo=UTC),
            )
        )
    fixture_adapter = FixtureFileAdapter(_FIXTURE_DIR)
    fixture_bars = list(
        fixture_adapter.fetch_historical_bars(
            instrument="XAU/USD",
            resolution="1m",
            start=datetime(2024, 1, 2, 0, 0, tzinfo=UTC),
            end=datetime(2024, 1, 2, 0, 1, tzinfo=UTC),
        )
    )
    assert len(vendor_bars) == 1
    assert len(fixture_bars) == 1
    vendor_bar, fixture_bar = vendor_bars[0], fixture_bars[0]

    # Same dataclass, same field set, same field types — schema-identical
    # L0 output regardless of which adapter produced it (docs/04 §2).
    assert type(vendor_bar) is type(fixture_bar) is HistoricalBar
    for field_name in ("vendor", "instrument", "resolution"):
        assert isinstance(getattr(vendor_bar, field_name), str)
        assert isinstance(getattr(fixture_bar, field_name), str)
    for field_name in ("open", "high", "low", "close"):
        assert isinstance(getattr(vendor_bar, field_name), str)
        assert isinstance(getattr(fixture_bar, field_name), str)
    assert isinstance(vendor_bar.open_time, datetime)
    assert isinstance(fixture_bar.open_time, datetime)
    assert isinstance(vendor_bar.raw_payload, dict)
    assert isinstance(fixture_bar.raw_payload, dict)


def test_capabilities_declare_supported_timeframes_only() -> None:
    adapter = LondonStrategicEdgeAdapter()
    assert adapter.capabilities.supported_resolutions == SUPPORTED_TIMEFRAMES
    assert adapter.capabilities.is_synthetic is False


# ---------------------------------------------------------------------------
# Opt-in-only live smoke test — never automatic, never in CI.
# ---------------------------------------------------------------------------


@pytest.mark.skipif(
    not (os.environ.get("LSE_LIVE_SMOKE_TEST") and os.environ.get("LSE_API_KEY")),
    reason=(
        "opt-in only: set both LSE_LIVE_SMOKE_TEST=1 and LSE_API_KEY to run "
        "this against the real vendor. Never runs automatically or in CI."
    ),
)
def test_live_smoke_fetch_real_xau_usd_candle() -> None:  # pragma: no cover
    from aurum_core.marketdata.instrument_templates import (
        register_v1_instrument_templates,
    )

    register_v1_instrument_templates()
    adapter = LondonStrategicEdgeAdapter(
        LondonStrategicEdgeConfig(api_key=os.environ["LSE_API_KEY"])
    )
    bars = list(
        adapter.fetch_historical_bars(
            instrument="XAU/USD",
            resolution="1h",
            start=datetime(2026, 7, 1, 0, 0, tzinfo=UTC),
            end=datetime(2026, 7, 1, 4, 0, tzinfo=UTC),
        )
    )
    assert len(bars) > 0
    assert all(isinstance(bar.open, str) for bar in bars)

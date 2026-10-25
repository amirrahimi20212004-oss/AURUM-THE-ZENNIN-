from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest

from aurum_video.contract import (
    Candle,
    CandleSeries,
    Claim,
    DataOrigin,
    ExecutionKind,
    Trade,
    Unavailable,
)
from support import REF, SIM, T0, claim, evidence


def test_a_claim_needs_a_source_or_a_derivation() -> None:
    with pytest.raises(ValueError, match="neither a source nor a derivation"):
        Claim("x", "x", 1.0, SIM, ())
    with pytest.raises(ValueError, match="names no inputs"):
        Claim("x", "x", 1.0, SIM, (), derivation="a / b")


def test_non_finite_values_are_refused_never_shown() -> None:
    with pytest.raises(ValueError, match="not finite"):
        Claim("x", "x", float("nan"), SIM, (REF,))


def test_a_live_trade_cannot_enter_the_engine() -> None:
    with pytest.raises(ValueError, match="live trades"):
        Trade(
            "X",
            1,
            T0,
            1.0,
            0.9,
            1.2,
            T0,
            1.2,
            "target",
            2.0,
            ExecutionKind.LIVE_TRADING,
        )


def test_candles_must_be_consistent_aware_and_ordered() -> None:
    with pytest.raises(ValueError, match="inconsistent OHLC"):
        Candle(T0, timedelta(minutes=5), 1.0, 0.9, 0.8, 1.0)
    with pytest.raises(ValueError, match="timezone-aware"):
        Candle(datetime(2024, 1, 2), timedelta(minutes=5), 1.0, 1.1, 0.9, 1.0)
    a = Candle(T0, timedelta(minutes=5), 1.0, 1.1, 0.9, 1.0)
    with pytest.raises(ValueError, match="out of order"):
        CandleSeries("X", "5m", (a, a), DataOrigin.TEST_FIXTURE, None)


def test_vendor_candles_must_cite_their_file() -> None:
    a = Candle(
        datetime(2024, 1, 2, tzinfo=UTC), timedelta(minutes=5), 1.0, 1.1, 0.9, 1.0
    )
    with pytest.raises(ValueError, match="cite the file"):
        CandleSeries("X", "5m", (a,), DataOrigin.VENDOR, None)


def test_missing_fields_are_unavailable_with_a_reason_not_zero() -> None:
    ev = evidence()
    ev.check_complete()
    for name in ev.REQUIRED_FIELDS:
        f = ev.fields[name]
        assert isinstance(f, Unavailable) and f.reason


def test_unknown_claim_is_an_error() -> None:
    with pytest.raises(KeyError, match="no claim"):
        evidence().claim("nope")


def test_claim_helper_is_simulated() -> None:
    assert claim("n", 1).kind is SIM

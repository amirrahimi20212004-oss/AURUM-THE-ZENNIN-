"""The caller-supplied input vocabulary (`docs/76` §4, ADR-0060) --
every discovery engine's own validated entry point."""

from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest

from aurum_core.research_intelligence.market_inputs import (
    InvalidMarketInputError,
    validate_anomaly_series,
    validate_document,
    validate_regime_window,
    validate_series_pair,
)
from support.research_intelligence_fixtures import (
    NOW,
    D,
    make_anomaly_series,
    make_document,
    make_regime_window,
    make_series_pair,
)

_NAIVE = datetime(2026, 1, 1)


# --- InstrumentSeriesPair -------------------------------------------------------------


def test_valid_series_pair_passes_through_unchanged() -> None:
    pair = make_series_pair()
    assert validate_series_pair(pair) == pair


def test_series_pair_rejects_window_end_before_start() -> None:
    pair = make_series_pair(window_start=NOW, window_end=NOW - timedelta(hours=1))
    with pytest.raises(InvalidMarketInputError):
        validate_series_pair(pair)


def test_series_pair_rejects_self_paired_instrument() -> None:
    pair = make_series_pair(instrument_a="EURUSD", instrument_b="EURUSD")
    with pytest.raises(InvalidMarketInputError):
        validate_series_pair(pair)


def test_series_pair_rejects_mismatched_lengths() -> None:
    pair = make_series_pair(
        series_a=(D("1"), D("2")), series_b=(D("1"), D("2"), D("3"))
    )
    with pytest.raises(InvalidMarketInputError):
        validate_series_pair(pair)


def test_series_pair_rejects_non_finite_values() -> None:
    pair = make_series_pair(
        series_a=(Decimal("NaN"), D("2")), series_b=(D("1"), D("2"))
    )
    with pytest.raises(InvalidMarketInputError):
        validate_series_pair(pair)


def test_series_pair_rejects_naive_window_start() -> None:
    pair = make_series_pair(window_start=_NAIVE)
    with pytest.raises(ValueError):
        validate_series_pair(pair)


def test_series_pair_rejects_naive_window_end() -> None:
    pair = make_series_pair(window_end=_NAIVE)
    with pytest.raises(ValueError):
        validate_series_pair(pair)


def test_series_pair_sorts_by_instrument_a_then_b_then_window_start() -> None:
    early = make_series_pair(instrument_a="AAA", window_start=NOW)
    late = make_series_pair(instrument_a="ZZZ", window_start=NOW)
    assert sorted([late, early]) == [early, late]


# --- RegimeWindow -----------------------------------------------------------------


def test_valid_regime_window_passes_through_unchanged() -> None:
    window = make_regime_window()
    assert validate_regime_window(window) == window


def test_regime_window_rejects_window_end_before_start() -> None:
    window = make_regime_window(window_start=NOW, window_end=NOW - timedelta(hours=1))
    with pytest.raises(InvalidMarketInputError):
        validate_regime_window(window)


def test_regime_window_rejects_empty_instrument() -> None:
    window = make_regime_window(instrument="")
    with pytest.raises(InvalidMarketInputError):
        validate_regime_window(window)


def test_regime_window_rejects_non_finite_series_values() -> None:
    window = make_regime_window(series=(Decimal("NaN"), D("2")))
    with pytest.raises(InvalidMarketInputError):
        validate_regime_window(window)


def test_regime_window_rejects_naive_timestamps() -> None:
    window = make_regime_window(window_start=_NAIVE)
    with pytest.raises(ValueError):
        validate_regime_window(window)


def test_regime_window_sorts_by_instrument_then_window_start() -> None:
    early = make_regime_window(instrument="AAA", window_start=NOW)
    late = make_regime_window(instrument="ZZZ", window_start=NOW)
    assert sorted([late, early]) == [early, late]


# --- AnomalySeries ------------------------------------------------------------------


def test_valid_anomaly_series_passes_through_unchanged() -> None:
    series = make_anomaly_series()
    assert validate_anomaly_series(series) == series


def test_anomaly_series_rejects_empty_subject() -> None:
    series = make_anomaly_series(subject="")
    with pytest.raises(InvalidMarketInputError):
        validate_anomaly_series(series)


def test_anomaly_series_rejects_empty_series_kind() -> None:
    series = make_anomaly_series(series_kind="")
    with pytest.raises(InvalidMarketInputError):
        validate_anomaly_series(series)


def test_anomaly_series_rejects_mismatched_lengths() -> None:
    series = make_anomaly_series(values=(D("1"), D("2")), timestamps=(NOW,))
    with pytest.raises(InvalidMarketInputError):
        validate_anomaly_series(series)


def test_anomaly_series_rejects_non_finite_values() -> None:
    series = make_anomaly_series(values=(Decimal("NaN"),), timestamps=(NOW,))
    with pytest.raises(InvalidMarketInputError):
        validate_anomaly_series(series)


def test_anomaly_series_rejects_naive_timestamps() -> None:
    series = make_anomaly_series(values=(D("1"),), timestamps=(_NAIVE,))
    with pytest.raises(ValueError):
        validate_anomaly_series(series)


def test_anomaly_series_sorts_by_subject_then_series_kind() -> None:
    early = make_anomaly_series(subject="AAA")
    late = make_anomaly_series(subject="ZZZ")
    assert sorted([late, early]) == [early, late]


# --- ExternalResearchDocument -------------------------------------------------------


def test_valid_document_passes_through_unchanged() -> None:
    document = make_document()
    assert validate_document(document) == document


def test_document_rejects_empty_source() -> None:
    document = make_document(source="")
    with pytest.raises(InvalidMarketInputError):
        validate_document(document)


def test_document_rejects_empty_title() -> None:
    document = make_document(title="")
    with pytest.raises(InvalidMarketInputError):
        validate_document(document)


def test_document_rejects_retrieved_before_published() -> None:
    document = make_document(published_at=NOW, retrieved_at=NOW - timedelta(days=1))
    with pytest.raises(InvalidMarketInputError):
        validate_document(document)


def test_document_rejects_naive_published_at() -> None:
    document = make_document(published_at=_NAIVE)
    with pytest.raises(ValueError):
        validate_document(document)


def test_document_rejects_naive_retrieved_at() -> None:
    document = make_document(retrieved_at=_NAIVE)
    with pytest.raises(ValueError):
        validate_document(document)


def test_document_citation_defaults_to_empty_string() -> None:
    document = make_document()
    assert document.citation == ""


def test_document_sorts_by_source_then_title_then_published_at() -> None:
    early = make_document(source="AAA", published_at=NOW)
    late = make_document(source="ZZZ", published_at=NOW)
    assert sorted([late, early]) == [early, late]


def test_document_allows_empty_raw_concepts() -> None:
    document = make_document(raw_concepts=())
    assert validate_document(document) == document


def test_document_published_at_equal_to_retrieved_at_is_allowed() -> None:
    document = make_document(published_at=NOW, retrieved_at=NOW)
    assert validate_document(document) == document


def test_naive_timestamps_use_utc_tz_module() -> None:
    """Sanity check that the fixture's own `NOW` really is aware, so the
    `_NAIVE` counterexamples above are meaningfully different."""
    assert NOW.tzinfo is UTC

"""`analytics.analyses` tests. Requires a real Postgres with migrations
applied.
"""

from datetime import UTC, datetime
from uuid import uuid4

from aurum_core.analytics.analyses import create_analysis

_NOW = datetime.now(UTC)


def _id() -> str:
    return f"an-ana-test-{uuid4().hex[:12]}"


def test_create_analysis_always_reaches_created_status() -> None:
    analysis = create_analysis(
        analysis_name="test",
        analysis_type="correlation",
        version="1.0.0",
        created_at=_NOW,
        analysis_id=_id(),
    )
    assert analysis.status == "created"


def test_create_analysis_generates_id_when_not_supplied() -> None:
    analysis = create_analysis(
        analysis_name="test", analysis_type="x", version="1.0.0", created_at=_NOW
    )
    assert analysis.analysis_id


def test_create_analysis_stores_name_and_type() -> None:
    analysis = create_analysis(
        analysis_name="Gold Correlation Study",
        analysis_type="correlation",
        version="1.0.0",
        created_at=_NOW,
        analysis_id=_id(),
    )
    assert analysis.analysis_name == "Gold Correlation Study"
    assert analysis.analysis_type == "correlation"


def test_create_analysis_stores_version() -> None:
    analysis = create_analysis(
        analysis_name="test",
        analysis_type="x",
        version="2.1.0-beta",
        created_at=_NOW,
        analysis_id=_id(),
    )
    assert analysis.version == "2.1.0-beta"


def test_create_analysis_stores_notes() -> None:
    analysis = create_analysis(
        analysis_name="test",
        analysis_type="x",
        version="1.0.0",
        created_at=_NOW,
        analysis_id=_id(),
        notes="registered via smoke path",
    )
    assert analysis.notes == "registered via smoke path"


def test_create_analysis_defaults_to_no_notes() -> None:
    analysis = create_analysis(
        analysis_name="test",
        analysis_type="x",
        version="1.0.0",
        created_at=_NOW,
        analysis_id=_id(),
    )
    assert analysis.notes is None


def test_create_analysis_produces_distinct_ids_across_calls() -> None:
    first = create_analysis(
        analysis_name="test", analysis_type="x", version="1.0.0", created_at=_NOW
    )
    second = create_analysis(
        analysis_name="test", analysis_type="x", version="1.0.0", created_at=_NOW
    )
    assert first.analysis_id != second.analysis_id


def test_create_analysis_accepts_unknown_analysis_type() -> None:
    """`analysis_type` is a deliberately open string -- unknown values
    are permitted (ADR-0041 Context)."""
    analysis = create_analysis(
        analysis_name="test",
        analysis_type="a_brand_new_analysis_type",
        version="1.0.0",
        created_at=_NOW,
        analysis_id=_id(),
    )
    assert analysis.analysis_type == "a_brand_new_analysis_type"


def test_create_analysis_accepts_known_analysis_type_examples() -> None:
    """The seven `KNOWN_ANALYSIS_TYPES` illustrative values are
    documentation only -- each is accepted exactly like any other open
    string (ADR-0041 Context)."""
    for analysis_type in (
        "correlation",
        "cointegration",
        "lead_lag",
        "regime_detection",
        "mutual_information",
        "pca",
        "clustering",
    ):
        analysis = create_analysis(
            analysis_name="test",
            analysis_type=analysis_type,
            version="1.0.0",
            created_at=_NOW,
            analysis_id=_id(),
        )
        assert analysis.analysis_type == analysis_type

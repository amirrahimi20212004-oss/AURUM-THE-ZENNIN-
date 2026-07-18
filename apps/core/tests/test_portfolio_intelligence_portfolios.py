"""`portfolio_intelligence.portfolios` tests. Requires a real Postgres
with migrations applied.
"""

from datetime import UTC, datetime
from uuid import uuid4

from aurum_core.portfolio_intelligence.portfolios import create_portfolio

_NOW = datetime.now(UTC)


def _id() -> str:
    return f"pi-pf-test-{uuid4().hex[:12]}"


def test_create_portfolio_always_reaches_created_status() -> None:
    portfolio = create_portfolio(
        name="test",
        base_currency="USD",
        created_at=_NOW,
        portfolio_id=_id(),
    )
    assert portfolio.status == "created"


def test_create_portfolio_generates_id_when_not_supplied() -> None:
    portfolio = create_portfolio(name="test", base_currency="USD", created_at=_NOW)
    assert portfolio.portfolio_id


def test_create_portfolio_stores_name_and_base_currency() -> None:
    portfolio = create_portfolio(
        name="Global Macro Book",
        base_currency="EUR",
        created_at=_NOW,
        portfolio_id=_id(),
    )
    assert portfolio.name == "Global Macro Book"
    assert portfolio.base_currency == "EUR"


def test_create_portfolio_stores_notes() -> None:
    portfolio = create_portfolio(
        name="test",
        base_currency="USD",
        created_at=_NOW,
        portfolio_id=_id(),
        notes="registered via smoke path",
    )
    assert portfolio.notes == "registered via smoke path"


def test_create_portfolio_defaults_to_no_notes() -> None:
    portfolio = create_portfolio(
        name="test", base_currency="USD", created_at=_NOW, portfolio_id=_id()
    )
    assert portfolio.notes is None


def test_create_portfolio_accepts_unknown_base_currency() -> None:
    """`base_currency` is a deliberately open string -- unknown values
    are permitted (ADR-0039 Context)."""
    portfolio = create_portfolio(
        name="test",
        base_currency="ZZZ",
        created_at=_NOW,
        portfolio_id=_id(),
    )
    assert portfolio.base_currency == "ZZZ"

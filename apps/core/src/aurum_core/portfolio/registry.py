"""Portfolio registry (`docs/42` §3.1/§4) -- which strategies are
admitted to the portfolio universe. `strategy_id` is the same plain
identity `registry.register_strategy`/`challenger`/`edge` already use
-- this module does not invent a second one. Registration is an
immutable fact; retirement is recorded as a `RETIRED` event, never a
column change (mirrors `discovery.lifecycle`'s "current state is the
latest event" pattern applied to a much smaller vocabulary: a strategy
is either registered-and-not-retired ("active") or retired).
"""

from dataclasses import dataclass
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from aurum_core.common.time import require_utc
from aurum_core.portfolio.db import session_scope
from aurum_core.portfolio.models import PortfolioEventRow, PortfolioRegistrationRow

RETIRED_EVENT_KIND = "RETIRED"


class PortfolioRegistrationError(Exception):
    """Raised when a registration request conflicts with an existing,
    differently-defined registration for the same `strategy_id`."""


def _require_nonempty(value: str, *, field_name: str) -> None:
    if not value.strip():
        raise ValueError(f"{field_name} must be a non-empty string")


@dataclass(frozen=True, slots=True, kw_only=True)
class StrategyRegistration:
    strategy_id: str
    registered_at: datetime
    instrument: str
    asset_class: str
    registered_by: str
    source_champion_id: str | None
    source_research_unit_id: str | None
    status: str
    """`"active"` or `"retired"` -- always derived from `portfolio_events`,
    never a stored column (docs/02 P-06)."""


def register_strategy(
    *,
    strategy_id: str,
    instrument: str,
    asset_class: str,
    registered_by: str,
    registered_at: datetime,
    source_champion_id: str | None = None,
    source_research_unit_id: str | None = None,
) -> StrategyRegistration:
    """Idempotently register `strategy_id` into the portfolio universe
    (mirrors `registry.ensure_parameter`'s idempotent-registration
    pattern). Registering the same `strategy_id` twice with identical
    fields is a no-op read; with different fields it raises
    `PortfolioRegistrationError` -- a registration is a fact, never a
    silently-updated row (docs/02 P-06)."""
    _require_nonempty(strategy_id, field_name="strategy_id")
    _require_nonempty(instrument, field_name="instrument")
    _require_nonempty(asset_class, field_name="asset_class")
    _require_nonempty(registered_by, field_name="registered_by")
    require_utc(registered_at, field_name="registered_at")

    with session_scope() as session:
        existing = session.get(PortfolioRegistrationRow, strategy_id)
        if existing is not None:
            if (
                existing.instrument != instrument
                or existing.asset_class != asset_class
                or existing.source_champion_id != source_champion_id
                or existing.source_research_unit_id != source_research_unit_id
            ):
                raise PortfolioRegistrationError(
                    f"strategy_id {strategy_id!r} is already registered with "
                    "different fields -- registration is immutable; retire and "
                    "re-register under a new strategy_id if a genuine change is needed"
                )
            return _row_to_registration(
                existing, status=_status_for(session, strategy_id)
            )

        row = PortfolioRegistrationRow(
            strategy_id=strategy_id,
            registered_at=registered_at,
            instrument=instrument,
            asset_class=asset_class,
            registered_by=registered_by,
            source_champion_id=source_champion_id,
            source_research_unit_id=source_research_unit_id,
        )
        session.add(row)
        session.flush()
        return _row_to_registration(row, status="active")


def retire_strategy(*, strategy_id: str, retired_by: str, retired_at: datetime) -> None:
    """Records a `RETIRED` event -- the registration row itself is never
    touched (P-06). Retiring an already-retired strategy is a no-op
    (idempotent, matching this module's registration discipline)."""
    _require_nonempty(strategy_id, field_name="strategy_id")
    _require_nonempty(retired_by, field_name="retired_by")
    require_utc(retired_at, field_name="retired_at")

    with session_scope() as session:
        if session.get(PortfolioRegistrationRow, strategy_id) is None:
            raise LookupError(
                f"no portfolio registration for strategy_id {strategy_id!r}"
            )
        if _status_for(session, strategy_id) == "retired":
            return
        session.add(
            PortfolioEventRow(
                subject_id=strategy_id,
                kind=RETIRED_EVENT_KIND,
                payload={"retired_by": retired_by},
                recorded_at=retired_at,
            )
        )


def get_registration(strategy_id: str) -> StrategyRegistration:
    with session_scope() as session:
        row = session.get(PortfolioRegistrationRow, strategy_id)
        if row is None:
            raise LookupError(
                f"no portfolio registration for strategy_id {strategy_id!r}"
            )
        return _row_to_registration(row, status=_status_for(session, strategy_id))


def list_registered_strategies(
    *, active_only: bool = True
) -> tuple[StrategyRegistration, ...]:
    """Every registration, in `strategy_id` order -- filtered to active
    (non-retired) strategies by default, since that is what allocation
    (`docs/42` §6) always wants."""
    with session_scope() as session:
        rows = (
            session.execute(
                select(PortfolioRegistrationRow).order_by(
                    PortfolioRegistrationRow.strategy_id
                )
            )
            .scalars()
            .all()
        )
        registrations = tuple(
            _row_to_registration(row, status=_status_for(session, row.strategy_id))
            for row in rows
        )
        if active_only:
            return tuple(r for r in registrations if r.status == "active")
        return registrations


def _status_for(session: Session, strategy_id: str) -> str:
    retired = session.execute(
        select(PortfolioEventRow.id)
        .where(
            PortfolioEventRow.subject_id == strategy_id,
            PortfolioEventRow.kind == RETIRED_EVENT_KIND,
        )
        .limit(1)
    ).scalar_one_or_none()
    return "retired" if retired is not None else "active"


def _row_to_registration(
    row: PortfolioRegistrationRow, *, status: str
) -> StrategyRegistration:
    return StrategyRegistration(
        strategy_id=row.strategy_id,
        registered_at=row.registered_at,
        instrument=row.instrument,
        asset_class=row.asset_class,
        registered_by=row.registered_by,
        source_champion_id=row.source_champion_id,
        source_research_unit_id=row.source_research_unit_id,
        status=status,
    )

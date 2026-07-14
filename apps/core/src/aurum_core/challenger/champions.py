"""Champion — the currently accepted research configuration for one
strategy (task brief "Champion" section): immutable, versioned, never
edited or overwritten. The only two ways a `ChampionRow` is ever
inserted are `seed_initial_champion` (once, before any research-lab
history exists for a strategy) and `challenger.promotion.promote_challenger`
(replacing the current champion with a promoted challenger's own
configuration) — nothing else in this package ever writes to this
table, and neither path updates an existing row.
"""

from collections.abc import Mapping
from dataclasses import dataclass
from datetime import UTC, datetime
from hashlib import sha256
from json import dumps

from aurum_contracts import DecimalValue
from sqlalchemy import select

from aurum_core.challenger.db import session_scope
from aurum_core.challenger.models import ChampionRow
from aurum_core.common.identifiers import new_id


class ChampionError(ValueError):
    """A champion creation request violated this module's rules."""


def _require_nonempty(value: str, *, field_name: str) -> None:
    if not value.strip():
        raise ChampionError(f"{field_name} must be a non-empty string")


@dataclass(frozen=True, slots=True, kw_only=True)
class Champion:
    champion_id: str
    strategy_id: str
    strategy_version: str
    champion_number: int
    parameter_values: Mapping[str, DecimalValue]
    source: str
    source_challenger_id: str | None
    fingerprint: str
    created_by: str
    created_at: datetime


def _serialise_parameter_values(
    values: Mapping[str, DecimalValue],
) -> dict[str, str]:
    return {
        parameter_id: str(value.to_decimal()) for parameter_id, value in values.items()
    }


def _deserialise_parameter_values(
    values: Mapping[str, str],
) -> dict[str, DecimalValue]:
    return {
        parameter_id: DecimalValue.from_str(value)
        for parameter_id, value in values.items()
    }


def compute_champion_fingerprint(
    *,
    strategy_id: str,
    strategy_version: str,
    parameter_values: Mapping[str, DecimalValue],
) -> str:
    """Content-addressed hash over a champion's declared configuration
    — mirrors `shadow.session.compute_shadow_session_fingerprint`'s own
    "sha256 over sorted JSON" pattern (no shared helper exists between
    the two domains, so the pattern is replicated, not imported)."""
    payload = {
        "strategy_id": strategy_id,
        "strategy_version": strategy_version,
        "parameter_values": dict(
            sorted(_serialise_parameter_values(parameter_values).items())
        ),
    }
    return sha256(dumps(payload, sort_keys=True).encode("utf-8")).hexdigest()


def seed_initial_champion(
    *,
    strategy_id: str,
    strategy_version: str,
    parameter_values: Mapping[str, DecimalValue],
    created_by: str,
) -> Champion:
    """Registers the very first champion for `strategy_id` — typically
    the strategy's own already-approved default parameter vector (e.g.
    `strategies.trend_pullback.parameters.default_parameter_values()`,
    supplied by the caller; this module never imports a concrete
    strategy package itself, mirroring `research.backtest.run_backtest`'s
    own "strategy specifics are always caller-supplied" discipline).

    Refuses if a champion already exists for this `strategy_id` — a
    champion is never edited or overwritten (task brief); any later
    change happens only through `challenger.promotion.promote_challenger`.
    """
    _require_nonempty(strategy_id, field_name="strategy_id")
    _require_nonempty(strategy_version, field_name="strategy_version")
    _require_nonempty(created_by, field_name="created_by")
    if len(parameter_values) == 0:
        raise ChampionError("parameter_values must contain at least one entry")

    with session_scope() as session:
        existing = session.execute(
            select(ChampionRow).where(ChampionRow.strategy_id == strategy_id)
        ).first()
        if existing is not None:
            raise ChampionError(
                f"strategy_id {strategy_id!r} already has a champion — a champion "
                "can only be replaced by promotion (challenger.promotion.promote_challenger), "
                "never re-seeded"
            )
        champion = Champion(
            champion_id=new_id(),
            strategy_id=strategy_id,
            strategy_version=strategy_version,
            champion_number=1,
            parameter_values=dict(parameter_values),
            source="seed",
            source_challenger_id=None,
            fingerprint=compute_champion_fingerprint(
                strategy_id=strategy_id,
                strategy_version=strategy_version,
                parameter_values=parameter_values,
            ),
            created_by=created_by,
            created_at=datetime.now(UTC),
        )
        session.add(
            ChampionRow(
                champion_id=champion.champion_id,
                strategy_id=champion.strategy_id,
                strategy_version=champion.strategy_version,
                champion_number=champion.champion_number,
                parameter_values=_serialise_parameter_values(champion.parameter_values),
                source=champion.source,
                source_challenger_id=champion.source_challenger_id,
                fingerprint=champion.fingerprint,
                created_by=champion.created_by,
                created_at=champion.created_at,
            )
        )
        return champion


def create_promoted_champion(
    *,
    strategy_id: str,
    strategy_version: str,
    parameter_values: Mapping[str, DecimalValue],
    source_challenger_id: str,
    created_by: str,
) -> Champion:
    """Inserts the new champion row that results from a promotion.
    **Not** part of this module's public surface for ordinary callers —
    `challenger.promotion.promote_challenger` is the only caller, and
    only after it has verified a `PROMOTION_RECOMMENDED` decision and a
    human `approved_by` identity. Refuses if no champion currently
    exists for this strategy (use `seed_initial_champion` first)."""
    _require_nonempty(source_challenger_id, field_name="source_challenger_id")
    with session_scope() as session:
        current = session.execute(
            select(ChampionRow)
            .where(ChampionRow.strategy_id == strategy_id)
            .order_by(ChampionRow.champion_number.desc())
            .limit(1)
        ).scalar_one_or_none()
        if current is None:
            raise ChampionError(
                f"strategy_id {strategy_id!r} has no existing champion to replace — "
                "call seed_initial_champion first"
            )
        champion = Champion(
            champion_id=new_id(),
            strategy_id=strategy_id,
            strategy_version=strategy_version,
            champion_number=current.champion_number + 1,
            parameter_values=dict(parameter_values),
            source="promoted_from_challenger",
            source_challenger_id=source_challenger_id,
            fingerprint=compute_champion_fingerprint(
                strategy_id=strategy_id,
                strategy_version=strategy_version,
                parameter_values=parameter_values,
            ),
            created_by=created_by,
            created_at=datetime.now(UTC),
        )
        session.add(
            ChampionRow(
                champion_id=champion.champion_id,
                strategy_id=champion.strategy_id,
                strategy_version=champion.strategy_version,
                champion_number=champion.champion_number,
                parameter_values=_serialise_parameter_values(champion.parameter_values),
                source=champion.source,
                source_challenger_id=champion.source_challenger_id,
                fingerprint=champion.fingerprint,
                created_by=champion.created_by,
                created_at=champion.created_at,
            )
        )
        return champion


def get_champion(champion_id: str) -> Champion:
    with session_scope() as session:
        row = session.get(ChampionRow, champion_id)
        if row is None:
            raise LookupError(f"no champion {champion_id!r}")
        return _row_to_champion(row)


def get_current_champion(strategy_id: str) -> Champion:
    """The champion with the highest `champion_number` for `strategy_id`
    — "current" is always derived this way, never a separate mutable
    pointer column."""
    with session_scope() as session:
        row = session.execute(
            select(ChampionRow)
            .where(ChampionRow.strategy_id == strategy_id)
            .order_by(ChampionRow.champion_number.desc())
            .limit(1)
        ).scalar_one_or_none()
        if row is None:
            raise LookupError(f"no champion registered for strategy_id {strategy_id!r}")
        return _row_to_champion(row)


def list_champions_for_strategy(strategy_id: str) -> tuple[Champion, ...]:
    """Every champion this strategy has ever had, oldest first — "nothing
    disappears" (task brief's Audit Trail section) applies to champion
    lineage too, not just to challengers."""
    with session_scope() as session:
        rows = (
            session.execute(
                select(ChampionRow)
                .where(ChampionRow.strategy_id == strategy_id)
                .order_by(ChampionRow.champion_number.asc())
            )
            .scalars()
            .all()
        )
        return tuple(_row_to_champion(row) for row in rows)


def _row_to_champion(row: ChampionRow) -> Champion:
    return Champion(
        champion_id=row.champion_id,
        strategy_id=row.strategy_id,
        strategy_version=row.strategy_version,
        champion_number=row.champion_number,
        parameter_values=_deserialise_parameter_values(row.parameter_values),
        source=row.source,
        source_challenger_id=row.source_challenger_id,
        fingerprint=row.fingerprint,
        created_by=row.created_by,
        created_at=row.created_at,
    )

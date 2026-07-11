"""Lineage walk (docs/04 §7): "Lineage queries ('show every raw vendor
record behind signal X') must be answerable with recorded keys alone —
no reconstruction logic." `walk_candle_lineage` does exactly that: L2
candle -> `source_l1_ids` -> L1 rows' `source_raw_id` -> L0 rows,
returning recorded IDs and content hashes only, never re-deriving
anything from raw payload text.
"""

from dataclasses import dataclass

from sqlalchemy import select

from aurum_core.marketdata.db import session_scope
from aurum_core.marketdata.models import Candle, NormalisedBar, RawBar


@dataclass(frozen=True, slots=True)
class LineageWalk:
    candle_id: str
    normalised_bar_ids: tuple[int, ...]
    raw_bar_ids: tuple[int, ...]
    raw_payload_hashes: tuple[str, ...]
    vendors: tuple[str, ...]


def walk_candle_lineage(candle_id: str) -> LineageWalk:
    """Walk one L2 candle back to its L0 vendor records, using only the
    keys recorded on the rows themselves (docs/04 §7)."""
    with session_scope() as session:
        candle = session.execute(
            select(Candle).where(Candle.candle_id == candle_id)
        ).scalar_one_or_none()
        if candle is None:
            raise LookupError(f"no candle with candle_id={candle_id!r}")

        normalised_ids = tuple(sorted(candle.source_l1_ids))
        normalised_rows = (
            session.execute(
                select(NormalisedBar).where(NormalisedBar.id.in_(normalised_ids))
            )
            .scalars()
            .all()
        )
        if len(normalised_rows) != len(normalised_ids):
            raise LookupError(
                f"candle_id={candle_id!r} references "
                f"{len(normalised_ids)} normalised_bars but only "
                f"{len(normalised_rows)} were found — lineage is broken"
            )

        raw_ids = tuple(sorted({row.source_raw_id for row in normalised_rows}))
        raw_rows = (
            session.execute(select(RawBar).where(RawBar.id.in_(raw_ids)))
            .scalars()
            .all()
        )
        if len(raw_rows) != len(raw_ids):
            raise LookupError(
                f"candle_id={candle_id!r} references {len(raw_ids)} "
                f"raw_bars but only {len(raw_rows)} were found — lineage "
                f"is broken"
            )
        raw_rows_by_id = {row.id: row for row in raw_rows}

    return LineageWalk(
        candle_id=candle_id,
        normalised_bar_ids=normalised_ids,
        raw_bar_ids=raw_ids,
        raw_payload_hashes=tuple(
            raw_rows_by_id[raw_id].payload_hash for raw_id in raw_ids
        ),
        vendors=tuple(sorted({raw_rows_by_id[raw_id].vendor for raw_id in raw_ids})),
    )

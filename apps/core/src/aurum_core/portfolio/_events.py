"""Internal helper for appending one row to `portfolio_events` -- shared
by every reporting submodule (correlation/concentration/health/stress/
allocation/triggers) so each does not reimplement the same insert.
**Not part of this package's public interface** -- imported only from
within `aurum_core.portfolio` itself.
"""

from datetime import datetime
from typing import Any

from aurum_core.portfolio.db import session_scope
from aurum_core.portfolio.models import PortfolioEventRow


def record_event(
    *, subject_id: str, kind: str, payload: dict[str, Any], recorded_at: datetime
) -> None:
    with session_scope() as session:
        session.add(
            PortfolioEventRow(
                subject_id=subject_id,
                kind=kind,
                payload=payload,
                recorded_at=recorded_at,
            )
        )

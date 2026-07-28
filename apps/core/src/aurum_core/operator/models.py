"""SQLAlchemy declarative base for the `operator` schema (Milestone 53,
ADR-0055). Shared by every `aurum_core.operator.*` subpackage needing
persistence (`daily_planning`) -- mirrors `portfolio.models.Base`/
`research.models.Base`'s identical "one base per top-level package
schema" convention. `operator_intelligence` remains schema-less and
never imports this module.
"""

from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    """Declarative base scoped to the `operator` schema only."""

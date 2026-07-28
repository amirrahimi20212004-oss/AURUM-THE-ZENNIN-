"""Database engine for the `operator` schema, its own least-privilege
Postgres role (docs/02 P-10). Shared by every `aurum_core.operator.*`
subpackage needing persistence (`daily_planning`, Milestone 53) --
`operator_intelligence` itself remains schema-less (ADR-0054) and never
imports this module. Mirrors `portfolio/db.py`/`research/db.py`."""

from collections.abc import Generator
from contextlib import contextmanager
from functools import lru_cache

from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import Session, sessionmaker

from aurum_core.common.config import get_settings


@lru_cache
def get_engine() -> Engine:
    return create_engine(get_settings().operator_database_url, pool_pre_ping=True)


@lru_cache
def _session_factory() -> sessionmaker[Session]:
    return sessionmaker(bind=get_engine(), expire_on_commit=False)


@contextmanager
def session_scope() -> Generator[Session, None, None]:
    session = _session_factory()()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()

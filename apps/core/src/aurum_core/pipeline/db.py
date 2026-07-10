"""Database engine for the `decisions` schema, its own least-privilege
Postgres role (docs/02 P-10). See `aurum_core.registry.db` for why this
pattern is duplicated per module rather than shared via `common`."""

from collections.abc import Generator
from contextlib import contextmanager
from functools import lru_cache

from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import Session, sessionmaker

from aurum_core.common.config import get_settings


@lru_cache
def get_engine() -> Engine:
    return create_engine(get_settings().decisions_database_url, pool_pre_ping=True)


@lru_cache
def _session_factory() -> sessionmaker[Session]:
    return sessionmaker(bind=get_engine())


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

"""Database engine for the `intelligence` schema, its own least-privilege
Postgres role (docs/02 P-10). See `aurum_core.registry.db` for why this
pattern is duplicated per module rather than shared via `common`, and
`aurum_core.marketdata.db` for why `expire_on_commit=False` is needed:
the feature engine's read-then-process pattern (fetch source candles/
features, then write derived rows in a separate transaction) hits the
identical `DetachedInstanceError` risk marketdata's ingestion pipeline
did.
"""

from collections.abc import Generator
from contextlib import contextmanager
from functools import lru_cache

from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import Session, sessionmaker

from aurum_core.common.config import get_settings


@lru_cache
def get_engine() -> Engine:
    return create_engine(get_settings().intelligence_database_url, pool_pre_ping=True)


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

"""Database engine for the `behavioural_finance` schema, its own
least-privilege Postgres role (docs/02 §11). Mirrors every other
module's `db.py`. Not in the instruction's own "suggested modules"
list -- added anyway to match the shape every sibling module already
has (ADR-0033 Decision: "follow existing project architecture" over a
literal file-list match, same precedent every prior milestone's own
ADR already set).
"""

from collections.abc import Generator
from contextlib import contextmanager
from functools import lru_cache

from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import Session, sessionmaker

from aurum_core.common.config import get_settings


@lru_cache
def get_engine() -> Engine:
    return create_engine(
        get_settings().behavioural_finance_database_url, pool_pre_ping=True
    )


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

"""Database engine for the `validation_evidence_engine` schema, its
own least-privilege Postgres role (docs/02 §11). Mirrors every other
module's `db.py` (`hypothesis_engine`/`relationship_discovery`/
`research_scheduler`/`portfolio`). Not in the instruction's own
"suggested modules" list -- added anyway to match the shape every
sibling module already has (ADR-0031 Decision: "follow existing
project architecture" over a literal file-list match, same precedent
ADR-0029/ADR-0030 already set).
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
        get_settings().validation_evidence_engine_database_url, pool_pre_ping=True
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

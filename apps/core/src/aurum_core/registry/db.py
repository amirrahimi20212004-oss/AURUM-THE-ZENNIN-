"""Database engine for the `registry` schema, scoped to its own least-
privilege Postgres role (docs/02 P-10).

Each schema-owning module (`registry`, `audit`, `pipeline`) creates its
own engine from its own connection URL — there is no shared "db" helper
module, because `common` must stay stdlib-only (docs/03 §4) and cannot
hold SQLAlchemy code. The few lines this costs in duplication (identical
pattern in three modules) are the direct, structural cost of the
module-boundary architecture, not an oversight.
"""

from collections.abc import Generator
from contextlib import contextmanager
from functools import lru_cache

from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import Session, sessionmaker

from aurum_core.common.config import get_settings


@lru_cache
def get_engine() -> Engine:
    return create_engine(get_settings().registry_database_url, pool_pre_ping=True)


@lru_cache
def _session_factory() -> sessionmaker[Session]:
    return sessionmaker(bind=get_engine())


@contextmanager
def session_scope() -> Generator[Session, None, None]:
    """Yield a Session; commits on clean exit, rolls back and re-raises
    on exception. Insert-only tables mean there is never a partial-update
    concern — a failed transaction simply contributes nothing."""
    session = _session_factory()()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()

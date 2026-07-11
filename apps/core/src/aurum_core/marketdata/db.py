"""Database engine for the `marketdata` schema, its own least-privilege
Postgres role (docs/02 P-10). See `aurum_core.registry.db` for why this
pattern is duplicated per module rather than shared via `common`.

`expire_on_commit=False` (unlike `registry`/`audit`/`pipeline`'s plain
`sessionmaker()`): those modules' repository functions always read a row
and use it inside the same `with session_scope()` block. `marketdata`'s
ingestion/normalisation/candle-building fetch a batch of rows in one
block and then iterate/process them afterwards (each item's own write
opens its own, separate `session_scope()`) — with the default
`expire_on_commit=True`, SQLAlchemy invalidates every attribute on
commit, and any access after the block's `session.close()` raises
`DetachedInstanceError` (no live session left to refresh from). Turning
expiry off keeps already-loaded attribute values readable as plain
Python data after the session closes, which is exactly this module's
read-then-process access pattern — it does not weaken the append-only/
insert-only guarantees (those are enforced by the DB role's grants, not
by session expiry).
"""

from collections.abc import Generator
from contextlib import contextmanager
from functools import lru_cache

from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import Session, sessionmaker

from aurum_core.common.config import get_settings


@lru_cache
def get_engine() -> Engine:
    return create_engine(get_settings().marketdata_database_url, pool_pre_ping=True)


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

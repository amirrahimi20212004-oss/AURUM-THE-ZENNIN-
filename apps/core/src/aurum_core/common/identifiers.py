"""Opaque identifier generation ("typed time" sibling — docs/03 §3).

Stdlib-only (`uuid`), consistent with `common`'s import rule (docs/03
§4). ADR-0008 (candidate, not yet approved) leaves identifier *format*
formally undecided; UUID4 is used here as the first concrete, working
implementation choice for Milestone 1 — reasonable engineering judgment
for an implementation detail, not a resolution of ADR-0008 (revisit
there, not here, if a different format is ever required).
"""

from uuid import uuid4


def new_id() -> str:
    """Return a new opaque identifier (UUID4, lowercase hex with hyphens)."""
    return str(uuid4())

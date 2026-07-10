"""audit — append-only decision/event log, correlation IDs (docs/03 §3).
See README.md. Implemented: Sprint 1 Milestone 1 — one generic append-
only log table (`audit.log_entries`), no UPDATE/DELETE role.

Public interface (import from here, not `aurum_core.audit.models`/`db`
directly):
"""

from aurum_core.audit.repository import record_event

__all__ = ["record_event"]

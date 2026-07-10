"""Fixture-only test support (Sprint 1 Milestone 1).

Nothing here is importable from `aurum_core` production code — it lives
under `tests/`, outside the `src/` package entirely, so there is no
import path by which it could reach production configuration even by
accident (docs/05 Phase 1 rule: "no placeholder logic that pretends to
trade"; Sprint 1 Ticket 2 correction: fixture logic must "never
masquerade as strategy logic").
"""

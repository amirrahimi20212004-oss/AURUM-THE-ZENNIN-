"""aurum_core.operator -- the operator-facing top-level package
(Milestone 52). Holds two subpackages: `operator_intelligence` (ADR-0054,
`docs/70`, schema-less) and `daily_planning` (ADR-0055, `docs/71`, schema
`operator`/role `aurum_operator`, this package's own `db.py`) -- import
from the specific subpackage, not this package directly.
"""

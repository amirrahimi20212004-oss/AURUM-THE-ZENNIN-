"""strategy_lab — the P835 Strategy Research Laboratory (ADR-0067,
docs/84).

A quarantined research namespace: it imports nothing else in `aurum_core`
and nothing in `aurum_core` imports it, so research here can never become a
live signal, order or permission. Operator interface:
`python -m aurum_core.strategy_lab --help`.
"""

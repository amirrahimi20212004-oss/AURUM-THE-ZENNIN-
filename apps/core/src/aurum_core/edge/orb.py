"""Opening Range Breakout (ORB) research vocabulary (Milestone 16
"ORB RESEARCH SUPPORT" — task brief: "Register ORB as a first-class
research setup... No executable strategy. Research only.").

**Honesty note, read before using this module**: this is a closed,
named *vocabulary* for describing ORB-shaped observations — it is not,
and does not wrap, an executable ORB detector. No code anywhere in this
platform classifies a real candle sequence into "breakout" / "retest" /
"false breakout" for a 5/15/30-minute opening range; `strategies.
opening_drive` (DOC-25, Milestone 8) is a *different*, already-approved
strategy — a single session-anchored drive/trigger detector with its
own distinct state machine (`window_forming` / `drive_too_shallow` /
`awaiting_trigger` / `invalidated_rebreak` / `trigger_expired` /
`triggered`), not a multi-timeframe classical-ORB classifier, and this
module does not alias, wrap, or reinterpret it. Every ORB-shaped field
on `edge.observations.EdgeObservation` is therefore explicitly
**caller-supplied** (P-11: never fabricated by this module) — a human
researcher, or a future dedicated ORB research script, decides these
values by inspecting a chart or a bespoke analysis, and `edge` only
ever *records* what it is told, the same "explicit input, never
autonomously computed" discipline `docs/08`'s `AccountState`/
`PortfolioState` already established for facts this platform cannot yet
derive on its own.
"""

from typing import Literal

OrbVariant = Literal["orb_5m", "orb_15m", "orb_30m"]
"""The three ORB window sizes the task brief names. A closed vocabulary
— not an open string — so a typo (`"orb_5min"`) is rejected at
construction time rather than silently fragmenting a report's grouping
key."""

ALL_ORB_VARIANTS: frozenset[str] = frozenset({"orb_5m", "orb_15m", "orb_30m"})

OrbRejectionType = Literal[
    "wick_rejection",
    "close_rejection",
    "no_rejection",
]
"""Deliberately small and closed. A researcher who observes a rejection
shape this vocabulary does not cover should not force-fit it — leave
`orb_rejection_type` `None` rather than mis-tag it (honest absence,
P-11), and file a documentation change to extend this vocabulary if the
shape recurs."""

ALL_ORB_REJECTION_TYPES: frozenset[str] = frozenset(
    {"wick_rejection", "close_rejection", "no_rejection"}
)


def is_valid_orb_variant(value: str) -> bool:
    return value in ALL_ORB_VARIANTS


def is_valid_orb_rejection_type(value: str) -> bool:
    return value in ALL_ORB_REJECTION_TYPES

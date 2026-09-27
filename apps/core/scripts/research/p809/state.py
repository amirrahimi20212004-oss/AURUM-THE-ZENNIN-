"""P809 shared state — the exact P808 population, rebuilt once.

Every number in P809 has to reconcile against P808's, so nothing here
re-derives anything. It loads the same cache, applies the same
admissibility gate, and returns the same 4,000 sessions with the same
wide and narrow trades attached.
"""

from __future__ import annotations

import math
import sys
from dataclasses import dataclass
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "p804"))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "p806"))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "p807"))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "p808"))

from data import Session, api_key, full_sessions, load, sessions
from paths import SessionPath, build

REPO = Path(__file__).resolve().parents[5]
CACHE = Path(
    "/tmp/claude-0/-home-user-AURUM-THE-ZENNIN-/"
    "d7f259bd-ec65-5fec-8a7d-ef324817a537/scratchpad/p804/cache"
)
SYMBOL = "QQQ"
YEARS = range(2008, 2027)
BARS = 77
TARGET_MULTIPLE = 10.0


def mean(v) -> float:
    v = list(v)
    return sum(v) / len(v) if v else float("nan")


def stdev(v) -> float:
    v = list(v)
    if len(v) < 2:
        return 0.0
    m = mean(v)
    return math.sqrt(sum((x - m) ** 2 for x in v) / (len(v) - 1))


def tstat(v) -> float:
    v = list(v)
    s = stdev(v)
    return mean(v) / (s / math.sqrt(len(v))) if s > 0 else 0.0


def two_sided_p(t: float) -> float:
    return math.erfc(abs(t) / math.sqrt(2.0))


@dataclass(frozen=True, slots=True)
class Population:
    rows: list[SessionPath]
    by_day: dict[str, Session]
    drift_to_close: float  # the one measured number, as a fraction


def loaded() -> Population:
    key = api_key(REPO / "apps" / "core" / ".env")
    raw = load(key, SYMBOL, YEARS, CACHE)
    built = full_sessions(sessions(SYMBOL, raw), expected=BARS + 1)
    rows = build(built, warmup=0)
    by_day = {s.day: s for s in built}
    drift = mean(r.path[-1] for r in rows)
    return Population(rows=rows, by_day=by_day, drift_to_close=drift)

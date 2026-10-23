"""Family partition registry guard (ADR-0067). An ADDITIONAL layer.

    decision = guard2.check(family="C3", instrument="XAU/USD",
                            start=date(2016, 1, 1), end=date(2020, 1, 1),
                            purpose="discovery", resolution="intraday",
                            tod_excluded=[c3_guard.REGISTRY_MASK])

Order of evaluation (fail closed at every step):
1. `lse.guard(start, end)` runs FIRST and unchanged. Anything it refuses
   is refused here, so the old protections can never be weakened
   (`old_denied <= new_denied`, tested).
2. The registry file must match `REGISTRY_SHA` (pinned, like a
   preregistration).
3. The instrument resolves to an EQUIVALENCE CLASS through a normalised
   alias table. An unknown symbol (including a renamed dataset or a new
   proxy) is refused, never treated as fresh.
4. Every registry cell overlapping the class, period and resolution
   applies. Intraday cells apply to daily queries too (an intraday read
   exposes the daily return); daily cells apply to daily queries only
   (X03: weak contamination for intraday, recorded, not enforced).
5. RESERVED, CONSUMED, FORWARD and whole-day PROTECTED refuse every
   purpose: there are no unlock records and none is authorised. A
   PROTECTED time-of-day cell refuses unless the caller declares that
   exact window excluded (`tod_excluded`), and the caller must then
   enforce it (C3 does, through `c3_guard`). A DAILY query can never
   exclude an intraday window, so it is always refused there.
6. SEEN allows discovery and validation with an EXPLORATORY ceiling and
   refuses confirmation. No cell = UNREAD (still subject to the X00
   caveat).

`family` is recorded and never consulted: a new strategy id cannot reset
exposure. Nothing here can unlock a holdout.
"""

from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass
from datetime import date
from pathlib import Path

import lse

REGISTRY = (
    Path(__file__).resolve().parents[5]
    / "docs"
    / "evidence"
    / "aree"
    / "partition_registry.json"
)
REGISTRY_SHA = "8b96a6a7d62be0d4b29dfe12795b4c8462797ec4a0897461e1e8939866c3336b"
PURPOSES = ("discovery", "validation", "confirmation")
RESOLUTIONS = ("intraday", "daily")
DENY_ALWAYS = ("RESERVED", "CONSUMED", "FORWARD")


class UnknownInstrumentError(lse.ForbiddenPartitionError):
    pass


@dataclass(frozen=True)
class Decision:
    allow: bool
    ceiling: str  # EXPLORATORY | CONFIRMATORY_ELIGIBLE | DENIED
    instrument_class: str
    cells: tuple[str, ...]
    reasons: tuple[str, ...]


def _norm(symbol: str) -> str:
    return re.sub(r"[^A-Z0-9]", "", symbol.upper())


def load() -> dict[str, object]:
    raw = REGISTRY.read_bytes()
    sha = hashlib.sha256(raw).hexdigest()
    if sha != REGISTRY_SHA:
        raise lse.ForbiddenPartitionError(
            f"partition registry changed: {sha} != {REGISTRY_SHA}"
        )
    return json.loads(raw)  # type: ignore[no-any-return]


def resolve(symbol: str, reg: dict[str, object] | None = None) -> str:
    reg = reg or load()
    hits = {
        cls
        for cls, aliases in reg["classes"].items()  # type: ignore[attr-defined]
        for a in aliases
        if _norm(a) == _norm(symbol)
    }
    if len(hits) != 1:
        raise UnknownInstrumentError(
            f"{symbol!r} resolves to {sorted(hits) or 'no class'}: refused"
        )
    return hits.pop()


def _tod_key(tod: dict[str, str]) -> str:
    return f"{tod['tz']} {tod['start']}-{tod['end']}"


def evaluate(
    *,
    family: str,
    instrument: str,
    start: date,
    end: date,
    purpose: str,
    resolution: str,
    tod_excluded: list[str] | tuple[str, ...] = (),
) -> Decision:
    if purpose not in PURPOSES or resolution not in RESOLUTIONS:
        raise ValueError(f"purpose {purpose!r} / resolution {resolution!r}")
    if not start < end:
        raise ValueError("empty period")
    lse.guard(start, end)  # 1. the old guard, unchanged, first
    reg = load()  # 2.
    cls = resolve(instrument, reg)  # 3.
    applied, reasons = [], []
    ceiling = "CONFIRMATORY_ELIGIBLE"
    for c in reg["cells"]:  # type: ignore[attr-defined]
        if not ("*" in c["classes"] or cls in c["classes"]):
            continue
        if not (
            date.fromisoformat(c["start"]) < end
            and start < date.fromisoformat(c["end"])
        ):
            continue
        res = c["resolution"]
        if not (
            res == "any"
            or res == resolution
            or (res == "intraday" and resolution == "daily")
        ):
            continue
        applied.append(c["id"])
        st = c["status"]
        if st in DENY_ALWAYS:
            reasons.append(f"{c['id']} {st} ({c['owner']})")
        elif st == "PROTECTED":
            tod = c.get("tod")
            if resolution == "daily" and tod is not None:
                reasons.append(
                    f"{c['id']} PROTECTED {_tod_key(tod)}: a daily bar contains the window"
                )
            elif tod is None or _tod_key(tod) not in tod_excluded:
                reasons.append(
                    f"{c['id']} PROTECTED {_tod_key(tod) if tod else 'whole day'} not excluded"
                )
        elif st == "SEEN":
            ceiling = "EXPLORATORY"
            if purpose == "confirmation":
                reasons.append(
                    f"{c['id']} SEEN: confirmation impossible ({','.join(c['evidence'])})"
                )
        else:
            reasons.append(f"{c['id']} unknown status {st}")  # fail closed
    if reasons:
        return Decision(False, "DENIED", cls, tuple(applied), tuple(reasons))
    return Decision(True, ceiling, cls, tuple(applied), ())


def check(**kw: object) -> Decision:
    d = evaluate(**kw)  # type: ignore[arg-type]
    if not d.allow:
        raise lse.ForbiddenPartitionError("; ".join(d.reasons))
    return d

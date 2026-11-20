"""EME memory index: as-of visibility, search and the repackaging check (WS-A §4; GR-21).

* visible(as_of) returns only findings with learned_at <= as_of (memory never leaks forward).
* search() is deterministic token matching over hypothesis / mechanism / verdict / family.
* repackaging_check(draft) lists prior findings that overlap a draft, flagging negative ones. It is advisory: it never
  blocks or edits anything itself.
"""
from __future__ import annotations

import json
import re
from dataclasses import fields
from pathlib import Path

from ..schemas import FindingRecord
from .seed import is_negative

_TOK = re.compile(r"[a-z0-9]+")
STOP = {"the", "a", "an", "of", "and", "or", "in", "on", "to", "for", "with", "by", "is", "at", "vs", "as", "be", "than",
        "from", "that", "this", "it", "its", "after", "before", "into", "per", "not", "no", "are", "was", "were"}
OVERLAP_THRESHOLD = 0.5                           # a priori; share of the draft's content tokens found in a finding


def tokens(text: str) -> set[str]:
    return {t for t in _TOK.findall(text.lower()) if t not in STOP and len(t) > 1}


class MemoryIndex:
    def __init__(self, findings: list[FindingRecord]):
        self._f = sorted(findings, key=lambda f: (f.learned_at, f.finding_id))
        self._tok = {f.finding_id: tokens(" ".join([f.hypothesis, f.mechanism, f.verdict, f.family])) for f in self._f}

    @classmethod
    def load(cls, path: Path) -> "MemoryIndex":
        names = [x.name for x in fields(FindingRecord)]
        out = []
        for line in Path(path).read_text().splitlines():
            d = json.loads(line)
            d["evidence_refs"] = tuple(d["evidence_refs"])
            out.append(FindingRecord(**{k: d[k] for k in names}))
        return cls(out)

    def visible(self, as_of: int) -> list[FindingRecord]:
        return [f for f in self._f if f.learned_at <= as_of]

    def search(self, as_of: int, text: str = "", family: str | None = None, negative_only: bool = False,
               source_kind: str | None = None) -> list[tuple[float, FindingRecord]]:
        q = tokens(text)
        hits = []
        for f in self.visible(as_of):
            if family and f.family != family:
                continue
            if source_kind and f.source_kind != source_kind:
                continue
            if negative_only and not is_negative(f.finding_class, f.status, f.verdict):
                continue
            ft = self._tok[f.finding_id]
            score = len(q & ft) / len(q | ft) if q else 1.0
            if score > 0:
                hits.append((round(score, 6), f))
        return sorted(hits, key=lambda x: (-x[0], x[1].finding_id))

    def repackaging_check(self, as_of: int, draft: dict) -> list[dict]:
        q = tokens(" ".join(str(draft.get(k, "")) for k in ("hypothesis", "mechanism", "features")))
        out = []
        for f in self.visible(as_of):
            ft = self._tok[f.finding_id]
            j = len(q & ft) / len(q) if q else 0.0          # overlap coefficient on the draft
            same_family = bool(draft.get("family")) and draft.get("family") == f.family
            if j >= OVERLAP_THRESHOLD or (same_family and j > 0):
                out.append(dict(finding_id=f.finding_id, experiment_id=f.experiment_id, overlap=round(j, 4),
                                same_family=same_family, negative=is_negative(f.finding_class, f.status, f.verdict),
                                verdict=f.verdict[:160]))
        return sorted(out, key=lambda d: (-d["overlap"], d["finding_id"]))

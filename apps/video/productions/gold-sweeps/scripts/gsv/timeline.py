"""Reference time -> final time.

The reference governs timing. Every cue of the Aurum narration is anchored
to the reference caption it replaces. A cue starts where the reference
spacing puts it, unless the previous line is still being spoken, in which
case it waits (ripple). Promotional stretches are cut out.

Any reference moment maps through its nearest preceding anchor cue, so a
visual event keeps its exact offset from the words it belongs to:

    final(t_ref) = final_start(anchor) + (t_ref - ref_start(anchor))

All of it is written to project/timing_map.json for the record.
"""

from __future__ import annotations

import csv
import json
from dataclasses import dataclass
from pathlib import Path

FPS = 30
MIN_GAP = 0.12  # seconds of silence between consecutive lines, at least
CAPTION_TAIL = 0.18
# Promotional stretches of the reference, cut (seconds, reference time).
REMOVED = [(17.20, 20.30)]
REF_EDUCATIONAL_END = 61.00  # the promotional outro starts here
END_CARD_HOLD = 1.1  # after the attribution line finishes


@dataclass
class Cue:
    id: str
    ref: int | None
    caption: str
    ref_start: float
    ref_end: float
    start: float = 0.0
    seconds: float = 0.0

    @property
    def end(self) -> float:
        return self.start + self.seconds


class Timeline:
    def __init__(self, script: dict, segments_csv: Path, narration: dict[str, dict]):
        with open(segments_csv, newline="") as fh:
            segs = {int(r["segment"]): r for r in csv.DictReader(fh)}
        self.cues: list[Cue] = []
        for c in script["cues"]:
            if c["ref"] is None:
                continue
            s = segs[c["ref"]]
            self.cues.append(
                Cue(
                    c["id"],
                    c["ref"],
                    c["caption"],
                    float(s["start_s"]),
                    float(s["end_s"]),
                    seconds=narration[c["id"]]["seconds"],
                )
            )
        # ripple placement
        prev: Cue | None = None
        self.shifts: list[dict] = []
        for cue in self.cues:
            if prev is None:
                natural = cue.ref_start
            else:
                natural = (
                    prev.start
                    + (cue.ref_start - prev.ref_start)
                    - self._removed_between(prev.ref_start, cue.ref_start)
                )
            cue.start = round(max(natural, (prev.end + MIN_GAP) if prev else 0.0), 3)
            self.shifts.append(
                {
                    "cue": cue.id,
                    "natural": round(natural, 3),
                    "start": cue.start,
                    "pushed_by": round(cue.start - natural, 3),
                }
            )
            prev = cue
        # the attribution line on the end card
        last = self.cues[-1]
        end_card_start = self.map(REF_EDUCATIONAL_END)
        credit = next(c for c in script["cues"] if c["ref"] is None)
        self.credit = Cue(
            credit["id"],
            None,
            credit["caption"],
            REF_EDUCATIONAL_END,
            REF_EDUCATIONAL_END,
            start=round(max(end_card_start + 0.55, last.end + 0.5), 3),
            seconds=narration[credit["id"]]["seconds"],
        )
        self.end_card_start = end_card_start
        self.duration = round(self.credit.end + END_CARD_HOLD, 3)

    @staticmethod
    def _removed_between(a: float, b: float) -> float:
        return sum(max(0.0, min(b, w1) - max(a, w0)) for w0, w1 in REMOVED)

    def map(self, t: float) -> float:
        """Reference seconds -> final seconds."""
        for w0, w1 in REMOVED:
            if w0 <= t < w1:
                return self.map(w0 - 1e-6)
        if t < self.cues[0].ref_start:
            return t + (self.cues[0].start - self.cues[0].ref_start)
        anchor = self.cues[0]
        for c in self.cues:
            if c.ref_start <= t:
                anchor = c
        if self._removed_between(anchor.ref_start, t) > 0:
            nxt = next(c for c in self.cues if c.ref_start > anchor.ref_start)
            return nxt.start + (t - nxt.ref_start)
        return anchor.start + (t - anchor.ref_start)

    def all_cues(self) -> list[Cue]:
        return [*self.cues, self.credit]

    def record(self, path: Path) -> None:
        path.write_text(
            json.dumps(
                {
                    "fps": FPS,
                    "duration_s": self.duration,
                    "frames": round(self.duration * FPS),
                    "removed_reference_spans_s": REMOVED
                    + [[REF_EDUCATIONAL_END, 67.87]],
                    "end_card_start_s": round(self.end_card_start, 3),
                    "cues": [
                        {
                            "id": c.id,
                            "ref_caption": c.ref,
                            "ref_start_s": c.ref_start,
                            "ref_end_s": c.ref_end,
                            "start_s": c.start,
                            "end_s": round(c.end, 3),
                            "start_frame": round(c.start * FPS),
                            "end_frame": round(c.end * FPS),
                            "offset_from_reference_s": (
                                round(c.start - c.ref_start, 3) if c.ref else None
                            ),
                            "caption": c.caption,
                        }
                        for c in self.all_cues()
                    ],
                    "ripple": self.shifts,
                },
                indent=1,
                ensure_ascii=False,
            )
        )

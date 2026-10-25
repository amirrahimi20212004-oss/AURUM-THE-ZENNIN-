"""Narration time is the clock.

Episode 01 was keyed to a reference video's clock. Episode 02 has no
reference, so the narration itself is the clock: each line starts a set
pause after the previous one ends (pauses follow episode 01's measured
rhythm: 0.12 s inside a sentence, about 0.3 between phrases, 0.45-0.6
between sentences, about 0.9 at a beat change), and every visual keyframe
is written against the line it illustrates:

    T("c07")        the moment the narrator starts "Closed higher? Buy at 9:35."
    T("c07", 0.6)   0.6 s into that line
    T.end("c07")    the moment the line ends

A recorded voice-over changes line lengths; the whole picture follows.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

FPS = 30
END_CARD_HOLD = 1.0  # after the last line (episode 01: 1.1)
SCENE_LEAD = 0.55  # a scene arrives this long before its first line
# scenes that need a beat of picture before their first line
LEADS = {"curve": 0.9}


@dataclass
class Cue:
    id: str
    scene: str
    caption: str
    pause: float
    start: float = 0.0
    seconds: float = 0.0

    @property
    def end(self) -> float:
        return self.start + self.seconds


class Timeline:
    def __init__(self, script: dict, narration: dict[str, dict]):
        self.cues: list[Cue] = []
        t = 0.0
        for c in script["cues"]:
            cue = Cue(c["id"], c["scene"], c["caption"], float(c["pause"]))
            cue.start = round(t + cue.pause, 3)
            cue.seconds = narration[c["id"]]["seconds"]
            t = cue.end
            self.cues.append(cue)
        self.by_id = {c.id: c for c in self.cues}
        self.duration = round(self.cues[-1].end + END_CARD_HOLD, 3)
        self.end_card_start = self.scene_in("end")

    # the clock -----------------------------------------------------------------------
    def __call__(self, key: str | float, off: float = 0.0) -> float:
        if isinstance(key, str):
            return self.by_id[key].start + off
        return float(key) + off

    @property
    def map(self) -> Timeline:
        """What the compositor passes to scenes as their clock: the timeline itself."""
        return self

    def end(self, cid: str, off: float = 0.0) -> float:
        return self.by_id[cid].end + off

    def scene_cues(self, scene: str) -> list[Cue]:
        return [c for c in self.cues if c.scene == scene]

    def scene_in(self, scene: str) -> float:
        first = self.scene_cues(scene)[0]
        return (
            0.0
            if first is self.cues[0]
            else round(first.start - LEADS.get(scene, SCENE_LEAD), 3)
        )

    def all_cues(self) -> list[Cue]:
        return self.cues

    def record(self, path: Path) -> None:
        path.write_text(
            json.dumps(
                {
                    "fps": FPS,
                    "duration_s": self.duration,
                    "frames": round(self.duration * FPS),
                    "clock": "narration: each line starts `pause` seconds after the previous line ends",
                    "cues": [
                        {
                            "id": c.id,
                            "scene": c.scene,
                            "pause_before_s": c.pause,
                            "start_s": c.start,
                            "end_s": round(c.end, 3),
                            "start_frame": round(c.start * FPS),
                            "end_frame": round(c.end * FPS),
                            "caption": c.caption,
                        }
                        for c in self.cues
                    ],
                },
                indent=1,
                ensure_ascii=False,
            )
        )

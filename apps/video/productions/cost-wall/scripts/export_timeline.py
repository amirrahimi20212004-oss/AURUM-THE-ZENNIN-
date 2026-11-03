"""Export the frame-accurate narration and animation map from the scene code.

Every keyframe in the scenes is written as T("<line>", <offset>). Running each
scene once with a recording clock captures every keyframe: the line it is tied
to, its offset into that line, its final time and frame, and the source line
that uses it. The record cannot drift from what is rendered.

Writes project/animation_timeline.json.
"""

from __future__ import annotations

import inspect
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1] / "gold-sweeps" / "scripts"), str(HERE.parents[1] / "closest-edge" / "scripts")]

from cw.compose import load  # noqa: E402
from gsv.core import FPS, Canvas  # noqa: E402
from gsv.stage import View  # noqa: E402

ROOT = HERE.parent


class Recorder:
    """Stands in for the timeline while a scene draws, writing down every call."""

    def __init__(self, tl, scene: str, rows: list[dict]) -> None:
        self.tl, self.scene, self.rows, self.seen = tl, scene, rows, set()

    def _note(self, kind: str, cue: str | None, off: float, t: float) -> None:
        f = inspect.stack()[2]
        key = (f.filename, f.lineno, cue, off, kind)
        if key in self.seen:
            return
        self.seen.add(key)
        code = (f.code_context or [""])[0].strip()
        self.rows.append(
            {
                "scene": self.scene,
                "cue": cue,
                "offset_s": off,
                "kind": kind,
                "final_s": round(t, 3),
                "frame": round(t * FPS),
                "source": f"{Path(f.filename).name}:{f.lineno}",
                "code": code[:150],
            }
        )

    def __call__(self, key, off: float = 0.0) -> float:
        t = self.tl(key, off)
        if t > -1e8:
            self._note("start+", key if isinstance(key, str) else None, off, t)
        return t

    def end(self, cid: str, off: float = 0.0) -> float:
        t = self.tl.end(cid, off)
        self._note("end+", cid, off, t)
        return t

    def scene_in(self, scene: str) -> float:
        t = self.tl.scene_in(scene)
        self._note("scene_in", None, 0.0, t)
        return t

    @property
    def by_id(self):
        return self.tl.by_id


def main() -> None:
    prod = load()
    tl = prod.timeline
    rows: list[dict] = []
    placements = []
    for layer, p in enumerate(prod.placements):
        placements.append(
            {
                "layer": layer,
                "scene": type(p.scene).__name__,
                "key": p.scene.key,
                "in_s": round(p.t_in, 3),
                "out_s": round(p.t_out, 3),
                "in_frame": round(p.t_in * FPS),
                "out_frame": round(p.t_out * FPS),
                "dissolve_in_s": p.din,
                "dissolve_out_s": p.dout,
            }
        )
        rec = Recorder(tl, p.scene.key, rows)
        # sample the scene across its span so every time-gated branch runs
        t = p.t_in
        while t <= min(p.t_out, tl.duration):
            # the stage world draws through its camera (gsv/stage.py)
            p.scene.draw(View(Canvas(1), prod.camera.at(t)) if getattr(prod, "stage", None) else Canvas(1), t, rec)
            t += 0.25
    rows.sort(key=lambda r: (r["final_s"], r["scene"]))
    (ROOT / "project" / "animation_timeline.json").write_text(
        json.dumps(
            {
                "fps": FPS,
                "frames": prod.frames,
                "duration_s": tl.duration,
                "clock": "keyframes are offsets into narration lines: T(line, offset)",
                "placements": placements,
                "keyframes": rows,
                "captions": [
                    {
                        "cue": c.id,
                        "start_frame": round(c.start * FPS),
                        "end_frame": round(c.end * FPS),
                        "fade_in_s": 0.12,
                        "fade_out_s": 0.14,
                        "text": c.caption,
                    }
                    for c in tl.all_cues()
                ],
            },
            indent=1,
            ensure_ascii=False,
        )
    )
    print(f"{len(rows)} keyframes across {len(placements)} scenes")


if __name__ == "__main__":
    main()

"""Export the frame-indexed animation timeline from the scene code itself.

Every keyframe in the scenes is written as K(<reference time>). Running each
scene once with a recording K captures every keyframe with its reference
time, final time, frame and the line of code that uses it, so this record
cannot drift from what is rendered.

Writes project/animation_timeline.json and AURUM_SHOT_BREAKDOWN.csv (final).
"""

from __future__ import annotations

import csv
import inspect
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from gsv.compose import load
from gsv.core import FPS, Canvas
from reference_shots import SHOTS

ROOT = Path(__file__).resolve().parents[1]

EASING = {
    "rise": "fade + 5 px upward drift, 0.32 s, cubic ease-out",
    "fade_in": "opacity, cubic ease-out",
    "ramp": "linear progress, eased by the caller (cubic in-out for camera moves)",
    "level": "line wipe left to right, 0.5-0.6 s, cubic ease-out",
    "ring": "ring pop with 35% overshoot, 0.25 s",
    "schedule": "candles appear evenly between the two times; each develops over ~0.1 s",
    "counter": "count-up, cubic ease-out (fitted to the reference's sampled values)",
}


def classify(code: str) -> str:
    for key in (
        "schedule",
        "rise",
        "ch.level",
        "ch.ring",
        "fade_in",
        "ramp",
        "ease_out(ramp",
    ):
        if key in code:
            return {
                "ch.level": "level",
                "ch.ring": "ring",
                "ease_out(ramp": "counter",
            }.get(key, key)
    return "keyframe"


def main() -> None:
    prod = load()
    tl = prod.timeline
    rows = []
    placements = []
    for layer, p in enumerate(prod.placements):
        name = type(p.scene).__name__
        placements.append(
            {
                "layer": layer,
                "scene": name,
                "ref_in_s": p.scene.ref_in,
                "in_s": round(p.t_in, 3),
                "out_s": round(p.t_out, 3),
                "in_frame": round(p.t_in * FPS),
                "out_frame": round(p.t_out * FPS),
                "dissolve_in_s": p.din,
                "dissolve_out_s": p.dout,
            }
        )
        seen: set[tuple[int, float]] = set()

        def rec(
            t: float, _name: str = name, _seen: set = seen, _layer: int = layer
        ) -> float:
            f = inspect.stack()[1]
            code = (f.code_context or [""])[0].strip()
            key = (f.lineno, t)
            if key not in _seen:
                _seen.add(key)
                fin = tl.map(t)
                rows.append(
                    {
                        "scene": _name,
                        "layer": _layer,
                        "ref_s": t,
                        "final_s": round(fin, 3),
                        "frame": round(fin * FPS),
                        "kind": classify(code),
                        "source": f"{Path(f.filename).name}:{f.lineno}",
                        "code": code[:140],
                    }
                )
            return tl.map(t)

        p.scene.draw(Canvas(1), p.t_out, rec)
    rows.sort(key=lambda r: (r["final_s"], r["layer"]))
    (ROOT / "project" / "animation_timeline.json").write_text(
        json.dumps(
            {
                "fps": FPS,
                "frames": prod.frames,
                "duration_s": tl.duration,
                "layer_order": "scenes are drawn in placement order; within a scene, in source order",
                "easing": EASING,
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

    # final shot breakdown, with the reference/final correspondence
    with open(ROOT / "final" / "AURUM_SHOT_BREAKDOWN.csv", "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(
            [
                "shot",
                "name",
                "ref_start_s",
                "ref_end_s",
                "final_start_s",
                "final_end_s",
                "final_start_frame",
                "final_end_frame",
                "kept",
                "aurum_changes",
                "transition_out",
            ]
        )
        changes = {
            "S01": "Aurum header; headline reworded ('IT LOOKS CONVINCING.' / 'BUT IS IT AN EDGE?'); levels in Aurum green; illustrative candles",
            "S02": "same layout and timing; illustrative candles; Aurum palette",
            "S03": "panel labels 'EX. 01-06' instead of years (paths are illustrative); headline 'LOOKS LIKE AN EDGE…'; promotional box removed",
            "S04": "headline 'WHAT HAPPENS / WHEN YOU TRADE IT?'",
            "S05": "label 'A COIN FLIP'; marker wobbles before settling",
            "S06": "same figures and layout",
            "S07": "same question, panels and result",
            "S08": "'EDGE? NOT FOUND.' instead of 'NO.' (no significant advantage is an absence of evidence)",
            "S09": "removed: promotional outro; replaced by Aurum end card with attribution",
            "S10": "removed: platform end card",
        }
        for s in SHOTS:
            kept = s["id"] not in ("S09", "S10")
            fs = tl.map(s["start_s"]) if kept else tl.end_card_start
            fe = tl.map(s["end_s"]) if kept else tl.duration
            w.writerow(
                [
                    s["id"],
                    s["name"],
                    s["start_s"],
                    s["end_s"],
                    round(fs, 3),
                    round(fe, 3),
                    round(fs * FPS),
                    round(fe * FPS),
                    "yes" if kept else "no",
                    changes[s["id"]],
                    s["transition_out"],
                ]
            )
    print(f"{len(rows)} keyframes across {len(placements)} scenes")


if __name__ == "__main__":
    main()

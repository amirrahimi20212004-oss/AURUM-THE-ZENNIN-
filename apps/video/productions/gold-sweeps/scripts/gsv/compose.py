"""One frame = background + active scenes (with their dissolves) + chrome + caption."""

from __future__ import annotations

import json
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path

from PIL import Image

from . import captions
from .core import FPS, Canvas, window
from .narration import build as build_narration
from .scenes import credit, frame_chrome
from .timeline import Timeline

ROOT = Path(__file__).resolve().parents[2]


@dataclass
class Placement:
    scene: object
    t_in: float
    t_out: float
    din: float
    dout: float


@dataclass
class Production:
    timeline: Timeline
    narration: dict = field(default_factory=dict)
    placements: list[Placement] = field(default_factory=list)
    credit_span: tuple[float, float] = (0.0, 0.0)
    # episode hooks; None keeps episode 01's header and credit line
    chrome: Callable | None = None
    credit_draw: Callable | None = None
    # the motion upgrade (gsv/fx.py): camera, set, light, echo transitions, karaoke
    fx: bool = False

    @property
    def K(self):  # noqa: N802
        return self.timeline.map

    @property
    def frames(self) -> int:
        return round(self.timeline.duration * FPS)


def load(scene_list: list[tuple[object, float, float]] | None = None) -> Production:
    script = json.loads((ROOT / "project" / "script.json").read_text())
    narration = build_narration(
        ROOT / "project" / "script.json", ROOT / "assets" / "audio" / "narration"
    )
    tl = Timeline(
        script, ROOT / "reference_analysis" / "subtitle_segments.csv", narration
    )
    prod = Production(tl, narration)
    from .scenes2 import SCENES  # late import: scenes are registered there

    for scene, din, dout in scene_list or SCENES:
        prod.placements.append(
            Placement(
                scene,
                tl.map(scene.ref_in),
                scene.end(tl) if hasattr(scene, "end") else tl.map(scene.ref_out),
                din,
                dout,
            )
        )
    prod.credit_span = (tl.map(4.6), tl.end_card_start + 0.2)
    return prod


def render_frame(prod: Production, i: int, ss: int = 2) -> tuple[Image.Image, list]:
    if getattr(prod, "stage", None) is not None:  # the stage style (gsv/stage.py)
        from .stage import render_frame as stage_frame

        return stage_frame(prod, i, ss)
    if prod.fx:
        from .fx import render_frame as fx_frame

        return fx_frame(prod, i, ss)
    now = i / FPS
    cv = Canvas(ss)
    K = prod.K
    for p in prod.placements:
        # dip through dark, as measured on the reference: the outgoing scene is
        # mostly gone before the incoming one rises (20% overlap)
        a = window(now, p.t_in, p.t_out - 0.8 * p.dout, p.din, p.dout)
        if a <= 0:
            continue
        cv.alpha = a
        p.scene.draw(cv, now, K)
    cv.alpha = 1.0
    (prod.chrome or frame_chrome)(cv, now, K, prod.timeline.duration)
    if prod.credit_draw is not None:
        prod.credit_draw(cv, now)
    else:
        credit(cv, now, *prod.credit_span)
    cues = prod.timeline.all_cues()
    for c, nxt in zip(cues, [*cues[1:], None], strict=True):
        # a caption is gone before the next one appears
        t_out = c.end + 0.16 if nxt is None else min(c.end + 0.16, nxt.start - 0.16)
        if c.start - 0.15 <= now <= t_out + 0.2:
            captions.draw(cv, c.caption, now, c.start, t_out)
    return cv.finish(), cv.boxes

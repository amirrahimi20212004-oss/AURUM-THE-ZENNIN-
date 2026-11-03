"""Episode 12 on the stage style: one world, one camera, no cuts.

The narration clock and voice are episode 02's (`ce.timeline`, `ce.voice`,
here with the Kokoro narrator). The picture is `gsv.stage`: the world in
`scenes.py` and the camera below, whose moves are the references' measured
vocabulary (style bible, section 14), timed to the lines they illustrate.
The last move returns to the opening framing, so the episode loops.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
for p in (ROOT.parent / "gold-sweeps" / "scripts", ROOT.parent / "closest-edge" / "scripts"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

from ce.timeline import Timeline  # noqa: E402
from ce.voice import build as speak  # noqa: E402
from gsv.compose import Placement, Production  # noqa: E402
from gsv.core import GREY, WHITE, Canvas, ease_out, fade_in, ramp  # noqa: E402
from gsv.scenes import L, R, label  # noqa: E402
from gsv.stage import AMBER, Camera, Move  # noqa: E402

from .data import resolved_script  # noqa: E402
from .scenes import World  # noqa: E402

# framings (cx, cy, zoom) in world units
INTRO = (598.0, 1150.0, 0.27)  # the whole world, far and dim, behind the house intro
YEARS = (288.0, 560.0, 1.0)
YEARS_IN = (300.0, 560.0, 1.1)
MKTS = (908.0, 540.0, 1.0)
WALL = (288.0, 1150.0, 1.0)
SIGNAL = (220.0, 1170.0, 1.25)
WALL_OUT = (300.0, 1120.0, 0.92)
FAKE = (908.0, 1160.0, 1.0)
FAKE_IN = (900.0, 1150.0, 1.6)
PLAN = (288.0, 1760.0, 1.0)
ROW = [(288.0, 1760.0 + 8 * k, 1.03 + 0.01 * k) for k in range(4)]  # all four rows stay in frame
GAPW = (300.0, 1160.0, 1.15)
MISSING = (380.0, 1215.0, 1.25)


def camera(T) -> Camera:  # noqa: N803
    def mv(cue: str, off: float, dur: float, to: tuple[float, float, float], kind: str) -> Move:
        return Move(T(cue, off), dur, *to, kind)

    return Camera(INTRO, [
        Move(0.0, 3.6, 598.0, 1150.0, 0.31, "drift"),  # behind the intro, a slow push on the whole world
        mv("c01", -0.4, 0.45, YEARS, "punch"),  # ... then the camera punches into the years
        mv("c03", 0.0, 2.4, YEARS_IN, "drift"),
        mv("c04", 0.0, 0.55, MKTS, "whip"),
        mv("c05", 0.0, 0.9, WALL, "tilt"),  # down to the wall
        mv("c06", 0.0, 1.2, SIGNAL, "drift"),
        mv("c07", 0.0, 0.8, WALL_OUT, "pull"),
        mv("c08", 0.0, 0.6, FAKE, "whip"),
        mv("c09", 0.0, 0.4, FAKE_IN, "punch"),
        mv("c09b", 0.0, 0.7, FAKE, "pull"),
        mv("c10", 0.0, 0.9, PLAN, "tilt"),  # down to the blueprint
        mv("c11", 0.0, 0.8, ROW[0], "drift"),
        mv("c12", 0.0, 0.8, ROW[1], "drift"),
        mv("c13", 0.0, 0.9, GAPW, "tilt"),  # up to the wall: the bar grows
        mv("c14", 0.0, 0.9, ROW[2], "tilt"),
        mv("c15", 0.0, 0.8, ROW[3], "drift"),
        mv("c16", 0.0, 0.8, PLAN, "pull"),
        mv("c16b", 0.0, 0.9, MISSING, "tilt"),  # up to the gap that is left
        mv("c17", 0.0, 1.2, YEARS, "loop"),  # back to where it began
    ])


def chrome(cv: Canvas, now: float, T, duration: float) -> None:  # noqa: N803
    """Episode 01's header, with this episode's tag."""
    a = fade_in(now, 0.33, 0.35)
    out = 1 - ramp(now, duration - 0.5, 0.5)
    label(cv, L, 124, "AURUM", a * out, WHITE, 7.4, tracking=3.4, key="b")
    label(cv, R, 124, "THE COST WALL", a * out, GREY, 7.4, anchor="rs", tracking=3.2)


def make_overlay(prod: Production):
    T = prod.K  # noqa: N806
    t_end = T("c17", -0.3)

    def credit(cv: Canvas, now: float) -> None:
        a = fade_in(now, 0.6, 0.4) * (1 - ramp(now, t_end, 0.3))
        label(cv, 288, 842, "AURUM P810 · P812 · THE OPENING-RANGE BREAKOUT, TESTED", a * 0.85, GREY, 5.0, anchor="ms", tracking=1.2)

    def extra(cv: Canvas, now: float) -> None:
        if now >= t_end:  # the end card, over the world
            g = ease_out(ramp(now, t_end, 0.5))
            cv.rect(0, 0, 576, 1024, "#03040C", 0.78 * g)
            cv.rect(L, 318, L + 2.0, 318 + 62 * g, AMBER, g)
            label(cv, L + 14, 346, "AURUM", g, WHITE, 22.0, tracking=8.0, key="xb")
            label(cv, L + 15, 366, "QUANTITATIVE RESEARCH", g, GREY, 7.4, tracking=3.2)
            g2 = ease_out(ramp(now, t_end + 0.5, 0.4))
            label(cv, L + 15, 428, "RESEARCH  ·  AURUM P810 · P812", g2, WHITE, 8.6, tracking=2.8, key="b")
            label(cv, L + 15, 444, "THE SIGNAL IS REAL · COST IS THE WALL", g2, AMBER, 7.4, tracking=2.4, key="b")
            label(cv, L + 15, 458, "NOT TRADING OR FINANCIAL ADVICE", g2, GREY, 7.4, tracking=2.4)

    return credit, extra


def narration() -> tuple[dict, dict]:
    script = resolved_script()
    resolved = ROOT / "project" / "script_resolved.json"
    text = json.dumps(script, indent=1, ensure_ascii=False)
    if not resolved.exists() or resolved.read_text() != text:
        resolved.write_text(text)
    audio = ROOT / "assets" / "audio" / "narration"
    nar, pauses = speak(script, audio)
    for c in script["cues"]:  # the rests the punctuation asked for are the timeline's pauses
        c["pause"] = pauses[c["id"]]
    used = {Path(v["path"]).name for v in nar.values()}
    for f in audio.glob("c*.wav"):
        if f.name not in used:
            f.unlink()
    for f in audio.glob("c*.rests.json"):
        if not any(u.split("-")[1][:10] in f.name for u in used):
            f.unlink()
    return script, nar


def load() -> Production:
    script, nar = narration()
    tl = Timeline(script, nar)
    prod = Production(tl, nar)
    world = World()
    prod.placements.append(Placement(world, 0.0, tl.duration + 1.0, 0.01, 0.01))
    prod.stage = world
    prod.camera = camera(prod.K)
    prod.chrome = chrome
    prod.credit_draw, prod.overlay_extra = make_overlay(prod)
    prod.intro = (0.0, prod.K("c01", -0.15))  # the house intro (gsv.stage.intro, style bible 15)
    cues = {c["id"]: c for c in script["cues"]}
    order = tl.all_cues()
    prod.heads = []
    for c, nxt in zip(order, [*order[1:], None], strict=True):
        if cues[c.id].get("head"):
            t1 = nxt.start - 0.06 if nxt is not None else tl.duration
            prod.heads.append((c.start - 0.08, t1, cues[c.id]["head"], cues[c.id]["tone"]))
    prod.moods = [(c.start - 0.2, cues[c.id]["mood"]) for c in order]
    prod.keys = {c.id: set(cues[c.id].get("keys", [])) for c in order}
    return prod


def impact_beats(prod: Production) -> list[float]:
    """The landings: the wall rises, the fake fails, the bar grows, the gap that is left."""
    tl = prod.timeline
    return [tl("c05", 0.6), tl("c09", 0.4), tl("c13", 0.5), tl("c16b", 0.8)]

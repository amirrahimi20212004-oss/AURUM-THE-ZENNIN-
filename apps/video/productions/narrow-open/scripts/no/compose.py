"""Episode 10 on the stage style: one world, one camera, no cuts.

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

from .data import E, resolved_script  # noqa: E402
from .scenes import World  # noqa: E402

# framings (cx, cy, zoom) in world units
INTRO = (598.0, 420.0, 0.30)  # the whole world, far and dim, behind the house intro
HOOK = (320.0, 590.0, 0.95)
OPEN = (150.0, 760.0, 1.7)
OPEN_IN = (130.0, 775.0, 1.95)
BREAK = (230.0, 740.0, 1.35)
STOP = (210.0, 775.0, 1.5)
TARGET = (300.0, 560.0, 1.0)
TRADES = (290.0, 560.0, 0.9)
SUSPECTS = (288.0, 1180.0, 1.0)
SUSPECTS_IN = (288.0, 1188.0, 1.12)
BOX_1 = (140.0, 780.0, 1.6)
BOX_2 = (120.0, 780.0, 2.6)
QBOARD = (908.0, 1180.0, 1.0)
QBOARD_5 = (980.0, 1180.0, 1.1)
QBOARD_OUT = (908.0, 1170.0, 0.92)
BOTH = (598.0, 180.0, 0.30)
FEES = (288.0, 1750.0, 1.0)
FEES_IN = (250.0, 1760.0, 1.15)


def camera(T) -> Camera:  # noqa: N803
    def mv(cue: str, off: float, dur: float, to: tuple[float, float, float], kind: str) -> Move:
        return Move(T(cue, off), dur, *to, kind)

    return Camera(INTRO, [
        Move(0.0, 3.6, 598.0, 430.0, 0.34, "drift"),  # behind the intro, a slow push on the whole world
        mv("c01", -0.4, 0.45, HOOK, "punch"),  # ... then the camera punches into the hook
        mv("c01", 0.2, 3.2, (320.0, 575.0, 1.06), "drift"),  # reference A's slow push on the hook
        mv("c02", 0.0, 0.7, OPEN, "tilt"),  # down to the open: accelerates, lands hard
        mv("c03", 0.0, 1.0, OPEN_IN, "drift"),
        mv("c04", 0.0, 0.8, BREAK, "pull"),
        mv("c05", 0.0, 0.8, STOP, "drift"),
        mv("c06", 0.4, 1.9, TARGET, "drift"),  # follows the ruler up to the target
        mv("c07", 0.0, 0.8, TRADES, "pull"),
        mv("c08", 0.0, 0.9, SUSPECTS, "tilt"),
        mv("c09", 0.0, 1.6, SUSPECTS_IN, "drift"),
        mv("c10", 0.0, 0.5, (288.0, 1190.0, 0.98), "pull"),
        mv("c11", 0.0, 0.55, BOX_1, "whip"),  # whip back to the box ...
        mv("c11", 0.6, 0.33, BOX_2, "punch"),  # ... and punch in, x1.6
        mv("c12", 0.0, 0.6, QBOARD, "whip"),
        mv("c13", 0.0, 0.9, QBOARD_5, "drift"),
        mv("c14", 0.0, 0.7, QBOARD_OUT, "pull"),
        mv("c15", 0.0, 1.8, BOTH, "reveal"),  # reference B's long pull back
        mv("c16", 0.3, 2.6, (598.0, 190.0, 0.32), "drift"),
        mv("c17", 0.0, 1.0, FEES, "tilt"),
        mv("c18", 0.0, 1.2, FEES_IN, "drift"),
        mv("c19", 0.0, 1.3, HOOK, "loop"),  # back to the opening framing: the end meets the start
    ])


def chrome(cv: Canvas, now: float, T, duration: float) -> None:  # noqa: N803
    """Episode 01's header, with this episode's tag."""
    a = fade_in(now, 0.33, 0.35)
    out = 1 - ramp(now, duration - 0.5, 0.5)
    label(cv, L, 124, "AURUM", a * out, WHITE, 7.4, tracking=3.4, key="b")
    label(cv, R, 124, "THE NARROW OPEN", a * out, GREY, 7.4, anchor="rs", tracking=3.2)


def make_overlay(prod: Production):
    T = prod.K  # noqa: N806
    drawn = [(T("c01", -0.2), T("c08", 0.0)), (T("c11", 0.0), T("c12", 0.0)), (T("c15", 0.0), T("c17", 0.8)), (T("c19", 0.0), 1e9)]
    t_end = T("c20", -0.3)

    def credit(cv: Canvas, now: float) -> None:
        a = fade_in(now, 0.6, 0.4) * (1 - ramp(now, t_end, 0.3))
        label(cv, 288, 842, f"AURUM P804 · P805 · {E['candles']} FIVE-MINUTE CANDLES, {E['years']}", a * 0.85,
              GREY, 5.0, anchor="ms", tracking=1.2)

    def extra(cv: Canvas, now: float) -> None:
        if any(a <= now < b for a, b in drawn) and now < t_end:
            label(cv, 288, 246, "CHARTS DRAWN TO EXPLAIN THE RULE · ILLUSTRATION", 0.85, GREY, 4.8, anchor="ms", tracking=1.2)
        if now >= t_end:  # the end card, over the world
            g = ease_out(ramp(now, t_end, 0.5))
            cv.rect(0, 0, 576, 1024, "#03040C", 0.78 * g)
            cv.rect(L, 318, L + 2.0, 318 + 62 * g, AMBER, g)
            label(cv, L + 14, 346, "AURUM", g, WHITE, 22.0, tracking=8.0, key="xb")
            label(cv, L + 15, 366, "QUANTITATIVE RESEARCH", g, GREY, 7.4, tracking=3.2)
            g2 = ease_out(ramp(now, t_end + 0.5, 0.4))
            label(cv, L + 15, 428, "RESEARCH  ·  AURUM P804 · P805", g2, WHITE, 8.6, tracking=2.8, key="b")
            label(cv, L + 15, 444, "MIND THE GEOMETRY", g2, AMBER, 7.4, tracking=2.4, key="b")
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
    """The landings: the open, the target, the punch on the box, the ratio, the catch."""
    tl = prod.timeline
    return [tl("c02", 0.9), tl("c06", 2.3), tl("c11", 0.9), tl("c14", 0.4), tl("c17", 0.2)]

"""Episode 11 on the stage style: one world, one camera, no cuts.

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
INTRO = (598.0, 1060.0, 0.28)  # the whole world, far and dim, behind the house intro
LOG = (288.0, 1150.0, 1.0)
CARD = (285.0, 1140.0, 2.0)
OPEN = (150.0, 660.0, 1.6)
OPEN_IN = (170.0, 665.0, 1.75)
DAY = (300.0, 640.0, 1.0)
FOLLOW_A = (200.0, 620.0, 1.2)
FOLLOW_B = (400.0, 600.0, 1.2)
CLOSE_TAG = (450.0, 600.0, 1.35)
MONEY = (908.0, 590.0, 1.0)
MONEY_IN = (920.0, 600.0, 1.1)
COSTS = (908.0, 600.0, 1.0)
COINS = (908.0, 1150.0, 1.0)
TAIL = (1060.0, 1160.0, 1.9)
TRADES = (288.0, 1610.0, 1.0)
TRADES_IN = (300.0, 1640.0, 1.15)
PASS = (908.0, 1560.0, 1.0)
YEARS = (908.0, 1810.0, 1.15)
ALL = (598.0, 1060.0, 0.30)


def camera(T) -> Camera:  # noqa: N803
    def mv(cue: str, off: float, dur: float, to: tuple[float, float, float], kind: str) -> Move:
        return Move(T(cue, off), dur, *to, kind)

    return Camera(INTRO, [
        Move(0.0, 3.6, 598.0, 1070.0, 0.32, "drift"),  # behind the intro, a slow push on the whole world
        mv("c01", -0.4, 0.45, LOG, "punch"),  # ... then the camera punches into the research log
        mv("c02", 0.0, 0.45, CARD, "punch"),  # the one still open
        mv("c02b", 0.2, 1.6, (285.0, 1140.0, 1.7), "pull"),
        mv("c03", 0.0, 0.8, OPEN, "tilt"),  # up to the open
        mv("c04", 0.0, 1.0, OPEN_IN, "drift"),
        mv("c05", 0.0, 1.1, DAY, "pull"),
        mv("c06", 0.0, 0.4, FOLLOW_A, "whip"),
        mv("c06", 0.4, 2.4, FOLLOW_B, "drift"),  # follows the average path as it draws
        mv("c06b", 0.0, 0.5, CLOSE_TAG, "punch"),
        mv("c07", 0.0, 0.6, MONEY, "whip"),
        mv("c08", 0.0, 1.6, MONEY_IN, "drift"),
        mv("c08b", 0.0, 0.45, COSTS, "punch"),
        mv("c09", 0.0, 0.9, COINS, "tilt"),
        mv("c10", 0.0, 0.4, TAIL, "punch"),
        mv("c11", 0.0, 0.7, COINS, "pull"),
        mv("c12", 0.0, 0.6, TRADES, "whip"),
        mv("c13", 0.0, 1.4, TRADES_IN, "drift"),
        mv("c14", 0.0, 0.6, PASS, "whip"),
        mv("c15", 0.0, 1.2, YEARS, "drift"),
        mv("c16", 0.0, 1.8, ALL, "reveal"),  # the whole story at once
        mv("c16b", 0.3, 3.0, (598.0, 1060.0, 0.33), "drift"),
        mv("c17", 0.0, 1.2, LOG, "loop"),  # back to where it began
    ])


def chrome(cv: Canvas, now: float, T, duration: float) -> None:  # noqa: N803
    """Episode 01's header, with this episode's tag."""
    a = fade_in(now, 0.33, 0.35)
    out = 1 - ramp(now, duration - 0.5, 0.5)
    label(cv, L, 124, "AURUM", a * out, WHITE, 7.4, tracking=3.4, key="b")
    label(cv, R, 124, "THE CLOSEST CALL", a * out, GREY, 7.4, anchor="rs", tracking=3.2)


def make_overlay(prod: Production):
    T = prod.K  # noqa: N806
    drawn = [(T("c03", 0.0), T("c06", 0.0))]  # the rule's diagram; everything else is data
    t_end = T("c17", -0.3)

    def credit(cv: Canvas, now: float) -> None:
        a = fade_in(now, 0.6, 0.4) * (1 - ramp(now, t_end, 0.3))
        label(cv, 288, 842, "AURUM P808 · P911 · P912 · THE OPENING DRIFT", a * 0.85, GREY, 5.0, anchor="ms", tracking=1.2)

    def extra(cv: Canvas, now: float) -> None:
        if any(a <= now < b for a, b in drawn):
            label(cv, 288, 246, "THE RULE, DRAWN TO EXPLAIN IT · ILLUSTRATION", 0.85, GREY, 4.8, anchor="ms", tracking=1.2)
        if now >= t_end:  # the end card, over the world
            g = ease_out(ramp(now, t_end, 0.5))
            cv.rect(0, 0, 576, 1024, "#03040C", 0.78 * g)
            cv.rect(L, 318, L + 2.0, 318 + 62 * g, AMBER, g)
            label(cv, L + 14, 346, "AURUM", g, WHITE, 22.0, tracking=8.0, key="xb")
            label(cv, L + 15, 366, "QUANTITATIVE RESEARCH", g, GREY, 7.4, tracking=3.2)
            g2 = ease_out(ramp(now, t_end + 0.5, 0.4))
            label(cv, L + 15, 428, "RESEARCH  ·  AURUM P808 · P911 · P912", g2, WHITE, 8.6, tracking=2.8, key="b")
            label(cv, L + 15, 444, "NOT PROVEN · NOT RULED OUT", g2, AMBER, 7.4, tracking=2.4, key="b")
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
    """The landings: the open card, the close tag, the coin test, the catch, the verdict."""
    tl = prod.timeline
    return [tl("c02", 0.1), tl("c06b", 0.3), tl("c10", 0.4), tl("c13", 1.2), tl("c16", 0.2)]

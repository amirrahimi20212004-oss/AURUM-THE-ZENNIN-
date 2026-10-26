"""Episode 02 assembled on episode 01's compositor.

`gsv.compose.Production` and `gsv.compose.render_frame` are used as they
are: same dissolves (fade through dark, 20% overlap), same caption
exclusivity, same chrome positions. The episode supplies its scenes, its
market tag and its credit line through the compositor's hooks.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SERIES = ROOT.parent / "gold-sweeps" / "scripts"
if str(SERIES) not in sys.path:
    sys.path.insert(0, str(SERIES))

from gsv.compose import Placement, Production  # noqa: E402
from gsv.core import GREY, WHITE, Canvas, fade_in, ramp, window  # noqa: E402
from gsv.scenes import L, R, label  # noqa: E402

from .data import E, resolved_script  # noqa: E402
from .scenes_a import Costs, Drift, ResearchLog, TheRule  # noqa: E402
from .scenes_b import Curve, EndCard, Lessons, Luck, Verdict  # noqa: E402
from .timeline import Timeline  # noqa: E402
from .voice import build as speak  # noqa: E402

# (scene, dissolve in, dissolve out): episode 01's durations. 0.01 marks a
# continuity cut, where the next scene inherits the object on screen.
SCENES = [
    (ResearchLog(), 0.01, 0.40),
    (TheRule(), 0.40, 0.45),
    (Drift(), 0.45, 0.01),
    (Costs(), 0.01, 0.45),
    (Curve(), 0.45, 0.40),
    (Luck(), 0.40, 0.40),
    (Lessons(), 0.40, 0.45),
    (Verdict(), 0.45, 0.50),
    (EndCard(), 0.50, 0.01),
]

CREDITS = {  # what each scene rests on, said on screen (episode 01's credit line)
    "log": "SOURCE: AURUM RESEARCH LOG (AREE) · STATUSES AS RECORDED",
    "rule": "RULE: AURUM P911 · CHART: AN EXAMPLE DAY, NOT REAL DATA",
    "drift": f"MOVE: AURUM P808, {E['p808_instrument']} {E['p808_years']} · TRADES: AURUM P912, PAST DATA",
    "costs": "COSTS ARE ASSUMED · OUR BROKER'S REAL COSTS NOT YET MEASURED",
    "curve": "AURUM P912 · PAST DATA (BACKTEST), NOT LIVE TRADING · COSTS ASSUMED",
    "luck": "AURUM P912 · COIN-FLIP TEST RECOMPUTED FROM THE SAVED TRADES",
    "lessons": "AURUM P911 PASS MARK, SET IN ADVANCE · P912 DATA NEEDED",
    "verdict": "AURUM P808 · P911 · P912 · NOT TRADING ADVICE",
}


def chrome(cv: Canvas, now: float, T, duration: float) -> None:  # noqa: N803
    """Episode 01's header, with this episode's market tag."""
    a = fade_in(now, 0.33, 0.35)
    out = 1 - ramp(now, duration - 0.5, 0.5)
    label(cv, L, 124, "AURUM", a * out, WHITE, 7.4, tracking=3.4, key="b")
    label(
        cv,
        R,
        124,
        "US STOCKS",
        a * out,
        GREY,
        7.4,
        anchor="rs",
        tracking=3.2,
    )


def make_credit(prod: Production):
    spans = [
        (p.scene.key, p.t_in, p.t_out)
        for p in prod.placements
        if p.scene.key in CREDITS
    ]

    def credit(cv: Canvas, now: float) -> None:
        for key, t0, t1 in spans:
            a = window(now, t0 + 0.2, t1 - 0.3, 0.45, 0.3) * 0.9
            if a > 0:
                label(
                    cv, 288, 650, CREDITS[key], a, GREY, 5.6, anchor="ms", tracking=1.2
                )

    return credit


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
    for f in audio.glob("c*.wav"):  # lines that no longer exist in the script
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
    keys = [s.key for s, _, _ in SCENES]
    for k, (scene, din, dout) in enumerate(SCENES):
        t_in = tl.scene_in(scene.key)
        if k + 1 < len(SCENES):
            nxt_in = tl.scene_in(keys[k + 1])
            # a dissolve overlaps 0.1 s; a continuity cut hands over exactly
            t_out = nxt_in + (0.0 if dout <= 0.01 else 0.1)
        else:
            t_out = tl.duration + 1.0
        prod.placements.append(Placement(scene, t_in, t_out, din, dout))
    prod.chrome = chrome
    prod.credit_draw = make_credit(prod)
    return prod


def impact_beats(prod: Production) -> list[float]:
    """Three restrained impacts, as in episode 01: the one family still open,
    the average turning negative, and 'proven? no'."""
    tl = prod.timeline
    return [tl("c03", 0.45), tl("c24", 0.25), tl("c28", 0.45)]

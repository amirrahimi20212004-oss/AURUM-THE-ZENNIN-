"""Episode 05 assembled on episode 01's compositor, with episode 02's clock and voice.

`gsv.compose.Production` and `render_frame` are used as they are (dissolves,
caption exclusivity, chrome positions). Episode 02's narration-driven
timeline and its punctuation-paced narrator (`ce.timeline`, `ce.voice`) are
imported, not copied, so the three episodes share one grammar and one voice.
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
from gsv.core import GREY, WHITE, Canvas, fade_in, ramp, window  # noqa: E402
from gsv.scenes import L, R, label  # noqa: E402

from .data import resolved_script  # noqa: E402
from .scenes import Bug, Costs, EndCard, Hook, Luck, Rivals, Rules, Tail, Unseen, Verdict  # noqa: E402

# (scene, dissolve in, dissolve out): episode 01's durations
SCENES = [
    (Hook(), 0.01, 0.40),
    (Rules(), 0.40, 0.40),
    (Rivals(), 0.40, 0.40),
    (Costs(), 0.40, 0.40),
    (Unseen(), 0.40, 0.40),
    (Luck(), 0.40, 0.40),
    (Tail(), 0.40, 0.40),
    (Bug(), 0.40, 0.45),
    (Verdict(), 0.45, 0.50),
    (EndCard(), 0.50, 0.01),
]

CREDITS = {
    "hook": "SOURCE: AURUM RESEARCH LOG (AREE) · STATUSES AS RECORDED",
    "rules": "AURUM P911 · THE RULE WAS FROZEN BEFORE ANY TEST",
    "rivals": "BARAR-ZENIN SCOREBOARD · PAST DATA (BACKTEST)",
    "costs": "AURUM M90 · GOLD DEALER QUOTES, MEASURED",
    "unseen": "BARAR-ZENIN · VOLATILITY TARGETING, TWO SEPARATE PERIODS",
    "luck": "AURUM P912 · COIN-FLIP TEST RECOMPUTED FROM THE SAVED TRADES",
    "tail": "AURUM P912 · THE SAME TRADES WITHOUT THEIR BEST 1%",
    "bug": "BARAR-ZENIN · BUGS FOUND BY REAL DATA",
    "verdict": "AURUM P911 · P912 · NOT TRADING ADVICE",
}


def chrome(cv: Canvas, now: float, T, duration: float) -> None:  # noqa: N803
    """Episode 01's header, with this episode's market tag."""
    a = fade_in(now, 0.33, 0.35)
    out = 1 - ramp(now, duration - 0.5, 0.5)
    label(cv, L, 124, "AURUM", a * out, WHITE, 7.4, tracking=3.4, key="b")
    label(cv, R, 124, "THE METHOD", a * out, GREY, 7.4, anchor="rs", tracking=3.2)


def make_credit(prod: Production):
    spans = [(p.scene.key, p.t_in, p.t_out) for p in prod.placements if p.scene.key in CREDITS]

    def credit(cv: Canvas, now: float) -> None:
        for key, t0, t1 in spans:
            a = window(now, t0 + 0.2, t1 - 0.3, 0.45, 0.3) * 0.9
            if a > 0:
                label(cv, 288, 650, CREDITS[key], a, GREY, 5.6, anchor="ms", tracking=1.2)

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
    keys = [s.key for s, _, _ in SCENES]
    for k, (scene, din, dout) in enumerate(SCENES):
        t_in = tl.scene_in(scene.key)
        t_out = tl.scene_in(keys[k + 1]) + 0.1 if k + 1 < len(SCENES) else tl.duration + 1.0
        prod.placements.append(Placement(scene, t_in, t_out, din, dout))
    prod.chrome = chrome
    prod.credit_draw = make_credit(prod)
    return prod


def impact_beats(prod: Production) -> list[float]:
    """Three restrained impacts, as in the earlier episodes: holding beats every
    idea, the average turns negative, and the bug is stamped."""
    tl = prod.timeline
    return [tl("c07", 1.4), tl("c15", 1.8), tl("c17", 3.7)]

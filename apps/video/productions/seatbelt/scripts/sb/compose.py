"""Episode 03 assembled on episode 01's compositor, with episode 02's clock and voice.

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
from .scenes import Belt, Board, Check, Crash, EndCard, Fair, Fees, Scores, Verdict  # noqa: E402

# (scene, dissolve in, dissolve out): episode 01's durations
SCENES = [
    (Board(), 0.01, 0.40),
    (Fair(), 0.40, 0.45),
    (Scores(), 0.45, 0.40),
    (Fees(), 0.40, 0.45),
    (Belt(), 0.45, 0.40),
    (Crash(), 0.40, 0.40),
    (Check(), 0.40, 0.45),
    (Verdict(), 0.45, 0.50),
    (EndCard(), 0.50, 0.01),
]

CREDITS = {
    "board": "SOURCE: BARAR-ZENIN RESEARCH NOTES · RESULTS AS RECORDED",
    "fair": "BACKGROUND CHART: DECORATION, NOT DATA",
    "scores": "BARAR-ZENIN · PAST DATA (BACKTEST), NOT LIVE TRADING",
    "fees": "BARAR-ZENIN · THE SAME TEST AT TWO COST ASSUMPTIONS",
    "belt": "VOLATILITY TARGETING · THE LINE IS AN ILLUSTRATION",
    "crash": "BARAR-ZENIN · TWO SEPARATE PERIODS · PAST DATA",
    "check": "BARAR-ZENIN · THE GAIN DID NOT REPEAT",
    "verdict": "BARAR-ZENIN FINDINGS AND FIRST MILESTONE · NOT TRADING ADVICE",
}


def chrome(cv: Canvas, now: float, T, duration: float) -> None:  # noqa: N803
    """Episode 01's header, with this episode's market tag."""
    a = fade_in(now, 0.33, 0.35)
    out = 1 - ramp(now, duration - 0.5, 0.5)
    label(cv, L, 124, "AURUM", a * out, WHITE, 7.4, tracking=3.4, key="b")
    label(cv, R, 124, "CRYPTO", a * out, GREY, 7.4, anchor="rs", tracking=3.2)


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
    """Three restrained impacts, as in episodes 01 and 02: buy-and-hold wins,
    momentum lands on guessing, and the second period's worst fall halves."""
    tl = prod.timeline
    return [tl("c02", 0.9), tl("c14", 1.85), tl("c21", 2.9)]

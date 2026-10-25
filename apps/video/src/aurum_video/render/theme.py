"""AURUM visual identity: one place for colour, type and layout.

Every constant here is a design choice, not a measurement; none of them
can change a number on screen.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

RGB = tuple[int, int, int]

FONT_DIR = Path(__file__).resolve().parent.parent / "assets" / "fonts"

FONTS: dict[str, str] = {
    "display": "InterDisplay-Black.otf",
    "display_bold": "InterDisplay-Bold.otf",
    "bold": "Inter-Bold.otf",
    "semibold": "Inter-SemiBold.otf",
    "medium": "Inter-Medium.otf",
    "regular": "Inter-Regular.otf",
    "mono": "JetBrainsMono-Bold.ttf",
    "mono_medium": "JetBrainsMono-Medium.ttf",
}


@dataclass(frozen=True)
class Palette:
    bg_top: RGB = (6, 8, 11)
    bg_bottom: RGB = (12, 15, 20)
    bg: RGB = (9, 11, 15)
    grid: RGB = (22, 26, 33)
    panel: RGB = (17, 20, 26)
    panel_edge: RGB = (34, 39, 48)
    text: RGB = (236, 233, 226)
    muted: RGB = (138, 144, 155)
    faint: RGB = (82, 88, 99)
    gold: RGB = (214, 178, 94)
    gold_soft: RGB = (120, 100, 56)
    green: RGB = (46, 204, 113)
    red: RGB = (235, 87, 87)
    amber: RGB = (242, 169, 59)
    blue: RGB = (96, 165, 250)


@dataclass(frozen=True)
class Layout:
    width: int = 1080
    height: int = 1920
    fps: int = 30
    # TikTok / Reels / Shorts overlay their own UI: the top bar, the right
    # action rail and the caption block at the bottom. Content stays inside
    # `safe`, subtitles inside `subtitle_band`; QA fails any text outside.
    safe_left: int = 72
    safe_right: int = 948
    safe_top: int = 150
    safe_bottom: int = 1500
    subtitle_top: int = 1330
    subtitle_bottom: int = 1500
    content_bottom: int = 1300


PALETTE = Palette()
LAYOUT = Layout()


def lerp(a: RGB, b: RGB, t: float) -> RGB:
    t = 0.0 if t < 0 else 1.0 if t > 1 else t
    return (
        round(a[0] + (b[0] - a[0]) * t),
        round(a[1] + (b[1] - a[1]) * t),
        round(a[2] + (b[2] - a[2]) * t),
    )

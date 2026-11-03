"""Drawing in the reference's own coordinates.

Every position in the scenes is written in the reference's 576x1024 pixel
space, as measured from its frames, and scaled here to 1080x1920. Frames are
drawn at 2x and box-filtered down for anti-aliasing. Drawing uses Pillow's
RGBA blending mode, so layers genuinely overlap during dissolves.
"""

from __future__ import annotations

import math
import os
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

REF_W, REF_H = 576, 1024
# AURUM_RES=2160 draws the same vectors natively at 2160x3840 (not an upscale).
OUT_W = int(os.environ.get("AURUM_RES", "1080"))
OUT_H = OUT_W * 16 // 9
SCALE = OUT_W / REF_W  # 1.875 at 1080x1920
FPS = 30

FONT_DIR = Path(__file__).resolve().parents[2] / "assets" / "fonts"
FONTS = {
    "xb": "Montserrat-ExtraBold.otf",
    "b": "Montserrat-Bold.otf",
    "sb": "Montserrat-SemiBold.otf",
    "m": "Montserrat-Medium.otf",
    # the stage style (gsv/stage.py), measured from its references: a heavy grotesk and a mono
    "ib": "Inter-Black.ttf",
    "ix": "Inter-ExtraBold.ttf",
    "mono": "JetBrainsMono-Bold.ttf",
    "monox": "JetBrainsMono-ExtraBold.ttf",
}

# Aurum identity (brief, section 2)
BG = "#0B0D10"
BG2 = "#15191E"
GREEN = "#46E65B"
GREEN2 = "#269B43"
WHITE = "#F5F7F8"
GREY = "#929AA3"
RED = "#E45858"
# Derived for lines that must recede: the measured reference uses a muted
# level line (#4f628c) and accent labels (#5e77b4) one step brighter.
LEVEL = "#2E8A43"
DIM = "#5B626B"

RGB = tuple[int, int, int]


def hexrgb(h: str) -> RGB:
    h = h.lstrip("#")
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


@lru_cache(maxsize=512)
def font(key: str, px: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(str(FONT_DIR / FONTS[key]), max(1, px))


@lru_cache(maxsize=2)
def background(ss: int) -> Image.Image:
    """Radial vignette like the reference's (#08090e edge, #0f1019 centre),
    in Aurum's colours, with the reference's faint concentric rings."""
    w, h = OUT_W * ss, OUT_H * ss
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    cx, cy = w * 0.5, h * 0.44
    d = np.sqrt(((xx - cx) / (w * 0.75)) ** 2 + ((yy - cy) / (h * 0.55)) ** 2)
    t = np.clip(d, 0, 1) ** 1.4
    a, b = np.array(hexrgb(BG2), np.float32), np.array(hexrgb(BG), np.float32)
    img = a[None, None, :] * (1 - t[..., None]) + b[None, None, :] * t[..., None]
    for r in (0.30, 0.47, 0.64):  # rings: barely there, as in the reference
        ring = np.exp(-(((d - r) / 0.004) ** 2)) * 2.2
        img += ring[..., None]
    rng = np.random.default_rng(7)  # fine grain against banding
    img += rng.normal(0, 0.6, img.shape[:2])[..., None]
    return Image.fromarray(np.clip(img, 0, 255).astype(np.uint8), "RGB")


# --- easing ------------------------------------------------------------------------------


def clamp(x: float, lo: float = 0.0, hi: float = 1.0) -> float:
    return lo if x < lo else hi if x > hi else x


def ease_out(t: float) -> float:
    t = clamp(t)
    return 1 - (1 - t) ** 3


def ease_out_quint(t: float) -> float:
    t = clamp(t)
    return 1 - (1 - t) ** 5


def ease_in_out(t: float) -> float:
    t = clamp(t)
    return 4 * t**3 if t < 0.5 else 1 - (-2 * t + 2) ** 3 / 2


def ease_in_out_sine(t: float) -> float:
    t = clamp(t)
    return -(math.cos(math.pi * t) - 1) / 2


def ramp(now: float, t0: float, dur: float) -> float:
    return clamp((now - t0) / dur) if dur > 0 else float(now >= t0)


def fade_in(now: float, t0: float, dur: float = 0.3) -> float:
    return ease_out(ramp(now, t0, dur))


def window(
    now: float, t_in: float, t_out: float, din: float = 0.3, dout: float = 0.3
) -> float:
    return min(fade_in(now, t_in, din), 1 - ease_in_out(ramp(now, t_out, dout)))


# --- canvas ------------------------------------------------------------------------------


class Canvas:
    def __init__(self, ss: int = 2):
        self.ss = ss
        self.k = SCALE * ss
        self.img = background(ss).copy()
        self.d = ImageDraw.Draw(self.img, "RGBA")
        self.alpha = 1.0
        self.boxes: list[tuple[str, tuple[float, float, float, float]]] = []

    def c(self, col: str, a: float = 1.0) -> tuple[int, int, int, int]:
        r, g, b = hexrgb(col)
        return r, g, b, int(round(255 * clamp(a * self.alpha)))

    def P(self, x: float, y: float) -> tuple[float, float]:  # noqa: N802
        return x * self.k, y * self.k

    def rect(
        self,
        x0: float,
        y0: float,
        x1: float,
        y1: float,
        col: str,
        a: float = 1.0,
        r: float = 0,
    ) -> None:
        if a * self.alpha <= 0.003:
            return
        box = (
            min(x0, x1) * self.k,
            min(y0, y1) * self.k,
            max(x0, x1) * self.k,
            max(y0, y1) * self.k,
        )
        if r:
            self.d.rounded_rectangle(box, radius=r * self.k, fill=self.c(col, a))
        else:
            self.d.rectangle(box, fill=self.c(col, a))

    def frame_rect(
        self,
        x0: float,
        y0: float,
        x1: float,
        y1: float,
        col: str,
        a: float = 1.0,
        w: float = 1.0,
    ) -> None:
        if a * self.alpha <= 0.003:
            return
        self.d.rectangle(
            (x0 * self.k, y0 * self.k, x1 * self.k, y1 * self.k),
            outline=self.c(col, a),
            width=max(1, round(w * self.k)),
        )

    def line(
        self, pts: list[tuple[float, float]], col: str, a: float = 1.0, w: float = 1.0
    ) -> None:
        if a * self.alpha <= 0.003 or len(pts) < 2:
            return
        self.d.line(
            [self.P(*p) for p in pts],
            fill=self.c(col, a),
            width=max(1, round(w * self.k)),
            joint="curve",
        )

    def ring(
        self, x: float, y: float, r: float, col: str, a: float = 1.0, w: float = 1.0
    ) -> None:
        if a * self.alpha <= 0.003:
            return
        k = self.k
        self.d.ellipse(
            (x * k - r * k, y * k - r * k, x * k + r * k, y * k + r * k),
            outline=self.c(col, a),
            width=max(1, round(w * k)),
        )

    def dot(self, x: float, y: float, r: float, col: str, a: float = 1.0) -> None:
        if a * self.alpha <= 0.003:
            return
        k = self.k
        self.d.ellipse(
            (x * k - r * k, y * k - r * k, x * k + r * k, y * k + r * k),
            fill=self.c(col, a),
        )

    # --- text -------------------------------------------------------------------------------

    def measure(self, s: str, key: str, size: float, tracking: float = 0.0) -> float:
        f = font(key, round(size * self.k))
        return (f.getlength(s) + tracking * self.k * max(0, len(s) - 1)) / self.k

    def text(
        self,
        x: float,
        y: float,
        s: str,
        key: str,
        size: float,
        col: str = WHITE,
        a: float = 1.0,
        anchor: str = "ls",
        tracking: float = 0.0,
    ) -> tuple[float, float, float, float]:
        """Draw text with its baseline (or anchor) at (x, y) in reference px."""
        if not s:
            return (x, y, x, y)
        f = font(key, round(size * self.k))
        width = self.measure(s, key, size, tracking)
        if anchor[0] == "m":
            x0 = x - width / 2
        elif anchor[0] == "r":
            x0 = x - width
        else:
            x0 = x
        v = anchor[1]
        top_v = self.d.textbbox((0, 0), s, font=f, anchor="l" + v)[1]
        top_s = self.d.textbbox((0, 0), s, font=f, anchor="ls")[1]
        base = y * self.k + (top_v - top_s)
        bb = self.d.textbbox((x0 * self.k, base), s, font=f, anchor="ls")
        op = clamp(a * self.alpha)
        if op > 0.003:
            # Pillow ignores the alpha of a text fill on an RGB image (shapes
            # blend, text does not), so text is drawn into a coverage mask,
            # the mask is scaled by the opacity, and the colour is composited
            # through it: exact alpha blending.
            pad = 4
            ox, oy = int(bb[0]) - pad, int(bb[1]) - pad
            w = int(width * self.k) + 2 * pad + 2
            h = int(bb[3] - bb[1]) + 2 * pad + 2
            mask = Image.new("L", (w, h), 0)
            md = ImageDraw.Draw(mask)
            if tracking:
                gx = x0 * self.k - ox
                for ch in s:
                    md.text((gx, base - oy), ch, font=f, fill=255, anchor="ls")
                    gx += f.getlength(ch) + tracking * self.k
            else:
                md.text((x0 * self.k - ox, base - oy), s, font=f, fill=255, anchor="ls")
            if op < 0.999:
                lut = [int(v * op + 0.5) for v in range(256)]
                mask = mask.point(lut)
            self.img.paste(Image.new("RGB", (w, h), hexrgb(col)), (ox, oy), mask)
        box = (x0, bb[1] / self.k, x0 + width, bb[3] / self.k)
        if a * self.alpha > 0.05:
            self.boxes.append((s, box))
        return box

    def finish(self) -> Image.Image:
        return (
            self.img.resize((OUT_W, OUT_H), Image.Resampling.BOX)
            if self.ss > 1
            else self.img
        )

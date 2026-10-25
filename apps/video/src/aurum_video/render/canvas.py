"""A supersampled drawing surface in logical 1080x1920 coordinates.

Pillow does not anti-alias shapes, so every frame is drawn at `ss` times
the output size and box-filtered down. Text is anti-aliased by FreeType
either way; the supersample is for lines, bars and circles.

Opacity is implemented by mixing a colour toward the local background.
That is exact over the flat background, which is where fades happen, and
avoids an RGBA composite per element per frame.

Every text box drawn is recorded in `text_boxes` so QA can check, on real
frames, that nothing ran off the frame or under the platform's UI.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from functools import lru_cache

from PIL import Image, ImageDraw, ImageFilter, ImageFont

from .theme import FONT_DIR, FONTS, LAYOUT, PALETTE, RGB, lerp


@lru_cache(maxsize=256)
def font(key: str, px: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(str(FONT_DIR / FONTS[key]), px)


@lru_cache(maxsize=4)
def background(ss: int) -> Image.Image:
    """Vertical gradient, faint grid and a soft gold glow, drawn once."""
    w, h = LAYOUT.width * ss, LAYOUT.height * ss
    top, bottom = PALETTE.bg_top, PALETTE.bg_bottom
    column = Image.new("RGB", (1, h))
    px = column.load()
    assert px is not None
    for y in range(h):
        px[0, y] = lerp(top, bottom, y / (h - 1))
    img = column.resize((w, h))
    d = ImageDraw.Draw(img)
    step = 90 * ss
    for x in range(0, w, step):
        d.line([(x, 0), (x, h)], fill=PALETTE.grid, width=1)
    for y in range(0, h, step):
        d.line([(0, y), (w, y)], fill=PALETTE.grid, width=1)
    glow = Image.new("L", (w, h), 0)
    ImageDraw.Draw(glow).ellipse([w * 0.1, -h * 0.25, w * 0.9, h * 0.22], fill=26)
    glow = glow.filter(ImageFilter.GaussianBlur(160 * ss))
    img = Image.composite(Image.new("RGB", (w, h), PALETTE.gold), img, glow)
    return img


@dataclass
class TextBox:
    text: str
    box: tuple[float, float, float, float]
    region: str  # "content" | "subtitle" | "chrome"


@dataclass
class Canvas:
    ss: int = 2
    alpha: float = 1.0  # scene-level fade, multiplies every element
    zoom: float = 1.0
    cx: float = LAYOUT.width / 2
    cy: float = 700.0
    text_boxes: list[TextBox] = field(default_factory=list)

    def __post_init__(self) -> None:
        self.img = background(self.ss).copy()
        self.draw = ImageDraw.Draw(self.img)

    # --- coordinate transform (the "camera") --------------------------------

    def X(self, x: float) -> float:  # noqa: N802 - reads like the maths
        return (self.cx + (x - self.cx) * self.zoom) * self.ss

    def Y(self, y: float) -> float:  # noqa: N802
        return (self.cy + (y - self.cy) * self.zoom) * self.ss

    def S(self, v: float) -> float:  # noqa: N802
        return v * self.zoom * self.ss

    def col(self, c: RGB, a: float = 1.0) -> RGB:
        return lerp(PALETTE.bg, c, a * self.alpha)

    # --- primitives ------------------------------------------------------------

    def rect(
        self,
        x0: float,
        y0: float,
        x1: float,
        y1: float,
        c: RGB,
        a: float = 1.0,
        r: float = 0,
    ) -> None:
        if x1 < x0:
            x0, x1 = x1, x0
        if y1 < y0:
            y0, y1 = y1, y0
        box = (self.X(x0), self.Y(y0), self.X(x1), self.Y(y1))
        if r > 0:
            self.draw.rounded_rectangle(box, radius=self.S(r), fill=self.col(c, a))
        else:
            self.draw.rectangle(box, fill=self.col(c, a))

    def outline(
        self,
        x0: float,
        y0: float,
        x1: float,
        y1: float,
        c: RGB,
        a: float = 1.0,
        w: float = 2,
        r: float = 0,
    ) -> None:
        box = (self.X(x0), self.Y(y0), self.X(x1), self.Y(y1))
        self.draw.rounded_rectangle(
            box,
            radius=self.S(r),
            outline=self.col(c, a),
            width=max(1, round(self.S(w))),
        )

    def line(
        self, pts: list[tuple[float, float]], c: RGB, a: float = 1.0, w: float = 3
    ) -> None:
        if len(pts) < 2:
            return
        self.draw.line(
            [(self.X(x), self.Y(y)) for x, y in pts],
            fill=self.col(c, a),
            width=max(1, round(self.S(w))),
            joint="curve",
        )

    def dashed(
        self,
        x0: float,
        y: float,
        x1: float,
        c: RGB,
        a: float = 1.0,
        w: float = 3,
        dash: float = 18,
        gap: float = 12,
    ) -> None:
        x = x0
        while x < x1:
            self.line([(x, y), (min(x + dash, x1), y)], c, a, w)
            x += dash + gap

    def circle(self, x: float, y: float, rad: float, c: RGB, a: float = 1.0) -> None:
        self.draw.ellipse(
            (
                self.X(x) - self.S(rad),
                self.Y(y) - self.S(rad),
                self.X(x) + self.S(rad),
                self.Y(y) + self.S(rad),
            ),
            fill=self.col(c, a),
        )

    def ring(
        self, x: float, y: float, rad: float, c: RGB, a: float = 1.0, w: float = 3
    ) -> None:
        self.draw.ellipse(
            (
                self.X(x) - self.S(rad),
                self.Y(y) - self.S(rad),
                self.X(x) + self.S(rad),
                self.Y(y) + self.S(rad),
            ),
            outline=self.col(c, a),
            width=max(1, round(self.S(w))),
        )

    def arc(
        self,
        x: float,
        y: float,
        rad: float,
        start: float,
        end: float,
        c: RGB,
        a: float = 1.0,
        w: float = 8,
    ) -> None:
        self.draw.arc(
            (
                self.X(x) - self.S(rad),
                self.Y(y) - self.S(rad),
                self.X(x) + self.S(rad),
                self.Y(y) + self.S(rad),
            ),
            start,
            end,
            fill=self.col(c, a),
            width=max(1, round(self.S(w))),
        )

    # --- text ----------------------------------------------------------------------

    def measure(self, s: str, key: str, px: int) -> tuple[float, float]:
        f = font(key, round(px * self.ss * self.zoom))
        left, top, right, bottom = f.getbbox(s)
        return (right - left) / (self.ss * self.zoom), (bottom - top) / (
            self.ss * self.zoom
        )

    def text(
        self,
        x: float,
        y: float,
        s: str,
        key: str = "semibold",
        px: int = 44,
        c: RGB = PALETTE.text,
        a: float = 1.0,
        anchor: str = "la",
        region: str = "content",
        tracking: float = 0.0,
    ) -> tuple[float, float, float, float]:
        """Draw text; return and record its logical bounding box."""
        if not s:
            return (x, y, x, y)
        f = font(key, round(px * self.ss * self.zoom))
        fill = self.col(c, a)
        if tracking:
            # letter-spaced caps for labels; Pillow has no tracking control
            widths = [f.getlength(ch) for ch in s]
            total = sum(widths) + tracking * self.ss * self.zoom * (len(s) - 1)
            gx = self.X(x)
            if anchor[0] == "m":
                gx -= total / 2
            elif anchor[0] == "r":
                gx -= total
            v_anchor = "l" + anchor[1]
            # One baseline for the whole string. Anchoring each glyph on its
            # own box would lift a comma to apostrophe height.
            top_v = self.draw.textbbox((0, 0), s, font=f, anchor=v_anchor)[1]
            top_s = self.draw.textbbox((0, 0), s, font=f, anchor="ls")[1]
            baseline = self.Y(y) + (top_v - top_s)
            for ch, wch in zip(s, widths, strict=True):
                self.draw.text((gx, baseline), ch, font=f, fill=fill, anchor="ls")
                gx += wch + tracking * self.ss * self.zoom
            _, t0, _, b0 = self.draw.textbbox(
                (self.X(x), self.Y(y)), s, font=f, anchor=v_anchor
            )
            start = self.X(x) - (
                total / 2 if anchor[0] == "m" else total if anchor[0] == "r" else 0
            )
            box_px = (start, t0, start + total, b0)
        else:
            self.draw.text((self.X(x), self.Y(y)), s, font=f, fill=fill, anchor=anchor)
            box_px = self.draw.textbbox(
                (self.X(x), self.Y(y)), s, font=f, anchor=anchor
            )
        box = (
            box_px[0] / self.ss,
            box_px[1] / self.ss,
            box_px[2] / self.ss,
            box_px[3] / self.ss,
        )
        if a * self.alpha > 0.05:
            self.text_boxes.append(TextBox(s, box, region))
        return box

    def wrap(self, s: str, key: str, px: int, max_w: float) -> list[str]:
        words, lines, cur = s.split(), [], ""
        for w in words:
            trial = f"{cur} {w}".strip()
            if self.measure(trial, key, px)[0] <= max_w or not cur:
                cur = trial
            else:
                lines.append(cur)
                cur = w
        if cur:
            lines.append(cur)
        return lines

    def paragraph(
        self,
        x: float,
        y: float,
        s: str,
        max_w: float,
        key: str = "medium",
        px: int = 44,
        c: RGB = PALETTE.text,
        a: float = 1.0,
        leading: float = 1.28,
        anchor: str = "la",
    ) -> float:
        """Wrapped text; returns the y below the last line."""
        for line in self.wrap(s, key, px, max_w):
            self.text(x, y, line, key, px, c, a, anchor=anchor)
            y += px * leading
        return y

    def finish(self) -> Image.Image:
        if self.ss == 1:
            return self.img
        return self.img.resize((LAYOUT.width, LAYOUT.height), Image.Resampling.BOX)


# --- easing ------------------------------------------------------------------------


def clamp01(t: float) -> float:
    return 0.0 if t < 0 else 1.0 if t > 1 else t


def ease_out(t: float) -> float:
    t = clamp01(t)
    return 1 - (1 - t) ** 3


def ease_in_out(t: float) -> float:
    t = clamp01(t)
    return 4 * t**3 if t < 0.5 else 1 - (-2 * t + 2) ** 3 / 2


def ease_back(t: float) -> float:
    t = clamp01(t)
    c1 = 1.4
    return 1 + (c1 + 1) * (t - 1) ** 3 + c1 * (t - 1) ** 2


def phase(t: float, start: float, length: float) -> float:
    """0 before `start`, 1 after `start + length`, linear between."""
    return clamp01((t - start) / length) if length > 0 else float(t >= start)


def pulse(t: float, period: float = 1.6) -> float:
    return 0.5 + 0.5 * math.sin(2 * math.pi * t / period)

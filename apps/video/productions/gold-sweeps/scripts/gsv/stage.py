"""The stage style: one continuous world under a moving camera.

Rebuilt from two reference trading shorts, measured frame by frame (camera
motion from ORB feature tracking, rhythm from band differencing, geometry and
colour from native frames; the numbers are in the style bible, section 14).
What it does:

* **One world.** A production draws a single world in world units (design px
  at zoom 1) with zones laid out in it: a chart, a board below it, another
  beside it. Nothing cuts. The story moves by moving the camera.
* **A measured camera.** `Move`s carry the references' move types: `drift`
  (push 7-14% over about 1 s, eased both ends), `pull` (the same outward),
  `tilt` (accelerates and lands hard, with smear), `whip` (a fast pan or
  crash zoom in 0.33-0.6 s), `punch` (x2 in 0.33 s), `reveal` (a long pull
  back, fast start and slow settle) and `loop` (back to the opening framing,
  so the end meets the start). Between moves the camera breathes.
* **Motion smear.** When the camera moves fast the frame is averaged over the
  frame interval, as a real shutter would.
* **The references' type.** Headlines in Inter Black, ghosting in from dim
  and rising as they land, coloured by meaning; captions two or three words at
  a time, lower case, grey until spoken, white once spoken, the key word in
  amber; labels and prices in JetBrains Mono on neon-edged chips.
* **Light.** Darkness-weighted bloom (gsv/fx), a mood wash at the top of the
  frame and a vignette.

The header, credit line and end card stay the series' own. Opt in with
`prod.stage = <world>` and `prod.camera = Camera([...])`.
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass
from functools import lru_cache

import numpy as np
from PIL import Image

from . import captions as gcap
from .core import FPS, OUT_H, OUT_W, SCALE, Canvas, clamp, ease_out, hexrgb, ramp
from .fx import bloom
from .scenes import L, R, label

# --- the references' palette (sampled from native frames) -----------------------------------
MINT = "#26FCA1"
ROSE = "#FA3259"
AMBER = "#FCBE33"
CYAN = "#41E6FB"
INK = "#F5F7F8"
SLATE = "#5D6680"  # an unspoken caption word
NAVY = "#060C14"
NAVY_LO = "#03040C"
GRIDC = "#1B2B44"
CHIP = "#0B1220"
PALETTE = (MINT, ROSE, AMBER, CYAN, INK, SLATE, NAVY, GRIDC)
TONES = {"white": INK, "mint": MINT, "green": MINT, "red": ROSE, "rose": ROSE, "amber": AMBER, "cyan": CYAN}
MOODS = {"green": (4, 62, 40), "red": (74, 8, 26), "none": (0, 0, 0)}

# the camera's aim on screen: the middle of the band between headline and captions
SCX, SCY = 288.0, 480.0

# headline and captions, measured on the references' native 576x1024 frames
HEAD_Y = 192.0  # baseline
HEAD_MAX = 54.0
HEAD_W = 470.0
CAP_Y = 797.0  # baseline
CAP_W_REF = ("half the traders", 353.0)  # this phrase measured 353 px wide
CHUNK = 3


# --- easing --------------------------------------------------------------------------------


def e_inout(u: float, p: float = 3.0) -> float:
    u = clamp(u)
    return 0.5 * (2 * u) ** p if u < 0.5 else 1 - 0.5 * (2 * (1 - u)) ** p


def e_in(u: float, p: float = 3.0) -> float:
    return clamp(u) ** p


def e_out(u: float, p: float = 3.0) -> float:
    return 1 - (1 - clamp(u)) ** p


EASES = {
    "drift": lambda u: e_inout(u, 2.4),
    "pull": lambda u: e_inout(u, 2.4),
    "tilt": lambda u: e_in(u, 2.6),
    "whip": lambda u: e_inout(u, 4.0),
    "punch": lambda u: e_inout(u, 3.0),
    "reveal": lambda u: e_out(u, 3.2),
    "loop": lambda u: e_out(u, 3.0),
}


# --- the camera ----------------------------------------------------------------------------


@dataclass
class Move:
    t0: float
    dur: float
    cx: float
    cy: float
    z: float
    kind: str = "drift"


class Camera:
    """A sequence of moves from an opening framing. Zoom interpolates in log
    space, so a x2 punch reads as steady as a x0.5 pull."""

    def __init__(self, start: tuple[float, float, float], moves: list[Move], breathe: float = 1.0):
        self.start = start
        self.moves = sorted(moves, key=lambda m: m.t0)
        self.breathe = breathe

    def raw(self, now: float) -> tuple[float, float, float]:
        cx, cy, z = self.start
        for m in self.moves:
            if now <= m.t0:
                break
            u = EASES[m.kind](ramp(now, m.t0, m.dur))
            cx += (m.cx - cx) * u
            cy += (m.cy - cy) * u
            z = math.exp(math.log(z) + (math.log(m.z) - math.log(z)) * u)
        return cx, cy, z

    def at(self, now: float) -> tuple[float, float, float]:
        cx, cy, z = self.raw(now)
        # breathing between moves: a slow push and a few px of drift (reference A never sits still)
        b = self.breathe
        z *= 1 + b * 0.012 * math.sin(0.55 * now)
        cx += b * 2.2 * math.sin(0.41 * now + 0.7) / z
        cy += b * 1.6 * math.sin(0.33 * now) / z
        return cx, cy, z

    def speed(self, now: float) -> float:
        """Screen px per frame of the fastest-moving point near the aim."""
        a, b = self.at(now), self.at(now - 1 / FPS)
        dz = abs(math.log(a[2] / b[2])) * 300
        return dz + math.hypot((a[0] - b[0]) * a[2], (a[1] - b[1]) * a[2])


# --- the view: world drawing through the camera ---------------------------------------------


class View:
    """Draws world-unit geometry through the camera onto a Canvas. Text drawn here
    is recorded as world text (it moves with the picture), so QA can tell it from
    the screen-fixed overlay."""

    def __init__(self, cv: Canvas, cam: tuple[float, float, float]):
        self.cv = cv
        self.cx, self.cy, self.z = cam
        self.world_text: list = []

    def X(self, x: float) -> float:  # noqa: N802
        return (x - self.cx) * self.z + SCX

    def Y(self, y: float) -> float:  # noqa: N802
        return (y - self.cy) * self.z + SCY

    def P(self, x: float, y: float) -> tuple[float, float]:  # noqa: N802
        return self.X(x), self.Y(y)

    def visible(self, x0: float, y0: float, x1: float, y1: float, pad: float = 40) -> bool:
        X0, Y0, X1, Y1 = self.X(x0), self.Y(y0), self.X(x1), self.Y(y1)
        return X1 > -pad and X0 < 576 + pad and Y1 > -pad and Y0 < 1024 + pad

    def rect(self, x0, y0, x1, y1, col, a=1.0, r=0.0):
        if self.visible(min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1)):
            self.cv.rect(self.X(x0), self.Y(y0), self.X(x1), self.Y(y1), col, a, r * self.z)

    def frame_rect(self, x0, y0, x1, y1, col, a=1.0, w=1.0):
        if self.visible(x0, y0, x1, y1):
            self.cv.frame_rect(self.X(x0), self.Y(y0), self.X(x1), self.Y(y1), col, a, w=max(0.5, w * self.z))

    def line(self, pts, col, a=1.0, w=1.0):
        xs = [p[0] for p in pts]
        ys = [p[1] for p in pts]
        if self.visible(min(xs), min(ys), max(xs), max(ys)):
            self.cv.line([self.P(*p) for p in pts], col, a, max(0.5, w * self.z))

    def dot(self, x, y, r, col, a=1.0):
        if self.visible(x - r, y - r, x + r, y + r):
            self.cv.dot(self.X(x), self.Y(y), r * self.z, col, a)

    def ring(self, x, y, r, col, a=1.0, w=1.0):
        if self.visible(x - r, y - r, x + r, y + r):
            self.cv.ring(self.X(x), self.Y(y), r * self.z, col, a, max(0.5, w * self.z))

    def poly(self, pts, col, a=1.0):
        xs = [p[0] for p in pts]
        ys = [p[1] for p in pts]
        if self.visible(min(xs), min(ys), max(xs), max(ys)) and a * self.cv.alpha > 0.003:
            self.cv.d.polygon([self.cv.P(*self.P(*p)) for p in pts], fill=self.cv.c(col, a))

    def measure(self, s, key, size, tracking=0.0):
        return self.cv.measure(s, key, size * self.z, tracking * self.z) / self.z

    def text(self, x, y, s, key, size, col=INK, a=1.0, anchor="ls", tracking=0.0):
        w = self.measure(s, key, size, tracking)
        if not self.visible(x - w, y - size, x + w, y + size):
            return None
        n = len(self.cv.boxes)
        box = self.cv.text(self.X(x), self.Y(y), s, key, size * self.z, col, a, anchor, tracking * self.z)
        self.world_text += self.cv.boxes[n:]
        return box


# --- world widgets (the references' vocabulary) ----------------------------------------------


def candle(v: View, x: float, o: float, h: float, lo: float, c: float, w: float, a: float = 1.0, col: str | None = None) -> None:
    """A candle in world y (smaller y is a higher price)."""
    col = col or (MINT if c <= o else ROSE)
    v.line([(x, h), (x, lo)], col, a, 1.2)
    top, bot = min(o, c), max(o, c)
    v.rect(x - w / 2, top, x + w / 2, max(bot, top + 1.5), col, a)


def level(v: View, x0: float, x1: float, y: float, col: str, a: float = 1.0, w: float = 2.0, glow: bool = True) -> None:
    if glow:
        v.rect(x0, y - 5, x1, y + 5, col, 0.10 * a)
    v.line([(x0, y), (x1, y)], col, a, w)


def dashed(v: View, x0: float, y0: float, x1: float, y1: float, col: str, a: float = 1.0, w: float = 1.0, on: float = 6, off: float = 5, phase: float = 0.0) -> None:
    d = math.hypot(x1 - x0, y1 - y0)
    if d <= 0:
        return
    ux, uy = (x1 - x0) / d, (y1 - y0) / d
    s = -(phase % (on + off))
    while s < d:
        a0, a1 = max(0.0, s), min(d, s + on)
        if a1 > a0:
            v.line([(x0 + ux * a0, y0 + uy * a0), (x0 + ux * a1, y0 + uy * a1)], col, a, w)
        s += on + off


def tag(v: View, x: float, y: float, text: str, fill: str, a: float = 1.0, size: float = 9.0, ink: str = NAVY_LO, anchor: str = "l") -> None:
    """A filled price tag on the axis (the references' live price and level tags)."""
    w = v.measure(text, "monox", size) + 10
    x0 = x - w if anchor == "r" else x
    v.rect(x0, y - size * 0.75, x0 + w, y + size * 0.75, fill, 0.95 * a, r=2)
    v.text(x0 + 5, y + size * 0.36, text, "monox", size, ink, a)


def chip(v: View, x: float, y: float, title: str, value: str | None, col: str, now: float, t0: float, size: float = 11.0, anchor: str = "m") -> float:
    """A neon-edged label chip: dark fill, coloured edge, a small title and a
    larger value, popping in over 0.18 s. Returns its alpha."""
    g = ease_out(ramp(now, t0, 0.18))
    if g <= 0:
        return 0.0
    s = 0.88 + 0.12 * g
    tw = v.measure(title, "mono", size * 0.62 * s, 0.6)
    vw = v.measure(value, "monox", size * 1.35 * s) if value else 0.0
    w = max(tw, vw) + 18 * s
    h = (size * 0.62 + (size * 1.35 + 6 if value else 0) + 14) * s
    x0 = x - w / 2 if anchor == "m" else (x - w if anchor == "r" else x)
    y0 = y - h / 2
    v.rect(x0 - 3, y0 - 3, x0 + w + 3, y0 + h + 3, col, 0.10 * g, r=6)
    v.rect(x0, y0, x0 + w, y0 + h, CHIP, 0.92 * g, r=4)
    v.frame_rect(x0, y0, x0 + w, y0 + h, col, 0.95 * g, w=1.4)
    ty = y0 + 7 * s + size * 0.62 * s
    v.text(x0 + w / 2, ty, title, "mono", size * 0.62 * s, col, g, anchor="ms", tracking=0.6)
    if value:
        v.text(x0 + w / 2, ty + 5 * s + size * 1.35 * s * 0.95, value, "monox", size * 1.35 * s, INK, g, anchor="ms")
    return g


def time_box(v: View, x: float, y: float, text: str, now: float, t0: float, size: float = 16.0) -> float:
    """The cyan time box (reference B's 10:30 / 15:00)."""
    g = ease_out(ramp(now, t0, 0.22))
    if g <= 0:
        return 0.0
    w = v.measure(text, "monox", size) + 14
    h = size + 12
    v.rect(x - w / 2 - 4, y - h / 2 - 4, x + w / 2 + 4, y + h / 2 + 4, CYAN, 0.12 * g, r=5)
    v.rect(x - w / 2, y - h / 2, x + w / 2, y + h / 2, CHIP, 0.9 * g, r=3)
    v.frame_rect(x - w / 2, y - h / 2, x + w / 2, y + h / 2, CYAN, g, w=1.6)
    v.text(x, y + size * 0.36, text, "monox", size, CYAN, g, anchor="ms")
    return g


def focus_ring(v: View, x: float, y: float, now: float, t0: float, col: str = AMBER, r0: float = 14, r1: float = 120, dur: float = 0.8) -> None:
    """Reference B's focus ring: grows from the subject and dissolves."""
    u = ramp(now, t0, dur)
    if 0 < u < 1:
        r = r0 + (r1 - r0) * e_out(u, 2.2)
        a = (1 - u) ** 1.3
        v.ring(x, y, r, col, a, 2.2)
        v.ring(x, y, r * 0.96, col, 0.25 * a, 5.0)


def sparks(v: View, x: float, y: float, now: float, t0: float, n: int = 18, col: str = CYAN, seed: int = 3) -> None:
    """A burst of rising sparks (reference B's candle spike)."""
    u = now - t0
    if not 0 < u < 1.1:
        return
    rng = np.random.default_rng(seed)
    for k in range(n):
        ang = -math.pi / 2 + rng.normal(0, 0.55)
        sp = rng.uniform(40, 130)
        px = x + math.cos(ang) * sp * u
        py = y + math.sin(ang) * sp * u + 40 * u * u
        a = (1 - u / 1.1) * rng.uniform(0.5, 1.0)
        v.dot(px, py, rng.uniform(0.8, 1.8), col, a)


def triangle(v: View, x: float, y: float, s: float, col: str, a: float = 1.0, up: bool = True) -> None:
    """Reference A's crowd glyph: a filled triangle."""
    d = 1 if up else -1
    v.poly([(x, y - d * s), (x - s * 0.9, y + d * s * 0.7), (x + s * 0.9, y + d * s * 0.7)], col, a)


def grid(v: View, x0: float, y0: float, x1: float, y1: float, step: float = 38.0, a: float = 0.55) -> None:
    """The world's blueprint grid (it moves with the camera)."""
    gx = math.floor(x0 / step) * step
    while gx <= x1:
        v.line([(gx, y0), (gx, y1)], GRIDC, a, 0.6)
        gx += step
    gy = math.floor(y0 / step) * step
    while gy <= y1:
        v.line([(x0, gy), (x1, gy)], GRIDC, a, 0.6)
        gy += step


def specks(v: View, now: float, x0: float, y0: float, x1: float, y1: float, n: int = 90, seed: int = 11) -> None:
    rng = np.random.default_rng(seed)
    for k in range(n):
        x, y = rng.uniform(x0, x1), rng.uniform(y0, y1)
        tw = 0.5 + 0.5 * math.sin(now * rng.uniform(0.8, 2.2) + k)
        v.dot(x, y, rng.uniform(0.5, 1.1), INK, 0.10 + 0.25 * tw)


# --- the screen layer: headline, captions -----------------------------------------------------


def head(cv: Canvas, now: float, text: str, tone: str, t0: float, t1: float) -> None:
    """Ghost-in (dim to full in 0.27 s, rising 8 px as it lands), hold, then dim
    to a ghost over the last 0.12 s before the next one takes its place."""
    if not text or not (t0 <= now < t1):
        return
    land = e_out(ramp(now, t0, 0.27), 2.0)
    leave = ramp(now, t1 - 0.12, 0.12)
    a = (0.16 + 0.84 * land) * (1 - 0.55 * leave)
    size = min(HEAD_MAX, HEAD_MAX * HEAD_W / max(1.0, cv.measure(text, "ib", HEAD_MAX)))
    cv.text(288, HEAD_Y + (1 - land) * 8, text, "ib", size, TONES.get(tone, INK), a, anchor="ms")


@lru_cache(maxsize=1)
def cap_size() -> float:
    cv = Canvas(1)
    return CAP_W_REF[1] / cv.measure(CAP_W_REF[0], "ib", 1.0)


_STRIP = re.compile(r"[.,;:!?—]+$")


def shown(word: str) -> str:
    """How a caption word is displayed: lower case unless it carries a figure or is
    an initialism, trailing punctuation dropped (as in the references)."""
    w = _STRIP.sub("", word)
    if re.search(r"\d", w) or (len(w) > 1 and w.isupper()):
        return w
    return w.lower()


def chunks(caption: str) -> list[list[tuple[str, bool, int]]]:
    """(display word, is a claim figure, word index) in groups of at most CHUNK,
    broken after punctuation. Words that are only punctuation vanish."""
    out: list[list[tuple[str, bool, int]]] = [[]]
    for k, (w, bold) in enumerate(gcap.parse(caption)):
        d = shown(w)
        if d:
            out[-1].append((d, bold, k))
        if len(out[-1]) >= CHUNK or _STRIP.search(w):
            out.append([])
    return [c for c in out if c]


def caption(cv: Canvas, now: float, text: str, start: float, end: float, starts: list[float], keys: set[str], hold_to: float) -> None:
    """Reference A's caption: the chunk appears in slate, each word turns white as
    it is spoken; the key word (or a claim figure) is amber."""
    words = gcap.parse(text)
    st = starts if len(starts) == len(words) else [(end - start) * k / max(1, len(words)) for k in range(len(words))]
    groups = chunks(text)
    for gi, grp in enumerate(groups):
        c0 = start + st[grp[0][2]] - 0.05
        c1 = start + st[groups[gi + 1][0][2]] - 0.05 if gi + 1 < len(groups) else hold_to
        if not (c0 <= now < c1):
            continue
        size = cap_size()
        full = sum(cv.measure(w, "ib", size) for w, _, _ in grp) + cv.measure(" ", "ib", size) * (len(grp) - 1)
        if full > 516:  # a long chunk shrinks to the platform-safe width rather than overflow
            size *= 516 / full
        space = cv.measure(" ", "ib", size)
        widths = [cv.measure(w, "ib", size) for w, _, _ in grp]
        x = 288 - (sum(widths) + space * (len(grp) - 1)) / 2
        for (w, bold, k), ww in zip(grp, widths, strict=True):
            spoken = start + st[k] <= now + 0.03
            if bold or w in keys:
                col = AMBER if spoken else SLATE
            else:
                col = INK if spoken else SLATE
            cv.text(x, CAP_Y, w, "ib", size, col, 1.0)
            x += ww + space


# --- the Aurum intro (every episode, style bible section 15) ---------------------------------

INTRO_TAG = ("THE WORLD'S SMARTEST", "MARKET RESEARCH ENGINE")


@lru_cache(maxsize=4)
def _glow(size: tuple[int, int]) -> Image.Image:
    """A smooth radial light centred on the wordmark (an alpha mask, peak 30%)."""
    w, h = size
    y = (np.arange(h)[:, None] / h * 1024 - 490) / 230
    x = (np.arange(w)[None, :] / w * 576 - 288) / 330
    r2 = x * x + y * y
    return Image.fromarray((np.exp(-r2 * 1.6) * 0.30 * 255).astype(np.uint8), "L")


def intro(cv: Canvas, now: float, t0: float, t1: float) -> None:
    """The house open, over the dimmed world: HUD corners draw in, AURUM builds
    letter by letter (ghost-in and rise, as the headlines do), an amber rule
    sweeps out from the centre, the tagline types on in mono with a cursor;
    then everything lifts away as the camera punches into the episode."""
    if not (t0 <= now < t1):
        return
    out = ramp(now, t1 - 0.35, 0.35)
    keep = 1 - e_in(out, 2.0)
    cv.rect(0, 0, 576, 1024, NAVY_LO, 0.82 * keep)
    # a soft light behind the wordmark: the open is never a black frame
    mask = _glow(cv.img.size)
    if keep < 0.999:
        mask = mask.point([int(v * keep + 0.5) for v in range(256)])
    cv.img.paste(Image.new("RGB", cv.img.size, hexrgb("#1A4A6A")), (0, 0), mask)
    # a scan line passes once
    sy = 330 + 300 * e_inout(ramp(now, t0, 0.9), 2.0)
    if ramp(now, t0, 0.9) < 1:
        cv.rect(40, sy - 0.6, 536, sy + 0.6, CYAN, 0.45 * keep)
        cv.rect(40, sy - 8, 536, sy, CYAN, 0.05 * keep)
    # HUD corners
    g = e_out(ramp(now, t0, 0.4), 2.6)
    x0, y0, x1, y1, arm = 104.0, 392.0, 472.0, 596.0, 26.0
    for (cx, cy, dx, dy) in ((x0, y0, 1, 1), (x1, y0, -1, 1), (x0, y1, 1, -1), (x1, y1, -1, -1)):
        cv.line([(cx, cy + dy * arm * g), (cx, cy), (cx + dx * arm * g, cy)], INK, 0.75 * g * keep, 1.4)
    # the wordmark, letter by letter
    lift = 14 * e_in(out, 2.0)
    size, track = 62.0, 13.0
    word = "AURUM"
    widths = [cv.measure(ch, "xb", size) for ch in word]
    total = sum(widths) + track * (len(word) - 1)
    x = 288 - total / 2
    for k, (ch, w) in enumerate(zip(word, widths, strict=True)):
        land = e_out(ramp(now, t0 + 0.18 + 0.07 * k, 0.3), 2.0)
        if land > 0:
            cv.text(x, 492 + (1 - land) * 10 - lift, ch, "xb", size, INK, (0.15 + 0.85 * land) * keep)
        x += w + track
    # the amber rule
    rg = e_inout(ramp(now, t0 + 0.6, 0.45), 2.4)
    if rg > 0:
        half = 150 * rg
        cv.rect(288 - half, 510 - lift, 288 + half, 512.5 - lift, AMBER, keep)
        if rg < 1:
            for xs in (288 - half, 288 + half):
                cv.dot(xs, 511 - lift, 2.2, INK, keep)
    # the tagline types on
    t_type = t0 + 0.85
    chars = int(max(0.0, now - t_type) / 0.032)
    y = 546.0 - lift
    for k, line in enumerate(INTRO_TAG):
        n = max(0, min(len(line), chars - sum(len(x) for x in INTRO_TAG[:k])))
        if n:
            cv.text(288 - cv.measure(line, "monox", 13.5, 2.2) / 2, y + 22 * k, line[:n], "monox", 13.5,
                    CYAN if k == 0 else INK, keep, tracking=2.2)
    typed = chars - sum(len(x) for x in INTRO_TAG)
    if chars > 0 and (typed < 0 or int(now * 3) % 2 == 0):
        k = 0 if chars <= len(INTRO_TAG[0]) else 1
        n = min(len(INTRO_TAG[k]), chars - (0 if k == 0 else len(INTRO_TAG[0])))
        cx = 288 - cv.measure(INTRO_TAG[k], "monox", 13.5, 2.2) / 2 + cv.measure(INTRO_TAG[k][:n], "monox", 13.5, 2.2) + 3
        cv.rect(cx, y + 22 * k - 12, cx + 7, y + 22 * k + 2, AMBER, 0.9 * keep)


# --- the frame -------------------------------------------------------------------------------


@lru_cache(maxsize=4)
def _gradient(ss: int) -> Image.Image:
    w, h = int(576 * SCALE * ss), int(1024 * SCALE * ss)
    y = np.linspace(0, 1, h)[:, None]
    top, mid, bot = np.array(hexrgb(NAVY), float), np.array(hexrgb("#08142A"), float), np.array(hexrgb(NAVY_LO), float)
    col = np.where(y < 0.6, top + (mid - top) * (y / 0.6), mid + (bot - mid) * ((y - 0.6) / 0.4))
    img = np.repeat(col[:, None, :], w, axis=1).reshape(h, w, 3)
    return Image.fromarray(np.clip(img, 0, 255).astype(np.uint8))


@lru_cache(maxsize=4)
def _vignette(h: int, w: int) -> np.ndarray:
    y = np.linspace(-1, 1, h)[:, None]
    x = np.linspace(-1, 1, w)[None, :]
    r = np.sqrt((x * 0.9) ** 2 + (y * 0.75) ** 2)
    return (1 - 0.38 * np.clip(r - 0.55, 0, 1) ** 1.4)[..., None]


def mood_at(now: float, spans: list[tuple[float, str]]) -> np.ndarray:
    cur = np.array(MOODS["none"], float)
    for t0, m in spans:
        if now < t0:
            break
        g = e_inout(ramp(now, t0, 0.7), 2.0)
        cur = cur + (np.array(MOODS.get(m, MOODS["none"]), float) - cur) * g
    return cur


def wash(frame: np.ndarray, colour: np.ndarray) -> np.ndarray:
    """Reference A's mood: the set glows green (or red) from the top, behind the
    picture: weighted by darkness so drawn colours stay exact."""
    if not colour.any():
        return frame
    h = frame.shape[0]
    y = np.linspace(0.0, 1.0, h)[:, None, None]
    grad = np.clip(1 - (np.abs(y - 0.24) / 0.46) ** 1.6, 0, 1)  # reference A: strongest behind the headline, gone by 70% down
    dark = 1.0 - np.clip(frame.max(axis=2, keepdims=True) / 90.0, 0, 1)
    return frame + colour[None, None, :] * grad * dark


def _world(prod, now: float, cam, ss: int) -> tuple[Image.Image, list, list]:
    cv = Canvas(ss)
    cv.img.paste(_gradient(ss))
    v = View(cv, cam)
    prod.stage.draw(v, now, prod.K)
    return cv.finish(), cv.boxes, v.world_text


def _shift(img: Image.Image, cam_now, cam_then) -> Image.Image:
    """The frame as the camera saw it at `cam_then`, resampled from the one drawn
    at `cam_now` (output px). A screen point s seen then sits now at
    (s - S) * z/z2 + (c2 - c) * z + S."""
    (cx, cy, z), (cx2, cy2, z2) = cam_now, cam_then
    a = z / z2
    sx, sy = SCX * SCALE, SCY * SCALE
    c = sx * (1 - a) + (cx2 - cx) * z * SCALE
    f = sy * (1 - a) + (cy2 - cy) * z * SCALE
    return img.transform(img.size, Image.Transform.AFFINE, (a, 0, c, 0, a, f), resample=Image.Resampling.BILINEAR)


def _overlay(prod, now: float, ss: int, bg: str) -> tuple[Image.Image, list]:
    cv = Canvas(ss)
    cv.d.rectangle((0, 0, cv.img.size[0], cv.img.size[1]), fill=bg)
    if getattr(prod, "intro", None):
        intro(cv, now, *prod.intro)
    prod.chrome(cv, now, prod.K, prod.timeline.duration)
    if prod.credit_draw is not None:
        prod.credit_draw(cv, now)
    if prod.overlay_extra is not None:
        prod.overlay_extra(cv, now)
    for t0, t1, text, tone in prod.heads:
        head(cv, now, text, tone, t0, t1)
    cues = prod.timeline.all_cues()
    for c, nxt in zip(cues, [*cues[1:], None], strict=True):
        hold = (nxt.start - 0.05) if nxt is not None else c.end + 0.5
        if c.start - 0.1 <= now < hold:
            starts = prod.narration.get(c.id, {}).get("word_starts") or []
            caption(cv, now, c.caption, c.start, c.end, starts, prod.keys.get(c.id, set()), hold)
    return cv.finish(), cv.boxes


LAST_WORLD: list = []  # world text boxes of the last frame rendered (QA: world text moves with the picture)


def render_frame(prod, i: int, ss: int = 2) -> tuple[Image.Image, list]:
    global LAST_WORLD
    now = i / FPS
    cam = prod.camera.at(now)
    img, wboxes, wtext = _world(prod, now, cam, ss)
    frame = np.asarray(img, np.float32)
    sp = prod.camera.speed(now)
    if sp > 4.0:  # motion smear: the frame averaged over a 360-degree shutter, sampled densely enough to read as blur
        n = int(min(14, 2 + sp / 3))
        acc = frame.copy()
        for j in range(1, n):
            then = prod.camera.at(now - j / (n * FPS))
            acc += np.asarray(_shift(img, cam, then), np.float32)
        frame = acc / n
    frame = wash(frame, mood_at(now, prod.moods))
    frame = frame * _vignette(frame.shape[0], frame.shape[1])
    on_black, ob = _overlay(prod, now, ss, "#000000")
    on_white, _ = _overlay(prod, now, ss, "#FFFFFF")
    kb = np.asarray(on_black, np.float32)
    kw = np.asarray(on_white, np.float32)
    alpha = np.clip(1.0 - (kw - kb) / 255.0, 0, 1).mean(axis=2, keepdims=True)
    col = np.where(alpha > 1e-3, kb / np.maximum(alpha, 1e-3), 0)
    out = frame * (1 - alpha) + col * alpha
    img = bloom(Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)))
    # world text that is on screen
    on = [(t, b) for t, b in wtext if b[2] > 0 and b[0] < 576 and b[3] > 0 and b[1] < 1024]
    LAST_WORLD = on
    return img, on + ob


__all__ = [
    "AMBER", "CYAN", "INK", "MINT", "PALETTE", "ROSE", "Camera", "Move", "View",
    "candle", "chip", "chunks", "dashed", "focus_ring", "grid", "level", "render_frame",
    "shown", "sparks", "specks", "tag", "time_box", "triangle",
]
_ = OUT_H, L, R, label

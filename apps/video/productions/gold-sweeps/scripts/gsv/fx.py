"""The motion upgrade: a frame compositor with a camera, light and a living set.

Opt-in per production (`prod.fx = True`); a production without it renders
through `compose.render_frame` exactly as before (episode 01 and every
committed digest are unchanged). Studied from a reference motion piece and
rebuilt in the series' own palette and type:

* a blueprint grid behind everything and a perspective floor that scrolls
  toward the viewer, so the set is never still;
* a camera per scene: it arrives from slightly further out and pushes in
  slowly, with a drift that fades as it nears full frame. It never passes
  1.0, so nothing leaves the platform-safe area;
* light: a bloom pass on the scene layer, so lines, text and dots glow;
* echo-trail transitions: the outgoing scene leaves ghost copies as it lifts
  away, the incoming one rises in, instead of a dip through black;
* karaoke captions: each word lights as the narrator says it (word times
  come from ce/voice.py);
* `spark()`: a flare for scenes to put at the head of a line being drawn.

How it composites. PIL cannot draw onto a transparent layer correctly
(shapes replace instead of blending), so every scene is drawn on its own
opaque frame (background and grid included) and scenes are combined as
differences from the plain set: out = T(set) + sum w_i * (T_i(scene_i) - T_i(set)).
The header, credit line and captions are drawn twice, on black and on white,
which recovers their exact coverage, and laid over the result unmoved.
"""

from __future__ import annotations

import numpy as np
from PIL import Image, ImageFilter

from . import captions, punch
from .core import FPS, GREY, OUT_H, OUT_W, SCALE, WHITE, Canvas, clamp, ease_in_out, ease_out, ramp, window
from .scenes import credit, frame_chrome

CX, CY = 288.0, 430.0  # the camera's centre, design px
GRID = 32.0
GLOW = 0.6  # bloom strength


# --- the set -------------------------------------------------------------------------------


def draw_set(cv: Canvas, now: float) -> None:
    """Blueprint grid and a perspective floor; the floor's rungs scroll forward."""
    a = 0.16
    for k in range(int(576 / GRID) + 2):
        x = k * GRID - 6
        cv.line([(x, 96), (x, 760)], GREY, a, 0.4)
    for k in range(int(1024 / GRID) + 2):
        y = 96 + k * GRID
        if y > 600:
            break
        cv.line([(0, y), (576, y)], GREY, a, 0.4)
    # the floor: horizon at y 610, vanishing point at the centre
    hy, vx = 610.0, 288.0
    for k in range(-9, 10):
        cv.line([(vx + k * 18, hy), (vx + k * 150, 1024)], GREY, 0.16, 0.5)
    phase = (now * 0.45) % 1.0
    for k in range(9):
        z = (k + phase) / 9.0  # 0 at the horizon, 1 at the viewer
        y = hy + (1024 - hy) * z**2.2
        cv.line([(0, y), (576, y)], GREY, 0.05 + 0.16 * z, 0.5)


def spark(cv: Canvas, x: float, y: float, a: float, now: float, size: float = 1.0) -> None:
    """A small flare: a hot core and four thin rays that breathe. The bloom pass
    turns it into light."""
    if a <= 0:
        return
    s = size * (1.0 + 0.25 * np.sin(now * 23.0))
    cv.dot(x, y, 1.6 * s, WHITE, a)
    for dx, dy in ((1, 0), (0, 1)):
        cv.line([(x - 9 * s * dx, y - 9 * s * dy), (x + 9 * s * dx, y + 9 * s * dy)], WHITE, 0.55 * a, 0.5)


def kinetic(
    cv: Canvas, now: float, x: float, y: float, text: str, t0: float, size: float, col: str,
    accent: str, per_word: float = 0.11, key: str = "xb",
) -> float:
    """A headline that builds word by word, as in the reference: each word rises
    and settles with a little overshoot, and a light streak with a spark at its
    head runs under the line as it writes. Returns the line's width."""
    words = text.split(" ")
    space = cv.measure(" ", key, size)
    xx = x
    for k, w in enumerate(words):
        tw = t0 + per_word * k
        g = ramp(now, tw, 0.42)
        if g <= 0:
            xx += cv.measure(w, key, size) + space
            continue
        e = ease_out(g)
        over = np.sin(np.pi * min(1.0, g * 1.25)) * 0.12 * (1 - g)  # a little overshoot
        dy = (1 - e) * size * 0.55 - over * size
        cv.text(xx, y + dy, w, key, size, col, min(1.0, g * 2.2))
        xx += cv.measure(w, key, size) + space
    width = xx - space - x
    t_end = t0 + per_word * (len(words) - 1) + 0.42
    s = ease_in_out(ramp(now, t0, t_end - t0))
    fade = 1 - ramp(now, t_end, 0.5)
    if 0 < s and fade > 0:
        hx = x + width * s
        cv.rect(x, y + size * 0.22, hx, y + size * 0.22 + 1.2, accent, 0.9 * fade)
        spark(cv, hx, y + size * 0.22 + 0.6, fade, now, 0.9)
    return width


# --- the camera ----------------------------------------------------------------------------


def camera(now: float, t_in: float, t_out: float) -> tuple[float, float, float]:
    """(zoom, dx, dy) in design px. Arrives at 0.93, settles to 0.975 within
    0.7 s, then pushes slowly to 1.0 by the scene's end; drift scales with
    the margin left, so it is gone at full frame."""
    u = clamp((now - t_in) / max(0.5, t_out - t_in))
    arrive = ease_out(ramp(now, t_in, 0.7))
    z = 0.93 + 0.045 * arrive + 0.025 * ease_in_out(u)
    margin = (1.0 - z) * 258.0
    dx = 0.6 * margin * np.sin(0.37 * now + 0.8)
    dy = 0.4 * margin * np.sin(0.29 * now)
    return z, dx, dy


def apply_camera(img: Image.Image, z: float, dx: float, dy: float) -> Image.Image:
    """Scale about the camera centre by z and shift by (dx, dy); output size fixed."""
    s = SCALE  # design px -> output px
    cx, cy = CX * s, CY * s
    # output pixel (u, v) samples input ((u - cx - dx*s) / z + cx, (v - cy - dy*s) / z + cy)
    a, e = 1 / z, 1 / z
    c = cx - (cx + dx * s) / z
    f = cy - (cy + dy * s) / z
    return img.transform(img.size, Image.Transform.AFFINE, (a, 0, c, 0, e, f), resample=Image.Resampling.BICUBIC)


def move_box(b: tuple[float, float, float, float], z: float, dx: float, dy: float) -> tuple[float, float, float, float]:
    x0, y0, x1, y1 = b
    return (CX + (x0 - CX) * z + dx, CY + (y0 - CY) * z + dy, CX + (x1 - CX) * z + dx, CY + (y1 - CY) * z + dy)


# --- light ---------------------------------------------------------------------------------


def bloom(img: Image.Image) -> Image.Image:
    """Blur what is bright and add it back: glow without washing the darks."""
    w, h = img.size
    small = img.resize((w // 4, h // 4), Image.Resampling.BOX)
    arr = np.asarray(small, np.float32)
    bright = np.clip(arr - 70.0, 0, None) * (255.0 / 185.0)
    glow = Image.fromarray(np.clip(bright, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(w / 4 / 120))
    glow = np.asarray(glow.resize((w, h), Image.Resampling.BILINEAR), np.float32)
    base = np.asarray(img, np.float32)
    # light spills onto the dark around a shape, not onto the shape: solid
    # palette colours stay exactly themselves, halos form on the background
    dark = 1.0 - np.clip(base.max(axis=2, keepdims=True) / 120.0, 0, 1)
    out = base + GLOW * glow * dark
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8))


# --- the frame -----------------------------------------------------------------------------


def _scene_frame(prod, p, now: float, ss: int) -> tuple[np.ndarray, list]:
    cv = Canvas(ss)
    draw_set(cv, now)
    cv.alpha = 1.0
    p.scene.draw(cv, now, prod.K)
    return cv.finish(), cv.boxes


def _set_frame(now: float, ss: int) -> Image.Image:
    cv = Canvas(ss)
    draw_set(cv, now)
    return cv.finish()


def _overlay(prod, now: float, ss: int, cv_bg: str) -> tuple[Image.Image, list]:
    cv = Canvas(ss)
    cv.d.rectangle((0, 0, cv.img.size[0], cv.img.size[1]), fill=cv_bg)
    K = prod.K
    (prod.chrome or frame_chrome)(cv, now, K, prod.timeline.duration)
    if prod.credit_draw is not None:
        prod.credit_draw(cv, now)
    else:
        credit(cv, now, *prod.credit_span)
    cues = prod.timeline.all_cues()
    if getattr(prod, "punch", False):  # the punch style (gsv/punch.py): headline band and chunked captions
        for t0, t1, text, tone in prod.heads:
            punch.draw_head(cv, now, text, tone, t0, t1)
        for c in cues:
            if c.start - 0.1 <= now <= c.end + 0.3:
                starts = prod.narration.get(c.id, {}).get("word_starts") or []
                punch.draw_caption(cv, now, c.caption, c.start, c.end, starts)
        return cv.finish(), cv.boxes
    for c, nxt in zip(cues, [*cues[1:], None], strict=True):
        t_out = c.end + 0.16 if nxt is None else min(c.end + 0.16, nxt.start - 0.16)
        if c.start - 0.15 <= now <= t_out + 0.2:
            starts = prod.narration.get(c.id, {}).get("word_starts") or []
            n_cap = len(captions.parse(c.caption))
            if starts and now <= t_out:
                spoken = sum(1 for s in starts if c.start + s <= now + 0.04)
                lit = spoken * n_cap / len(starts)
            else:
                lit = None if not starts else float(n_cap)
            captions.draw(cv, c.caption, now, c.start, t_out, lit=lit)
    return cv.finish(), cv.boxes


def render_frame(prod, i: int, ss: int = 2) -> tuple[Image.Image, list]:
    now = i / FPS
    base_set = _set_frame(now, ss)
    acc = None
    boxes: list = []
    dominant = None
    for p in prod.placements:
        w = window(now, p.t_in, p.t_out - 0.8 * p.dout, p.din, p.dout)
        if w <= 0:
            continue
        img, bx = _scene_frame(prod, p, now, ss)
        z, dx, dy = camera(now, p.t_in, p.t_out)
        scene = np.asarray(apply_camera(img, z, dx, dy), np.float32)
        ground = np.asarray(apply_camera(base_set, z, dx, dy), np.float32)
        delta = scene - ground
        leaving = w < 1.0 and now > (p.t_in + p.t_out) / 2
        if leaving:  # echo trail: the scene lifts away and leaves ghosts
            lift = (1.0 - w) * 26.0 * SCALE
            out = np.zeros_like(delta)
            for k, g in enumerate((1.0, 0.55, 0.3, 0.15)):
                sh = int(round(lift * (1 + 0.9 * k)))
                if sh:
                    out[:-sh] += g * delta[sh:]
                else:
                    out += g * delta
            delta = out / 1.6
        else:  # rising in
            sh = int(round((1.0 - w) * 18.0 * SCALE))
            if sh:
                delta = np.concatenate([np.zeros_like(delta[:sh]), delta[:-sh]])
        acc = delta * w if acc is None else acc + delta * w
        if dominant is None or w > dominant[0]:
            dominant = (w, ground)
        boxes += [(t, move_box(b, z, dx, dy)) for t, b in bx] if w > 0.02 else []
    base = dominant[1] if dominant else np.asarray(base_set, np.float32)
    frame = base + (acc if acc is not None else 0.0)
    if getattr(prod, "punch", False):
        frame = punch.wash(frame, punch.mood_at(now, prod.moods))
    img = bloom(Image.fromarray(np.clip(frame, 0, 255).astype(np.uint8)))
    # header, credit line and captions: exact coverage from a black and a white pass
    on_black, ob = _overlay(prod, now, ss, "#000000")
    on_white, _ = _overlay(prod, now, ss, "#FFFFFF")
    kb = np.asarray(on_black, np.float32)
    kw = np.asarray(on_white, np.float32)
    alpha = np.clip(1.0 - (kw - kb) / 255.0, 0, 1).mean(axis=2, keepdims=True)
    col = np.where(alpha > 1e-3, kb / np.maximum(alpha, 1e-3), 0)
    out = np.asarray(img, np.float32) * (1 - alpha) + col * alpha
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)), boxes + ob


__all__ = ["GLOW", "camera", "draw_set", "kinetic", "render_frame", "spark"]
_ = OUT_H, OUT_W

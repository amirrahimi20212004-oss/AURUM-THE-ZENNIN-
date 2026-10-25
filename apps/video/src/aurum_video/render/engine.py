"""Frames, in order, into FFmpeg.

Every frame is a pure function of (storyboard, evidence, cues, time):
no state is carried between frames, so frames can be drawn in parallel
and a re-render is bit-identical. The digest of the raw frame stream is
recorded in the render report as the reproducibility check.
"""

from __future__ import annotations

import hashlib
import os
import shutil
import subprocess
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass
from pathlib import Path

from PIL import Image

from ..contract import ExecutionKind, VideoEvidence
from ..story import Storyboard
from ..subtitles import Cue, active
from .canvas import Canvas, TextBox, ease_out, phase
from .components import COMPONENTS, Ctx
from .theme import LAYOUT, PALETTE

FADE_IN = 0.28
FADE_OUT = 0.22
PUSH_IN = 0.022  # camera zoom across a scene

DISCLAIMER = {
    ExecutionKind.SIMULATED_EXECUTION: "BACKTEST · SIMULATED FILLS ON HISTORICAL DATA · NOT LIVE TRADING",
    ExecutionKind.HISTORICAL_DATA: "HISTORICAL MARKET DATA · NOT LIVE TRADING",
    ExecutionKind.METHODOLOGY: "RESEARCH METHODOLOGY",
}


@dataclass
class RenderJob:
    ev: VideoEvidence
    board: Storyboard
    cues: list[Cue]
    ss: int = 2
    fps: int = LAYOUT.fps
    preview_label: str | None = None

    @property
    def frames(self) -> int:
        return round(self.board.duration * self.fps)


def _scene_at(board: Storyboard, t: float) -> int:
    for i, s in enumerate(board.scenes):
        if t < s.end:
            return i
    return len(board.scenes) - 1


def _chrome(cv: Canvas, job: RenderJob, t: float) -> None:
    cv.text(
        LAYOUT.safe_left,
        186,
        "AURUM",
        "bold",
        30,
        PALETTE.gold,
        anchor="lm",
        region="chrome",
        tracking=9,
    )
    chip = f"{job.ev.experiment_id} · RESEARCH"
    cv.text(
        LAYOUT.width - LAYOUT.safe_left,
        186,
        chip,
        "mono_medium",
        24,
        PALETTE.muted,
        anchor="rm",
        region="chrome",
    )
    prog = t / job.board.duration
    cv.rect(
        LAYOUT.safe_left, 222, LAYOUT.width - LAYOUT.safe_left, 225, PALETTE.panel_edge
    )
    cv.rect(
        LAYOUT.safe_left,
        222,
        LAYOUT.safe_left + (LAYOUT.width - 2 * LAYOUT.safe_left) * prog,
        225,
        PALETTE.gold,
    )
    cv.text(
        LAYOUT.width / 2,
        1300,
        DISCLAIMER[job.ev.execution_kind],
        "semibold",
        20,
        PALETTE.faint,
        anchor="mm",
        region="chrome",
        tracking=2,
    )


def _subtitle(cv: Canvas, cue: Cue | None, t: float) -> None:
    if cue is None:
        return
    px = 46
    lines = cv.wrap(cue.text, "bold", px, LAYOUT.safe_right - LAYOUT.safe_left - 60)[:2]
    a = ease_out(phase(t, cue.start, 0.12))
    height = len(lines) * px * 1.25 + 34
    top = (
        LAYOUT.subtitle_top
        + (LAYOUT.subtitle_bottom - LAYOUT.subtitle_top - height) / 2
    )
    cv.rect(
        LAYOUT.safe_left,
        top,
        LAYOUT.safe_right,
        top + height,
        PALETTE.panel,
        0.92 * a,
        r=24,
    )
    words = list(cue.words)
    k = 0
    y = top + 17 + px * 0.95
    for line in lines:
        lw = cv.measure(line, "bold", px)[0]
        x = (LAYOUT.safe_left + LAYOUT.safe_right) / 2 - lw / 2
        for token in line.split():
            w = words[k] if k < len(words) else None
            k += 1
            if w is not None and w.start <= t < w.end:
                colour = PALETTE.gold
            elif w is not None and t >= w.end:
                colour = PALETTE.text
            else:
                colour = PALETTE.muted
            cv.text(x, y, token, "bold", px, colour, a, anchor="ls", region="subtitle")
            x += cv.measure(token + " ", "bold", px)[0] + 3
        y += px * 1.25


def draw_frame(job: RenderJob, i: int) -> tuple[Image.Image, list[TextBox]]:
    t = i / job.fps
    idx = _scene_at(job.board, t)
    sc = job.board.scenes[idx]
    local = t - sc.start
    fade_in = 1.0 if idx == 0 else ease_out(local / FADE_IN)
    fade_out = (
        1.0
        if idx == len(job.board.scenes) - 1
        else ease_out((sc.duration - local) / FADE_OUT)
    )
    alpha = max(0.0, min(fade_in, fade_out))
    zoom = 1.0 + PUSH_IN * (local / sc.duration)
    cv = Canvas(ss=job.ss, alpha=alpha, zoom=zoom, cy=760)
    COMPONENTS[sc.spec.component](cv, sc, local, Ctx(job.ev, job.board))
    cv.alpha, cv.zoom = 1.0, 1.0
    _chrome(cv, job, t)
    _subtitle(cv, active(job.cues, t), t)
    if job.preview_label:
        cv.text(
            LAYOUT.width / 2,
            960,
            job.preview_label,
            "display",
            60,
            PALETTE.amber,
            0.55,
            anchor="mm",
            region="chrome",
        )
    return cv.finish(), cv.text_boxes


def violations(boxes: list[TextBox]) -> list[str]:
    """Text outside where the platform leaves it visible, or off-frame."""
    out = []
    for b in boxes:
        x0, y0, x1, y1 = b.box
        if b.region == "content":
            ok = (
                LAYOUT.safe_left - 2 <= x0
                and x1 <= LAYOUT.safe_right + 2
                and LAYOUT.safe_top <= y0
                and y1 <= LAYOUT.content_bottom
            )
        elif b.region == "subtitle":
            ok = (
                LAYOUT.safe_left <= x0
                and x1 <= LAYOUT.safe_right
                and LAYOUT.subtitle_top <= y0
                and y1 <= LAYOUT.subtitle_bottom
            )
        else:
            ok = (
                x0 >= 30
                and x1 <= LAYOUT.width - 30
                and y0 >= 100
                and y1 <= LAYOUT.subtitle_top
            )
        if not ok:
            out.append(
                f"{b.region} text {b.text!r} at {tuple(round(v) for v in b.box)}"
            )
    return out


# --- parallel rendering -----------------------------------------------------------------------

_JOB: RenderJob | None = None


def _init(job: RenderJob, nice: int) -> None:
    global _JOB
    _JOB = job
    if nice and hasattr(os, "nice"):
        os.nice(nice)


def _render_one(i: int) -> tuple[int, bytes, list[str]]:
    assert _JOB is not None
    img, boxes = draw_frame(_JOB, i)
    return i, img.tobytes(), violations(boxes)


@dataclass
class RenderResult:
    path: Path
    frames: int
    frame_digest: str
    text_violations: dict[int, list[str]]
    ffmpeg_cmd: list[str]


def ffmpeg_path() -> str:
    exe = shutil.which("ffmpeg")
    if exe is None:
        raise RuntimeError("ffmpeg not found on PATH (macOS: brew install ffmpeg)")
    return exe


def preflight(job: RenderJob) -> None:
    """Draw one frame of every scene in-process before the encoder starts,
    so a malformed scene fails in a second, not minutes into a render."""
    quick = RenderJob(job.ev, job.board, job.cues, ss=1, fps=job.fps)
    for s in job.board.scenes:
        draw_frame(quick, round((s.start + s.duration / 2) * job.fps))


def encode(
    job: RenderJob,
    out: Path,
    audio: Path | None,
    workers: int = 2,
    nice: int = 10,
    threads: int = 2,
) -> RenderResult:
    cmd = [
        ffmpeg_path(),
        "-y",
        "-hide_banner",
        "-loglevel",
        "error",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-s",
        f"{LAYOUT.width}x{LAYOUT.height}",
        "-r",
        str(job.fps),
        "-i",
        "-",
    ]
    if audio is not None:
        cmd += ["-i", str(audio)]
    cmd += [
        "-c:v",
        "libx264",
        "-preset",
        "medium",
        "-crf",
        "18",
        "-profile:v",
        "high",
        "-pix_fmt",
        "yuv420p",
        "-r",
        str(job.fps),
        "-threads",
        str(threads),
        "-movflags",
        "+faststart",
    ]
    if audio is not None:
        cmd += ["-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-shortest"]
    cmd += [str(out)]
    preflight(job)
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    assert proc.stdin is not None
    digest = hashlib.sha256()
    bad: dict[int, list[str]] = {}
    try:
        if workers <= 1:
            _init(job, 0)
            frames = (_render_one(i) for i in range(job.frames))
            for i, data, v in frames:
                digest.update(data)
                proc.stdin.write(data)
                if v:
                    bad[i] = v
        else:
            with ProcessPoolExecutor(
                max_workers=workers, initializer=_init, initargs=(job, nice)
            ) as pool:
                for i, data, v in pool.map(_render_one, range(job.frames), chunksize=6):
                    digest.update(data)
                    proc.stdin.write(data)
                    if v:
                        bad[i] = v
    finally:
        proc.stdin.close()
        code = proc.wait()
    if code != 0:
        raise RuntimeError(f"ffmpeg exited {code}")
    return RenderResult(out, job.frames, digest.hexdigest(), bad, cmd)


def still(job: RenderJob, t: float, out: Path) -> list[str]:
    img, boxes = draw_frame(job, round(t * job.fps))
    img.save(out)
    return violations(boxes)

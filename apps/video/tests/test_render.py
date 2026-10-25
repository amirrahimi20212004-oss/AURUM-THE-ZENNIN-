"""Real frames, real encoder."""

from __future__ import annotations

import json
import shutil
import subprocess
from dataclasses import replace
from pathlib import Path

import numpy as np
import pytest

from aurum_video import story
from aurum_video.render.engine import RenderJob, draw_frame, encode, violations
from aurum_video.subtitles import build_cues
from support import evidence, spec

pytestmark = pytest.mark.render


def _job(with_replay: bool = False) -> RenderJob:
    ev = evidence(with_replay=with_replay)
    board = story.build(ev, spec(), "standard")
    return RenderJob(ev, board, build_cues(board), ss=1)


def test_every_scene_draws_inside_the_safe_area() -> None:
    job = _job(with_replay=True)
    for s in job.board.scenes:
        for frac in (0.1, 0.5, 0.95):
            img, boxes = draw_frame(job, round((s.start + s.duration * frac) * job.fps))
            assert img.size == (1080, 1920)
            assert violations(boxes) == [], s.spec.id


def test_entrance_animations_stay_inside_the_safe_area() -> None:
    """Elements move most while entering; sample those seconds densely."""
    job = _job(with_replay=True)
    for s in job.board.scenes:
        first = round(s.start * job.fps)
        for i in range(first, first + min(round(s.duration * job.fps), 75), 3):
            _, boxes = draw_frame(job, i)
            assert violations(boxes) == [], (s.spec.id, i)


def test_frames_are_deterministic() -> None:
    job = _job()
    a, _ = draw_frame(job, 40)
    b, _ = draw_frame(job, 40)
    assert np.array_equal(np.asarray(a), np.asarray(b))


def test_backtest_label_is_on_every_frame() -> None:
    job = _job()
    for i in (0, job.frames // 2, job.frames - 1):
        _, boxes = draw_frame(job, i)
        assert any("NOT LIVE TRADING" in b.text for b in boxes)


@pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="ffmpeg not installed")
def test_encode_produces_vertical_h264(tmp_path: Path) -> None:
    job = _job()
    short = replace(
        job.board,
        scenes=tuple(
            replace(s, start=i * 0.5, duration=0.5)
            for i, s in enumerate(job.board.scenes[:2])
        ),
    )
    job = replace(job, board=short, cues=build_cues(short))
    res = encode(job, tmp_path / "v.mp4", audio=None, workers=1)
    assert res.text_violations == {}
    probe = subprocess.run(
        [
            "ffprobe",
            "-v",
            "error",
            "-print_format",
            "json",
            "-show_streams",
            str(tmp_path / "v.mp4"),
        ],
        capture_output=True,
        check=True,
    )
    v = json.loads(probe.stdout)["streams"][0]
    assert (
        v["codec_name"],
        v["width"],
        v["height"],
        v["pix_fmt"],
        v["r_frame_rate"],
    ) == ("h264", 1080, 1920, "yuv420p", "30/1")

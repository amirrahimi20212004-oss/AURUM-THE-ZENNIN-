"""Checks for the native 4K master. Writes quality_control/qa_results_4k.json.

The 4K file is the same vector drawing at scale 3.75 instead of 1.875, so a
4K frame box-reduced to 1080x1920 must match the 1080p master closely. An
upscale of the 1080p master would match too, so the second check looks for
detail an upscale cannot have: spectral energy above 1080p's Nyquist
frequency (0.25 cycles per 4K pixel), in the caption and header text,
compared with a Lanczos upscale of the 1080p frame.
"""

from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
K4 = ROOT / "final" / "AURUM_RESEARCH_02_CLOSEST_EDGE_4K.mp4"
HD = ROOT / "final" / "AURUM_RESEARCH_02_CLOSEST_EDGE.mp4"


def frame(path: Path, t: float, w: int, h: int) -> np.ndarray:
    raw = subprocess.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-ss",
            f"{t:.3f}",
            "-i",
            str(path),
            "-frames:v",
            "1",
            "-f",
            "rawvideo",
            "-pix_fmt",
            "gray",
            "-",
        ],
        capture_output=True,
        check=True,
    ).stdout
    return np.frombuffer(raw, np.uint8).reshape(h, w).astype(float)


def main() -> None:
    meta = json.loads(
        subprocess.run(
            [
                "ffprobe",
                "-v",
                "error",
                "-show_streams",
                "-show_format",
                "-of",
                "json",
                str(K4),
            ],
            capture_output=True,
            check=True,
        ).stdout
    )
    v = next(s for s in meta["streams"] if s["codec_type"] == "video")
    a = next(s for s in meta["streams"] if s["codec_type"] == "audio")
    rows = []

    def add(name: str, ok: bool, detail: str) -> None:
        rows.append({"check": name, "pass": bool(ok), "detail": detail})
        print(("PASS " if ok else "FAIL ") + name + "  " + detail)

    add(
        "2160x3840, 30 fps, H.264 High yuv420p",
        (v["width"], v["height"], v["r_frame_rate"], v.get("profile"), v["pix_fmt"])
        == (2160, 3840, "30/1", "High", "yuv420p"),
        f"{v['width']}x{v['height']} {v['r_frame_rate']} {v.get('profile')}",
    )
    hd = json.loads(
        subprocess.run(
            ["ffprobe", "-v", "error", "-show_streams", "-of", "json", str(HD)],
            capture_output=True,
            check=True,
        ).stdout
    )["streams"][0]
    add(
        "same frame count as the 1080p master",
        v["nb_frames"] == hd["nb_frames"],
        f"{v['nb_frames']} vs {hd['nb_frames']}",
    )
    add(
        "AAC 48 kHz stereo (the same soundtrack file)",
        a["codec_name"] == "aac" and a["sample_rate"] == "48000",
        f"{a['codec_name']} {a['sample_rate']}",
    )
    eb = subprocess.run(
        [
            "ffmpeg",
            "-hide_banner",
            "-i",
            str(K4),
            "-af",
            "ebur128=peak=true",
            "-vn",
            "-f",
            "null",
            "-",
        ],
        capture_output=True,
        text=True,
    ).stderr
    lufs = float(re.findall(r"I:\s+(-?[\d.]+) LUFS", eb)[-1])
    add("loudness -16 LUFS (±1)", abs(lufs + 16) <= 1, f"{lufs} LUFS")
    diffs, ratios = [], []

    def above_nyquist(img: np.ndarray) -> float:
        """Share of spectral energy above 1080p's Nyquist (0.25 cycles per 4K pixel)."""
        f = np.abs(np.fft.fft2(img - img.mean())) ** 2
        fy = np.abs(np.fft.fftfreq(img.shape[0]))[:, None]
        fx = np.abs(np.fft.fftfreq(img.shape[1]))[None, :]
        return float(f[np.maximum(fy, fx) > 0.25].sum() / f.sum())

    for t in (2.0, 12.0, 26.0, 36.0, 44.0, 50.0, 57.0, 62.0, 67.0, 73.0):
        big = frame(K4, t, 2160, 3840)
        small = frame(HD, t, 1080, 1920)
        reduced = big.reshape(1920, 2, 1080, 2).mean(axis=(1, 3))
        diffs.append(float(np.abs(reduced - small).mean()))
        up = np.asarray(
            Image.fromarray(small.astype(np.uint8)).resize(
                (2160, 3840), Image.Resampling.LANCZOS
            ),
            float,
        )
        for y0, y1 in ((420, 520), (2480, 2720)):  # header, captions
            crop = (slice(y0, y1), slice(100, 2060))
            ratios.append(above_nyquist(big[crop]) / above_nyquist(up[crop]))
    add(
        "4K reduced to 1080p matches the 1080p master",
        max(diffs) < 2.0,
        f"mean |diff| per frame {min(diffs):.2f}-{max(diffs):.2f} of 255 over 10 frames",
    )
    add(
        "native: detail above 1080p's Nyquist, far beyond a Lanczos upscale",
        min(ratios) > 5.0,
        f"{min(ratios):.1f}-{max(ratios):.1f}x the upscale's above-Nyquist energy in header and caption text, 10 frames",
    )
    (ROOT / "quality_control" / "qa_results_4k.json").write_text(
        json.dumps(
            {"file": str(K4.relative_to(ROOT)), "checks": rows, "loudness_lufs": lufs},
            indent=1,
        )
    )


if __name__ == "__main__":
    main()

"""Reference vs reconstruction at corresponding moments.

    python scripts/compare.py stills 0.5 2.0 6.3        # reference times -> quality_control/compare_*.png
    python scripts/compare.py video                      # quality_control/AURUM_REFERENCE_COMPARISON.mp4

Correspondence goes through the timing map: reference time t is shown next
to final time K(t). Inside a removed promotional span the right side says so.
Outputs reproduce the reference's frames and stay on the local machine.
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import numpy as np
from gsv.compose import load, render_frame
from gsv.core import FPS
from gsv.timeline import REF_EDUCATIONAL_END, REMOVED
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
REF = ROOT / "reference" / "reference.mp4"
QC = ROOT / "quality_control"
W, H = 540, 960
FONT = ImageFont.truetype(
    str(ROOT / "assets" / "fonts" / "Montserrat-SemiBold.otf"), 20
)


def ref_frame(t: float) -> Image.Image:
    raw = subprocess.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-ss",
            f"{t:.3f}",
            "-i",
            str(REF),
            "-frames:v",
            "1",
            "-f",
            "rawvideo",
            "-pix_fmt",
            "rgb24",
            "-",
        ],
        capture_output=True,
        check=True,
    ).stdout
    return Image.frombytes("RGB", (576, 1024), raw).resize((W, H))


def removed(t: float) -> bool:
    return any(a <= t < b for a, b in REMOVED) or t >= REF_EDUCATIONAL_END


def pair(
    left: Image.Image, right: Image.Image, t_ref: float, t_fin: float | None
) -> Image.Image:
    im = Image.new("RGB", (W * 2 + 12, H + 40), (20, 20, 20))
    im.paste(left, (0, 40))
    im.paste(right, (W + 12, 40))
    d = ImageDraw.Draw(im)
    d.text(
        (8, 8),
        f"REFERENCE  {t_ref:6.2f}s  f{round(t_ref * FPS)}",
        fill=(230, 200, 90),
        font=FONT,
    )
    lab = (
        f"AURUM  {t_fin:6.2f}s  f{round(t_fin * FPS)}"
        if t_fin is not None
        else "AURUM  (promotional span removed)"
    )
    d.text((W + 20, 8), lab, fill=(120, 230, 140), font=FONT)
    return im


def removed_card() -> Image.Image:
    im = Image.new("RGB", (W, H), (11, 13, 16))
    d = ImageDraw.Draw(im)
    d.text(
        (W / 2, H / 2),
        "PROMOTIONAL SPAN\nREMOVED",
        fill=(146, 154, 163),
        font=FONT,
        anchor="mm",
        align="center",
    )
    return im


def stills(times: list[float]) -> None:
    QC.mkdir(exist_ok=True)
    prod = load()
    for t in times:
        if removed(t):
            right, tf = removed_card(), None
        else:
            tf = prod.K(t)
            right = render_frame(prod, round(tf * FPS), 2)[0].resize(
                (W, H), Image.Resampling.LANCZOS
            )
        pair(ref_frame(t), right, t, tf).save(QC / f"compare_{t:05.2f}.png")
        print(QC / f"compare_{t:05.2f}.png")


def video(out: Path, final: Path) -> None:
    """Side by side over the whole reference clock (frame by frame)."""
    prod = load()
    ref = subprocess.Popen(
        [
            "ffmpeg",
            "-v",
            "error",
            "-i",
            str(REF),
            "-vf",
            f"scale={W}:{H}",
            "-f",
            "rawvideo",
            "-pix_fmt",
            "rgb24",
            "-",
        ],
        stdout=subprocess.PIPE,
    )
    fin = subprocess.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-i",
            str(final),
            "-vf",
            f"scale={W}:{H}",
            "-f",
            "rawvideo",
            "-pix_fmt",
            "rgb24",
            "-",
        ],
        capture_output=True,
        check=True,
    ).stdout
    nfin = len(fin) // (W * H * 3)
    fin_arr = np.frombuffer(fin, np.uint8).reshape(nfin, H, W, 3)
    enc = subprocess.Popen(
        [
            "ffmpeg",
            "-y",
            "-v",
            "error",
            "-f",
            "rawvideo",
            "-pix_fmt",
            "rgb24",
            "-s",
            f"{W * 2 + 12}x{H + 40}",
            "-r",
            str(FPS),
            "-i",
            "-",
            "-i",
            str(REF),
            "-map",
            "0:v",
            "-map",
            "1:a",
            "-c:v",
            "libx264",
            "-crf",
            "20",
            "-pix_fmt",
            "yuv420p",
            "-c:a",
            "aac",
            "-shortest",
            str(out),
        ],
        stdin=subprocess.PIPE,
    )
    assert ref.stdout is not None and enc.stdin is not None
    card = removed_card()
    i = 0
    while True:
        buf = ref.stdout.read(W * H * 3)
        if len(buf) < W * H * 3:
            break
        t = i / FPS
        left = Image.frombytes("RGB", (W, H), buf)
        if removed(t):
            right, tf = card, None
        else:
            tf = prod.K(t)
            k = min(nfin - 1, round(tf * FPS))
            right = Image.fromarray(fin_arr[k])
        enc.stdin.write(pair(left, right, t, tf).tobytes())
        i += 1
    enc.stdin.close()
    enc.wait()
    print(out)


if __name__ == "__main__":
    if sys.argv[1] == "stills":
        stills([float(x) for x in sys.argv[2:]])
    else:
        video(
            QC / "AURUM_REFERENCE_COMPARISON.mp4",
            ROOT / "final" / "AURUM_GOLD_SWEEPS_FINAL.mp4",
        )

"""Render the production.

    python scripts/render.py                       # final master, native 2160x3840 -> renders/aurum_gold_sweeps.mp4
    python scripts/render.py --res 1080            # a 1080x1920 preview -> renders/aurum_gold_sweeps_1080p.mp4
    python scripts/render.py --from 0 --to 12      # a stage render (seconds of final time)
    python scripts/render.py --still 7.5           # one frame -> renders/still_7.50.png

The series' final videos are always native Ultra HD 4K: every frame is drawn
at 2160x3840 (supersampled 2x), never upscaled. Frames are pure functions of
time, drawn in parallel and piped in order to FFmpeg with the series master
profile (MASTER below). The SHA-256 of the raw frame stream is printed so a
re-render can be checked bit for bit.
"""

from __future__ import annotations

import argparse
import hashlib
import itertools
import json
import os
import subprocess
import sys
from collections import deque
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
if __name__ == "__main__":
    # geometry is read when the engine is imported, so the resolution is set first;
    # the default is the final master, native 4K
    os.environ["AURUM_RES"] = (
        sys.argv[sys.argv.index("--res") + 1] if "--res" in sys.argv else "2160"
    )

from gsv.compose import Production, load, render_frame
from gsv.core import FPS, OUT_H, OUT_W

ROOT = Path(__file__).resolve().parents[1]
_P: Production | None = None
_SS = 2
LOADER = "gsv.compose:load"

# The series master profile, chosen by measurement (style bible, section 9).
# Against a lossless native-4K reference of two demanding stretches, CRF 6 /
# veryslow / aq-mode 3 scores 66.2-66.3 dB PSNR and SSIM 0.9998 (37 dB), where
# the earlier CRF 16 / slow scored 56.8-56.9 dB and 0.9985-0.9986 (28 dB).
# aq-mode 3 biases bits toward dark flat areas, where banding would show first.
# H.264 High, 8-bit 4:2:0: what phones and every platform play.
#
# The RGB frames are converted to YUV with the BT.709 matrix the file is tagged
# with. FFmpeg's automatic conversion uses BT.601, so a BT.709 player showed
# Aurum green #46E65B as (56, 205, 87); with the explicit matrix every palette
# colour displays within 2 levels of its design value (QA checks this).
MASTER = {
    "codec": "libx264",
    "profile": "high",
    # level 5.1 is what 4K-capable phones decode; pinning it makes x264 trim
    # veryslow's reference frames to fit (it chose level 6.0 unpinned), at no
    # measurable cost: 66.2 dB / SSIM 0.9998 either way
    "level": "5.1",
    "crf": 6,
    "preset": "veryslow",
    "x264_params": "aq-mode=3:vbv-maxrate=240000:vbv-bufsize=240000",
    "pix_fmt": "yuv420p",
    "colour": "BT.709 matrix, limited range, tagged BT.709",
    "audio": "aac 320k 48 kHz",
}
TO_YUV = "scale=out_color_matrix=bt709:out_range=tv:flags=lanczos+accurate_rnd+full_chroma_int"


def _load(spec: str) -> Production:
    import importlib

    mod, fn = spec.split(":")
    return getattr(importlib.import_module(mod), fn)()


def _init(ss: int, loader: str = LOADER) -> None:
    global _P, _SS
    _P = _load(loader)
    _SS = ss


def _one(i: int) -> tuple[int, bytes, list]:
    assert _P is not None
    img, boxes = render_frame(_P, i, _SS)
    return i, img.tobytes(), boxes


def encode(
    first: int,
    last: int,
    out: Path,
    audio: Path | None,
    workers: int,
    ss: int,
    loader: str = LOADER,
) -> dict:
    cmd = [
        "ffmpeg",
        "-y",
        "-hide_banner",
        "-loglevel",
        "error",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-s",
        f"{OUT_W}x{OUT_H}",
        "-r",
        str(FPS),
        "-i",
        "-",
    ]
    if audio:
        cmd += ["-ss", f"{first / FPS:.4f}", "-i", str(audio)]
    cmd += [
        "-vf",
        TO_YUV,
        "-c:v",
        MASTER["codec"],
        "-preset",
        MASTER["preset"],
        "-crf",
        str(MASTER["crf"]),
        "-x264-params",
        MASTER["x264_params"],
        "-profile:v",
        MASTER["profile"],
        "-level:v",
        MASTER["level"],
        "-pix_fmt",
        MASTER["pix_fmt"],
        "-r",
        str(FPS),
        "-g",
        str(FPS * 2),
        "-movflags",
        "+faststart",
        "-color_primaries",
        "bt709",
        "-color_trc",
        "bt709",
        "-colorspace",
        "bt709",
    ]
    if audio:
        cmd += ["-c:a", "aac", "-b:a", "320k", "-ar", "48000", "-shortest"]
    cmd += [str(out)]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    assert proc.stdin is not None
    digest = hashlib.sha256()
    boxes_out: dict[int, list] = {}
    with ProcessPoolExecutor(
        max_workers=workers, initializer=_init, initargs=(ss, loader)
    ) as pool:
        # A bounded window of frames in flight, consumed in order. pool.map would
        # queue every finished frame (25 MB each at 4K) whenever the encoder is
        # slower than the drawing, which ran out of memory at the veryslow preset.
        todo = iter(range(first, last))
        pending = deque(
            pool.submit(_one, i) for i in itertools.islice(todo, workers * 2)
        )
        while pending:
            i, data, boxes = pending.popleft().result()
            nxt = next(todo, None)
            if nxt is not None:
                pending.append(pool.submit(_one, nxt))
            digest.update(data)
            proc.stdin.write(data)
            boxes_out[i] = boxes
    proc.stdin.close()
    if proc.wait() != 0:
        raise SystemExit("ffmpeg failed")
    return {
        "frames": last - first,
        "frame_digest": digest.hexdigest(),
        "boxes": boxes_out,
        "resolution": f"{OUT_W}x{OUT_H}",
        "encoder": MASTER,
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--res", type=int, default=2160, choices=[1080, 2160])
    ap.add_argument("--from", dest="t0", type=float, default=0.0)
    ap.add_argument("--to", dest="t1", type=float, default=None)
    ap.add_argument("--still", type=float, default=None)
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--ss", type=int, default=2)
    ap.add_argument("--out", default=None)
    ap.add_argument(
        "--audio",
        default=None,
        help="mixed soundtrack WAV (default: build renders/mix.wav)",
    )
    args = ap.parse_args()
    (ROOT / "renders").mkdir(exist_ok=True)
    prod = load()
    if args.still is not None:
        img, _ = render_frame(prod, round(args.still * FPS), args.ss)
        p = ROOT / "renders" / f"still_{args.still:.2f}.png"
        img.save(p)
        print(p)
        return
    first = round(args.t0 * FPS)
    last = prod.frames if args.t1 is None else min(prod.frames, round(args.t1 * FPS))
    out = (
        Path(args.out).resolve()
        if args.out
        else ROOT
        / "renders"
        / (
            (
                "aurum_gold_sweeps.mp4"
                if args.res == 2160
                else "aurum_gold_sweeps_1080p.mp4"
            )
            if args.t1 is None and first == 0
            else f"stage_{args.t0:g}-{args.t1:g}_{args.res}.mp4"
        )
    )
    if args.audio:
        mix = Path(args.audio)
    else:
        from gsv.sound import build as build_sound

        mix = ROOT / "renders" / "mix.wav"
        sound = build_sound(prod, mix, ROOT / "renders")
        (ROOT / "renders" / "sound_events.json").write_text(json.dumps(sound, indent=1))
    res = encode(first, last, out, mix, args.workers, args.ss)
    meta = {
        "out": str(out.relative_to(ROOT)),
        "resolution": res["resolution"],
        "frames": res["frames"],
        "frame_digest_sha256": res["frame_digest"],
        "encoder": res["encoder"],
    }
    (out.with_suffix(".render.json")).write_text(json.dumps(meta, indent=1))
    (out.with_suffix(".boxes.json")).write_text(
        json.dumps({str(k): v for k, v in res["boxes"].items()})
    )
    print(json.dumps(meta))


if __name__ == "__main__":
    main()

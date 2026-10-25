"""Render the production.

    python scripts/render.py                       # full video -> renders/aurum_gold_sweeps.mp4
    python scripts/render.py --from 0 --to 12      # a stage render (seconds of final time)
    python scripts/render.py --still 7.5           # one frame -> renders/still_7.50.png

Frames are pure functions of time, drawn in parallel and piped in order to
FFmpeg (H.264 High, yuv420p, CRF 16). The SHA-256 of the raw frame stream is
printed so a re-render can be checked bit for bit.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from gsv.compose import Production, load, render_frame
from gsv.core import FPS, OUT_H, OUT_W

ROOT = Path(__file__).resolve().parents[1]
_P: Production | None = None
_SS = 2
LOADER = "gsv.compose:load"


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
        "-c:v",
        "libx264",
        "-preset",
        "slow",
        "-crf",
        "16",
        "-profile:v",
        "high",
        "-pix_fmt",
        "yuv420p",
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
        cmd += ["-c:a", "aac", "-b:a", "256k", "-ar", "48000", "-shortest"]
    cmd += [str(out)]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    assert proc.stdin is not None
    digest = hashlib.sha256()
    boxes_out: dict[int, list] = {}
    with ProcessPoolExecutor(
        max_workers=workers, initializer=_init, initargs=(ss, loader)
    ) as pool:
        for i, data, boxes in pool.map(_one, range(first, last), chunksize=4):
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
    }


def main() -> None:
    ap = argparse.ArgumentParser()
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
            "aurum_gold_sweeps.mp4"
            if args.t1 is None and first == 0
            else f"stage_{args.t0:g}-{args.t1:g}.mp4"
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
        "frames": res["frames"],
        "frame_digest_sha256": res["frame_digest"],
    }
    (out.with_suffix(".render.json")).write_text(json.dumps(meta, indent=1))
    (out.with_suffix(".boxes.json")).write_text(
        json.dumps({str(k): v for k, v in res["boxes"].items()})
    )
    print(json.dumps(meta))


if __name__ == "__main__":
    main()

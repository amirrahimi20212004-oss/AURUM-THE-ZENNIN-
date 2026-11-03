"""Render episode 11 on episode 01's encoder and sound engine.

    python scripts/render.py                  # the final: native 2160x3840 -> renders/aurum_research_11.mp4
    python scripts/render.py --res 1080       # a 1080x1920 preview -> renders/aurum_research_11_1080p.mp4
    python scripts/render.py --from 0 --to 12 # a stage render
    python scripts/render.py --still 15.5     # one frame -> renders/still_15.50.png

The final is always native Ultra HD 4K: every frame is drawn at 2160x3840
(supersampled 2x and box-filtered), never upscaled, then encoded with the
series master profile (episode 01's render.py, MASTER: H.264 High, CRF 6,
veryslow, aq-mode 3, AAC 320 kb/s). The SHA-256 of the raw frame stream is
recorded next to the output.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SERIES = ROOT.parent / "gold-sweeps" / "scripts"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--res", type=int, default=2160, choices=[1080, 2160])
    ap.add_argument("--from", dest="t0", type=float, default=0.0)
    ap.add_argument("--to", dest="t1", type=float, default=None)
    ap.add_argument("--still", type=float, default=None)
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--out", default=None)
    ap.add_argument(
        "--audio",
        default=None,
        help="a mixed soundtrack WAV (default: build renders/mix.wav)",
    )
    args = ap.parse_args()
    os.environ["AURUM_RES"] = str(
        args.res
    )  # before the engine is imported: geometry is read at import
    sys.path[:0] = [str(Path(__file__).resolve().parent), str(SERIES)]

    import importlib.util

    spec = importlib.util.spec_from_file_location(
        "series_render", SERIES / "render.py"
    )  # episode 01's encoder
    assert spec and spec.loader
    series_render = importlib.util.module_from_spec(spec)
    sys.modules["series_render"] = (
        series_render  # workers unpickle its functions by name
    )
    spec.loader.exec_module(series_render)
    from cl.compose import impact_beats, load
    from gsv.compose import render_frame
    from gsv.core import FPS

    (ROOT / "renders").mkdir(exist_ok=True)
    prod = load()
    prod.timeline.record(ROOT / "project" / "timing_map.json")
    if args.still is not None:
        img, _ = render_frame(prod, round(args.still * FPS), 2)
        p = ROOT / "renders" / f"still_{args.still:.2f}.png"
        img.save(p)
        print(p)
        return
    first = round(args.t0 * FPS)
    last = prod.frames if args.t1 is None else min(prod.frames, round(args.t1 * FPS))
    tag = "" if args.res == 2160 else "_1080p"
    out = (
        Path(args.out).resolve()
        if args.out
        else ROOT
        / "renders"
        / (
            f"aurum_research_11{tag}.mp4"
            if args.t1 is None and first == 0
            else f"stage_{args.t0:g}-{args.t1:g}{tag}.mp4"
        )
    )
    if args.audio:
        mix = Path(args.audio)
    else:
        from gsv.sound import build as build_sound

        mix = ROOT / "renders" / "mix.wav"
        sound = build_sound(prod, mix, ROOT / "renders", impacts=impact_beats(prod))
        (ROOT / "renders" / "sound_events.json").write_text(json.dumps(sound, indent=1))
    res = series_render.encode(
        first, last, out, mix, args.workers, 2, loader="cl.compose:load"
    )
    meta = {
        "out": str(out.relative_to(ROOT)),
        "resolution": res["resolution"],
        "frames": res["frames"],
        "frame_digest_sha256": res["frame_digest"],
        "encoder": res["encoder"],
    }
    out.with_suffix(".render.json").write_text(json.dumps(meta, indent=1))
    out.with_suffix(".boxes.json").write_text(
        json.dumps({str(k): v for k, v in res["boxes"].items()})
    )
    print(json.dumps(meta))


if __name__ == "__main__":
    main()

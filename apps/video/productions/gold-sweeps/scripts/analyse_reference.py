"""Measure the reference video: frames, regions, subtitles, audio.

Everything here is measured from the file, frame by frame. Nothing is
assumed about frame rate or timing. Outputs go to reference_analysis/:

  frame_metrics.csv     per frame: luminance and motion per screen region
  subtitle_segments.csv every burned-in subtitle, first and last frame
  audio_envelope.csv    10 ms RMS of the soundtrack
  audio_events.csv      speech runs and sharp onsets (effects)
  frames/               the reference frames used for reading text (local only)

Usage: python scripts/analyse_reference.py reference/reference.mp4
"""

from __future__ import annotations

import csv
import json
import subprocess
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "reference_analysis"

# Screen regions in the reference's own 576x1024 pixels, read off frames.
REGIONS = {
    "labels": (100, 140),  # brand / instrument line
    "headline": (140, 250),  # headline or hero statistic
    "chart": (250, 640),  # charts, bars, grids
    "subtitle": (650, 740),  # burned-in captions
}


def probe(path: Path) -> dict:
    out = subprocess.run(
        [
            "ffprobe",
            "-v",
            "error",
            "-show_streams",
            "-show_format",
            "-of",
            "json",
            str(path),
        ],
        capture_output=True,
        check=True,
    ).stdout
    return json.loads(out)


def frames(path: Path, w: int, h: int):
    proc = subprocess.Popen(
        [
            "ffmpeg",
            "-v",
            "error",
            "-i",
            str(path),
            "-f",
            "rawvideo",
            "-pix_fmt",
            "gray",
            "-",
        ],
        stdout=subprocess.PIPE,
    )
    assert proc.stdout is not None
    size = w * h
    while True:
        buf = proc.stdout.read(size)
        if len(buf) < size:
            break
        yield np.frombuffer(buf, np.uint8).reshape(h, w)
    proc.wait()


def subtitle_segments(sigs: list[np.ndarray], fps: float) -> list[dict]:
    """Group frames whose bright-text mask in the caption band is stable."""
    segs: list[dict] = []
    cur = None
    for i, s in enumerate(sigs):
        ink = int(s.sum())
        if ink < 40:  # no caption on screen
            if cur:
                segs.append(cur)
                cur = None
            continue
        if cur is not None:
            ref = cur["sig"]
            union = np.logical_or(ref, s).sum()
            changed = np.logical_xor(ref, s).sum() / max(union, 1)
            if changed > 0.35:
                segs.append(cur)
                cur = None
        if cur is None:
            cur = {"start": i, "end": i, "sig": s, "peak_ink": ink, "peak_frame": i}
        else:
            cur["end"] = i
            if ink > cur["peak_ink"]:
                cur["peak_ink"], cur["peak_frame"], cur["sig"] = ink, i, s
    if cur:
        segs.append(cur)
    out = []
    for k, sgm in enumerate(s for s in segs if s["end"] - s["start"] >= 2):
        out.append(
            {
                "segment": k + 1,
                "first_frame": sgm["start"],
                "last_frame": sgm["end"],
                "start_s": round(sgm["start"] / fps, 3),
                "end_s": round((sgm["end"] + 1) / fps, 3),
                "peak_frame": sgm["peak_frame"],
            }
        )
    return out


def audio(path: Path) -> tuple[np.ndarray, int]:
    sr = 16000
    raw = subprocess.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-i",
            str(path),
            "-ac",
            "1",
            "-ar",
            str(sr),
            "-f",
            "f32le",
            "-",
        ],
        capture_output=True,
        check=True,
    ).stdout
    return np.frombuffer(raw, np.float32).astype(np.float64), sr


def main() -> None:
    ref = (
        Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "reference" / "reference.mp4"
    )
    OUT.mkdir(exist_ok=True)
    meta = probe(ref)
    v = next(s for s in meta["streams"] if s["codec_type"] == "video")
    w, h = int(v["width"]), int(v["height"])
    num, den = (int(x) for x in v["r_frame_rate"].split("/"))
    fps = num / den

    rows, sigs = [], []
    prev = None
    for i, f in enumerate(frames(ref, w, h)):
        row: dict = {
            "frame": i,
            "t": round(i / fps, 4),
            "luma": round(float(f.mean()), 3),
        }
        for name, (y0, y1) in REGIONS.items():
            region = f[y0:y1].astype(np.int16)
            row[f"{name}_motion"] = (
                0.0
                if prev is None
                else round(float(np.abs(region - prev[y0:y1]).mean()), 4)
            )
            row[f"{name}_ink"] = int((f[y0:y1] > 170).sum())
        row["motion"] = (
            0.0
            if prev is None
            else round(float(np.abs(f.astype(np.int16) - prev).mean()), 4)
        )
        rows.append(row)
        band = f[REGIONS["subtitle"][0] : REGIONS["subtitle"][1], 30 : w - 30]
        sigs.append(band[::2, ::2] > 170)
        prev = f.astype(np.int16)

    with open(OUT / "frame_metrics.csv", "w", newline="") as fh:
        wr = csv.DictWriter(fh, fieldnames=list(rows[0]))
        wr.writeheader()
        wr.writerows(rows)

    segs = subtitle_segments(sigs, fps)
    with open(OUT / "subtitle_segments.csv", "w", newline="") as fh:
        wr = csv.DictWriter(fh, fieldnames=list(segs[0]))
        wr.writeheader()
        wr.writerows(segs)

    # one crop per subtitle segment, for reading the words (local only)
    crops = OUT / "frames"
    crops.mkdir(exist_ok=True)
    for sgm in segs:
        t = sgm["peak_frame"] / fps
        subprocess.run(
            [
                "ffmpeg",
                "-v",
                "error",
                "-y",
                "-ss",
                f"{t:.3f}",
                "-i",
                str(ref),
                "-frames:v",
                "1",
                str(crops / f"seg{sgm['segment']:02d}.png"),
            ],
            check=True,
        )

    a, sr = audio(ref)
    hop = sr // 100
    n = len(a) // hop
    rms = np.sqrt((a[: n * hop].reshape(n, hop) ** 2).mean(axis=1))
    with open(OUT / "audio_envelope.csv", "w", newline="") as fh:
        wr = csv.writer(fh)
        wr.writerow(["t", "rms"])
        wr.writerows((round(i / 100, 2), round(float(x), 5)) for i, x in enumerate(rms))

    # spectral flux onsets in 2-8 kHz: whooshes, ticks and hits live there, speech mostly does not
    win = 1024
    spec = []
    for i in range(0, len(a) - win, hop):
        mag = np.abs(np.fft.rfft(a[i : i + win] * np.hanning(win)))
        spec.append(mag)
    spec_arr = np.array(spec)
    freqs = np.fft.rfftfreq(win, 1 / sr)
    hi = spec_arr[:, (freqs > 2000) & (freqs < 8000)]
    flux = np.maximum(0, np.diff(hi, axis=0)).sum(axis=1)
    thr = np.median(flux) + 6 * np.median(np.abs(flux - np.median(flux)))
    onsets = [
        i + 1
        for i in range(1, len(flux) - 1)
        if flux[i] > thr and flux[i] >= flux[i - 1] and flux[i] >= flux[i + 1]
    ]
    events = []
    last = -100
    for o in onsets:
        if o - last >= 15:
            events.append(
                {
                    "t": round(o / 100, 2),
                    "kind": "onset_2_8khz",
                    "strength": round(float(flux[o - 1] / thr), 2),
                }
            )
            last = o
    # speech runs: smoothed envelope above an adaptive floor
    smooth = np.convolve(rms, np.ones(15) / 15, mode="same")
    floor = np.percentile(smooth, 20)
    on = smooth > max(floor * 2.5, 0.01)
    start = None
    for i, flag in enumerate(on):
        if flag and start is None:
            start = i
        if not flag and start is not None:
            if i - start >= 20:
                events.append(
                    {
                        "t": round(start / 100, 2),
                        "kind": "sound_run_start",
                        "strength": round((i - start) / 100, 2),
                    }
                )
            start = None
    events.sort(key=lambda e: e["t"])
    with open(OUT / "audio_events.csv", "w", newline="") as fh:
        wr = csv.DictWriter(fh, fieldnames=["t", "kind", "strength"])
        wr.writeheader()
        wr.writerows(events)

    summary = {
        "file": str(ref.name),
        "width": w,
        "height": h,
        "fps": fps,
        "frames": len(rows),
        "duration_s": float(meta["format"]["duration"]),
        "audio": {
            k: next(s for s in meta["streams"] if s["codec_type"] == "audio").get(k)
            for k in ("codec_name", "sample_rate", "channels")
        },
        "subtitle_segments": len(segs),
        "onsets": sum(1 for e in events if e["kind"] == "onset_2_8khz"),
    }
    (OUT / "measurement_summary.json").write_text(json.dumps(summary, indent=1))
    print(json.dumps(summary, indent=1))


if __name__ == "__main__":
    main()

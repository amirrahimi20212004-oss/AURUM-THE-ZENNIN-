"""Write the Stage A deliverables from measured data plus the shot reading.

reference_analysis/shot_breakdown.csv
reference_analysis/storyboard.md
reference_analysis/animation_specification.json
reference_analysis/audio_timeline.csv
reference_analysis/reference_contact_sheet.png   (reference frames; local only)
"""

from __future__ import annotations

import csv
import json
import subprocess
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from reference_shots import CAPTIONS, FIGURES, PROMOTIONAL_CAPTIONS, REMOVED, SHOTS

ROOT = Path(__file__).resolve().parents[1]
RA = ROOT / "reference_analysis"
REF = ROOT / "reference" / "reference.mp4"
FPS = 30


def frame_no(t: float) -> int:
    return round(t * FPS)


def load_segments() -> list[dict]:
    return list(csv.DictReader(open(RA / "subtitle_segments.csv")))


def audio_mono(sr: int = 16000) -> np.ndarray:
    raw = subprocess.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-i",
            str(REF),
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
    return np.frombuffer(raw, np.float32).astype(np.float64)


def dbfs(x: np.ndarray) -> float:
    return float(20 * np.log10(max(np.sqrt((x**2).mean()) if len(x) else 0.0, 1e-9)))


def main() -> None:
    segs = load_segments()
    by_id = {int(s["segment"]): s for s in segs}

    # --- shot_breakdown.csv ------------------------------------------------------------
    fields = [
        "id",
        "name",
        "start_s",
        "end_s",
        "start_frame",
        "end_frame",
        "narration",
        "background",
        "visible_text",
        "text_style",
        "text_coords",
        "chart",
        "candles",
        "chart_motion",
        "levels",
        "annotations",
        "camera",
        "zoom",
        "entrances",
        "exits",
        "direction",
        "speed",
        "transition_out",
        "sfx",
        "sync",
        "kept",
    ]
    with open(RA / "shot_breakdown.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=fields)
        w.writeheader()
        for s in SHOTS:
            row = {k: s.get(k, "") for k in fields}
            row["start_frame"] = frame_no(s["start_s"])
            row["end_frame"] = frame_no(s["end_s"]) - 1
            row["narration"] = " / ".join(
                f"[{c}] {CAPTIONS[c].replace('**', '')}" for c in s["captions"]
            )
            row["kept"] = (
                "no (promotional)"
                if s["id"] in ("S09", "S10")
                else (
                    "partly (promotional box 17.20-20.30 removed)"
                    if s["id"] == "S03"
                    else "yes"
                )
            )
            w.writerow(row)

    # --- audio_timeline.csv --------------------------------------------------------------
    a = audio_mono()
    sr = 16000
    rows = []
    for s in segs:
        i = int(s["segment"])
        t0, t1 = float(s["start_s"]), float(s["end_s"])
        rows.append(
            {
                "kind": "narration",
                "id": f"C{i:02d}",
                "start_s": t0,
                "end_s": t1,
                "start_frame": int(s["first_frame"]),
                "end_frame": int(s["last_frame"]),
                "level_dbfs": round(dbfs(a[int(t0 * sr) : int(t1 * sr)]), 1),
                "text": CAPTIONS[i].replace("**", ""),
                "note": "PROMOTIONAL - removed" if i in PROMOTIONAL_CAPTIONS else "",
            }
        )
    # gaps between phrases: the bed, or an effect when markedly louder
    for prev, nxt in zip(segs, segs[1:], strict=False):
        g0, g1 = float(prev["end_s"]) + 0.08, float(nxt["start_s"]) - 0.05
        if g1 - g0 < 0.25:
            continue
        lvl = dbfs(a[int(g0 * sr) : int(g1 * sr)])
        rows.append(
            {
                "kind": "effect_or_bed",
                "id": "",
                "start_s": round(g0, 2),
                "end_s": round(g1, 2),
                "start_frame": frame_no(g0),
                "end_frame": frame_no(g1),
                "level_dbfs": round(lvl, 1),
                "text": (
                    "louder than the bed: a speech tail past the caption, or a transition accent (not separable by level alone)"
                    if lvl > -25
                    else "music bed only (sub-bass pad, 35-60 Hz peak)"
                ),
                "note": "",
            }
        )
    rows.append(
        {
            "kind": "effect",
            "id": "",
            "start_s": 63.8,
            "end_s": 64.6,
            "start_frame": frame_no(63.8),
            "end_frame": frame_no(64.6),
            "level_dbfs": round(dbfs(a[int(63.8 * sr) : int(64.6 * sr)]), 1),
            "text": "platform end-card sting",
            "note": "PROMOTIONAL - removed",
        }
    )
    rows.sort(key=lambda r: r["start_s"])
    with open(RA / "audio_timeline.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)

    # --- animation_specification.json ------------------------------------------------------
    spec = {
        "source": {
            "file": REF.name,
            "width": 576,
            "height": 1024,
            "fps": FPS,
            "frames": 2035,
            "duration_s": 67.87,
        },
        "measured_palette": {
            "background_edge": "#08090e",
            "background_centre": "#0f1019",
            "level_line_blue": "#4f628c",
            "accent_blue_label": "#5e77b4",
            "bearish_candle": "#b45a53",
            "bullish_candle_and_text": "#e4e4ec",
            "hero_text": "#eeeeef",
            "secondary_text": "#a3a6af",
            "yes_green": "#59ab8f",
        },
        "typography": {
            "family": "Montserrat (closest match; OFL)",
            "headline": "ExtraBold, ~19 px at 576 wide, all caps, white",
            "hero_stat": "ExtraBold, ~56 px, white, tight tracking",
            "labels": "SemiBold, ~6 px, all caps, tracking ~2 px, grey or blue",
            "captions": "SemiBold ~19 px, white, centred at y~678, figures in ExtraBold",
        },
        "motion_grammar": {
            "element_entrance": "fade with a small upward drift (~6 px), 0.25-0.35 s, ease-out",
            "counters": "count up over ~1.3 s, strong ease-out (cubic or steeper)",
            "lines": "wipe left to right over ~0.5 s",
            "candles": "appear left to right at ~12-16 per second; each fades in over ~3 frames",
            "scene_change": "dissolve through dark over ~0.4-0.6 s; luma dips measured at 11.2, 20.4, 33.2, 43.5, 53.2 s",
            "camera": "reframes are push-ins / pull-outs on the chart (4.2-4.7 s push-in; 20.4-21.0 s pull-out; 42.4-43.5 s push-in); slow drift 46-50 s",
            "captions": "one phrase at a time, fade in ~0.15 s, fade out ~0.15 s",
        },
        "shots": SHOTS,
        "figures": FIGURES,
        "removed": REMOVED,
        "captions": [
            {
                "id": int(s["segment"]),
                "start_s": float(s["start_s"]),
                "end_s": float(s["end_s"]),
                "first_frame": int(s["first_frame"]),
                "last_frame": int(s["last_frame"]),
                "text": CAPTIONS[int(s["segment"])],
                "promotional": int(s["segment"]) in PROMOTIONAL_CAPTIONS,
            }
            for s in segs
        ],
        "audio": {
            "integrated_loudness_lufs": -19.0,
            "loudness_range_lu": 4.0,
            "speech_median_dbfs": -18.8,
            "bed": "continuous low pad, energy 35-60 Hz and ~100 Hz, 12-18 dB under the voice; changes chord every 2-4 s",
            "effects": "sparse transition accents in some gaps (-16 to -22 dBFS); no counter ticks audible above the bed",
            "voice": "single narrator, fundamental ~180-220 Hz",
        },
    }
    (RA / "animation_specification.json").write_text(
        json.dumps(spec, indent=1, ensure_ascii=False)
    )

    # --- storyboard.md ---------------------------------------------------------------------
    md = [
        "# Reference storyboard",
        "",
        "Measured from the reference file: 576×1024, 30 fps, 2,035 frames, 67.87 s, AAC stereo 44.1 kHz.",
        "Caption timings are measured from the burned-in subtitles, frame by frame "
        "(`subtitle_segments.csv`); they track the speech envelope (see `audio_timeline.csv`).",
        "",
        "The reference is QuantLab's (`QUANT_LAB.DE`, TikTok @thequantbuilder). These notes describe "
        "its craft so Aurum's own production can match the visual language; its footage is not reused.",
        "",
        "## Removed (promotional)",
        "",
        *(f"- {r['from_s']:.2f}–{r['to_s']:.2f} s: {r['what']}" for r in REMOVED),
        "",
        "## Figures the reference states",
        "",
        "| figure | meaning | on screen at (s) | spoken |",
        "|---|---|---|---|",
        *(
            f"| {f['figure']} | {f['meaning']} | {', '.join(str(x) for x in f['shown_at_s']) or '—'} | {'yes' if f['spoken'] else 'no'} |"
            for f in FIGURES
        ),
        "",
        "Counter values seen mid-animation (32.9%, 69.4%, 85.7%, 89.7%, 91.1%, 25%, 66%, 82%) are not findings.",
        "",
    ]
    for s in SHOTS:
        md += [
            f"## {s['id']} — {s['name']}  ({s['start_s']:.2f}–{s['end_s']:.2f} s, frames {frame_no(s['start_s'])}–{frame_no(s['end_s']) - 1})",
            "",
            "**Narration**",
            "",
            *(
                f"- C{c:02d} {by_id[c]['start_s']}–{by_id[c]['end_s']} s (f{by_id[c]['first_frame']}–{by_id[c]['last_frame']}): "
                f"“{CAPTIONS[c].replace('**', '')}”"
                + (" — **promotional, removed**" if c in PROMOTIONAL_CAPTIONS else "")
                for c in s["captions"]
            ),
            "",
            "| aspect | reading |",
            "|---|---|",
            *(
                f"| {k.replace('_', ' ')} | {str(s[k]).replace('|', '/')} |"
                for k in (
                    "background",
                    "visible_text",
                    "text_style",
                    "text_coords",
                    "chart",
                    "candles",
                    "chart_motion",
                    "levels",
                    "annotations",
                    "camera",
                    "zoom",
                    "entrances",
                    "exits",
                    "direction",
                    "speed",
                    "transition_out",
                    "sfx",
                    "sync",
                )
            ),
            "",
        ]
    (RA / "storyboard.md").write_text("\n".join(md), encoding="utf-8")

    # --- reference_contact_sheet.png -------------------------------------------------------
    font = ImageFont.truetype(
        "/usr/share/fonts/opentype/montserrat/Montserrat-SemiBold.otf", 15
    )
    picks = []
    for s in SHOTS:
        dur = s["end_s"] - s["start_s"]
        for frac in (0.15, 0.5, 0.9):
            picks.append((s["id"], s["start_s"] + dur * frac))
    w, h = 192, 341
    cols = 6
    rows_n = (len(picks) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * w, rows_n * (h + 22)), (24, 24, 24))
    d = ImageDraw.Draw(sheet)
    for k, (sid, t) in enumerate(picks):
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
        im = Image.frombytes("RGB", (576, 1024), raw).resize((w, h))
        x, y = (k % cols) * w, (k // cols) * (h + 22)
        sheet.paste(im, (x, y))
        d.text(
            (x + 4, y + h + 2),
            f"{sid}  {t:.2f}s  f{frame_no(t)}",
            fill=(255, 220, 90),
            font=font,
        )
    sheet.save(RA / "reference_contact_sheet.png")
    print("wrote", sorted(p.name for p in RA.iterdir() if p.is_file()))


if __name__ == "__main__":
    main()

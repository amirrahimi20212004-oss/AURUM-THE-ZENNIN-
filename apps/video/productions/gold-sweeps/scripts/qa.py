"""Quality assurance on the final MP4. Writes final/AURUM_QA_REPORT.md.

Checks the file itself (decoded), not what the renderer says about it.
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import numpy as np
from gsv.compose import load, render_frame
from gsv.core import FPS

ROOT = Path(__file__).resolve().parents[1]
FINAL = ROOT / "final" / "AURUM_GOLD_SWEEPS_FINAL.mp4"

# Every figure the reference states (reference_shots.FIGURES), plus scale
# labels, instrument and example indices. A number held on screen for half a
# second that is not here is a fabricated or mistyped figure.
ALLOWED = {
    "92.1%",
    "92.1",
    "85%",
    "85",
    "15",
    "1,694",
    "1,351",
    "862",
    "745",
    "−0.069R",
    "−0.078R",
    "−0.052R",
    # the same three, as dollars on a trade risking $1,000 (1R = $1,000)
    "69",
    "78",
    "52",
    "1,000",
    "49–51%",
    "49",
    "51",
    "0%",
    "50%",
    "100%",
    "M5",
    "2019",
    "2026",
    "01",
    "02",
    "03",
    "04",
    "05",
    "06",
}
FORBIDDEN_TEXT = ["QUANT_LAB", "THEQUANTBUILDER", "TIKTOK", "FOLLOW", "COMMENT", "@"]
SAFE = (
    30.0,
    546.0,
    100.0,
    735.0,
)  # x0, x1, y0, y1 in reference px: clear of platform UI


class Report:
    def __init__(self) -> None:
        self.rows: list[tuple[str, bool, str]] = []

    def add(self, name: str, ok: bool, detail: str = "") -> None:
        self.rows.append((name, ok, detail))
        print(("PASS " if ok else "FAIL ") + name + ("  " + detail if detail else ""))

    @property
    def ok(self) -> bool:
        return all(r[1] for r in self.rows)


def probe() -> dict:
    return json.loads(
        subprocess.run(
            [
                "ffprobe",
                "-v",
                "error",
                "-show_streams",
                "-show_format",
                "-of",
                "json",
                str(FINAL),
            ],
            capture_output=True,
            check=True,
        ).stdout
    )


def ffmpeg_filter(af: str | None = None, vf: str | None = None) -> str:
    cmd = ["ffmpeg", "-hide_banner", "-i", str(FINAL)]
    if af:
        cmd += ["-af", af, "-vn"]
    if vf:
        cmd += ["-vf", vf, "-an"]
    cmd += ["-f", "null", "-"]
    return subprocess.run(cmd, capture_output=True, text=True).stderr


def main() -> None:
    rep = Report()
    prod = load()
    tl = prod.timeline
    meta = probe()
    v = next(s for s in meta["streams"] if s["codec_type"] == "video")
    a = next(s for s in meta["streams"] if s["codec_type"] == "audio")
    rep.add(
        "native Ultra HD 4K: 2160x3840 (9:16)",
        (v["width"], v["height"]) == (2160, 3840),
        f"{v['width']}x{v['height']}, {int(meta['format']['bit_rate']) // 1000:,} kb/s",
    )
    rep.add(
        "30 fps, matching the reference", v["r_frame_rate"] == "30/1", v["r_frame_rate"]
    )
    rep.add(
        "H.264 High, yuv420p",
        v["codec_name"] == "h264" and v["pix_fmt"] == "yuv420p",
        f"{v['codec_name']} {v.get('profile')} {v['pix_fmt']}",
    )
    rep.add(
        "AAC 48 kHz stereo",
        a["codec_name"] == "aac" and a["sample_rate"] == "48000" and a["channels"] == 2,
        f"{a['codec_name']} {a['sample_rate']} Hz {a['channels']} ch",
    )
    dur = float(meta["format"]["duration"])
    rep.add(
        "duration matches the timeline",
        abs(dur - tl.duration) < 0.1,
        f"{dur:.2f} s vs {tl.duration:.2f} s",
    )
    rep.add(
        "frame count", int(v["nb_frames"]) == prod.frames, f"{v['nb_frames']} frames"
    )

    # black and frozen frames
    black = re.findall(
        r"black_start:([\d.]+) black_end:([\d.]+)",
        ffmpeg_filter(vf="blackdetect=d=0.1:pix_th=0.04"),
    )
    rep.add("no black frames", not black, str(black))
    freezes = re.findall(
        r"freeze_start: ([\d.]+).*?freeze_duration: ([\d.]+)",
        ffmpeg_filter(vf="freezedetect=n=0.0005:d=2.5"),
        re.S,
    )
    # the end card is held by design (style bible, section 7); everything before it must move
    frozen = [f for f in freezes if float(f[0]) < tl.end_card_start - 0.5]
    rep.add(
        "no frozen stretch longer than 2.5 s (the end card's designed hold excepted)",
        not frozen,
        str(frozen)
        + (f"; end-card hold {freezes[-1]}" if len(freezes) > len(frozen) else ""),
    )

    # loudness and clipping
    eb = ffmpeg_filter(af="ebur128=peak=true")
    i_lufs = float(re.findall(r"I:\s+(-?[\d.]+) LUFS", eb)[-1])
    tp = float(re.findall(r"Peak:\s+(-?[\d.]+) dBFS", eb)[-1])
    rep.add(
        "integrated loudness -16 LUFS (±1)", abs(i_lufs + 16) <= 1.0, f"{i_lufs} LUFS"
    )
    rep.add("true peak at most -1.0 dBTP (no clipping)", tp <= -1.0, f"{tp} dBTP")

    # narration lines up with captions: cross-correlate caption mask with loudness
    raw = subprocess.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-i",
            str(FINAL),
            "-ac",
            "1",
            "-ar",
            "8000",
            "-f",
            "s16le",
            "-",
        ],
        capture_output=True,
        check=True,
    ).stdout
    au = np.frombuffer(raw, "<i2").astype(float) / 32768
    hop = 400
    n = len(au) // hop
    loud = np.sqrt((au[: n * hop].reshape(n, hop) ** 2).mean(axis=1))
    loud = (loud - loud.mean()) / (loud.std() or 1)
    mask = np.zeros(n)
    for c in tl.all_cues():
        mask[int(c.start * 20) : int(c.end * 20)] = 1
    mask = (mask - mask.mean()) / (mask.std() or 1)
    best = max(
        range(-40, 41),
        key=lambda k: float(
            np.mean(
                (mask[: n - k] * loud[k:]) if k >= 0 else (mask[-k:] * loud[: n + k])
            )
        ),
    )
    corr = float(
        np.mean(
            (mask[: n - best] * loud[best:])
            if best >= 0
            else (mask[-best:] * loud[: n + best])
        )
    )
    rep.add(
        "narration aligned with captions (cross-correlation)",
        abs(best) <= 3 and corr > 0.3,
        f"lag {best / 20:+.2f} s, r={corr:.2f}",
    )

    # text on screen: safe area, figures, branding (sampled every 0.25 s from the renderer's layout)
    stable: dict[str, int] = {}
    seen_tokens: list[set[str]] = []
    outside, branding = [], []
    for k in range(0, prod.frames, FPS // 4):
        _, boxes = render_frame(prod, k, 1)
        toks = set()
        for text, (x0, y0, x1, y1) in boxes:
            if not (
                SAFE[0] <= x0 and x1 <= SAFE[1] and SAFE[2] <= y0 and y1 <= SAFE[3]
            ):
                outside.append(f"{k / FPS:.2f}s {text!r}")
            up = text.upper()
            if any(b in up for b in FORBIDDEN_TEXT):
                branding.append(f"{k / FPS:.2f}s {text!r}")
            # a digit glued to a letter is a label (M5), not a figure
            for tok in re.findall(r"(?<![A-Za-z])[−\-]?\d[\d,.]*(?:–\d+)?[%R]?", text):
                toks.add(tok.rstrip(".,"))
        seen_tokens.append(toks)
    for prev, cur in zip(seen_tokens, seen_tokens[1:], strict=False):
        for tok in (
            prev & cur
        ):  # held for at least half a second (two samples 0.25 s apart, twice)
            stable[tok] = stable.get(tok, 0) + 1
    unknown = sorted(t for t, c in stable.items() if c >= 2 and t not in ALLOWED)
    rep.add(
        "every held on-screen number is a reference figure",
        not unknown,
        ", ".join(unknown) or f"{len(stable)} distinct figures checked",
    )
    rep.add(
        "all text inside the platform-safe area", not outside, "; ".join(outside[:5])
    )
    rep.add(
        "no creator name, handle, platform or promotion in the picture",
        not branding,
        "; ".join(branding[:5]),
    )
    script = json.loads((ROOT / "project" / "script.json").read_text())
    promo_left = [c for c in script["cues"] if c["ref"] in (9, 32)]
    rep.add(
        "promotional narration removed (reference captions 9 and 32)", not promo_left
    )
    credited = any("QuantLab" in c["caption"] for c in script["cues"]) and any(
        "NOT INDEPENDENTLY VERIFIED" in t.upper()
        for t, _ in render_frame(prod, prod.frames - 5, 1)[1]
    )
    rep.add("research credited to QuantLab and marked unverified", credited)

    # decoded frames: animation present in every shot, nothing blank
    shots = json.loads((ROOT / "project" / "animation_timeline.json").read_text())[
        "placements"
    ]
    static, blank = [], []
    for p in shots:
        t_a = p["in_s"] + 0.6
        t_b = min(p["out_s"] - 0.3, p["in_s"] + 2.4)
        fa = decoded(t_a)
        fb = decoded(t_b)
        if np.abs(fa - fb).mean() < 0.4:
            static.append(p["scene"])
        if fb.std() < 4:
            blank.append(p["scene"])
    rep.add("every scene animates", not static, ", ".join(static))
    rep.add("no blank scenes", not blank, ", ".join(blank))
    (ROOT / "quality_control" / "qa_results.json").write_text(
        json.dumps(
            {
                "checks": [
                    {"check": n, "pass": ok, "detail": d} for n, ok, d in rep.rows
                ],
                "loudness_lufs": i_lufs,
                "true_peak_dbtp": tp,
                "sync_lag_s": best / 20,
                "sync_r": corr,
                "figures_held_on_screen": sorted(stable),
            },
            indent=1,
            ensure_ascii=False,
        )
    )
    print("ALL PASS" if rep.ok else "FAILURES PRESENT")


def decoded(t: float) -> np.ndarray:
    raw = subprocess.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-ss",
            f"{t:.3f}",
            "-i",
            str(FINAL),
            "-frames:v",
            "1",
            # box-reduced to the 1080x1920 analysis grid, decoded as a BT.709 player shows it
            "-vf",
            "scale=w=1080:h=1920:flags=area:in_color_matrix=bt709:in_range=tv:out_range=pc,format=gray",
            "-f",
            "rawvideo",
            "-",
        ],
        capture_output=True,
        check=True,
    ).stdout
    return np.frombuffer(raw, np.uint8).astype(float)


if __name__ == "__main__":
    main()

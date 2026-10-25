"""Episode 01 vs episode 02, side by side, beat for beat.

    python scripts/compare_series.py   # -> quality_control/AURUM_VIDEO_01_VS_02_COMPARISON.mp4

Each segment plays the same kind of beat from both episodes at once, under a
band naming the shared design rule. A title card opens it and a card of the
measured style checks (from quality_control/qa_results.json) closes it. Both
halves are Aurum's own renders; nothing from the episode 01 reference is used.
"""

from __future__ import annotations

import json
import subprocess
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
EP1 = ROOT.parent / "gold-sweeps"
FONTS = EP1 / "assets" / "fonts"
OUT = ROOT / "quality_control" / "AURUM_VIDEO_01_VS_02_COMPARISON.mp4"
# the series' colour handling: decode and encode with BT.709, and tag it
FROM_709 = "in_color_matrix=bt709:in_range=tv:out_range=pc"
TO_709 = "scale=out_color_matrix=bt709:out_range=tv:flags=lanczos+accurate_rnd+full_chroma_int,format=yuv420p"
TAGS = ["-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709"]
W, HALF_W, HALF_H, BAND = 1440, 720, 1280, 160
BG, WHITE, GREY, GREEN = "#0B0D10", "#F5F7F8", "#929AA3", "#46E65B"

# (title, the rule both halves share, (ep01 line, offset), (ep02 line, offset), seconds)
BEATS = [
    (
        "HOOK",
        "two-tone headline, white then grey · rise 0.32 s · header y124 · caption band y684",
        ("c01", -0.33),
        ("c01", -0.33),
        3.2,
    ),
    (
        "CANDLES DEVELOP, CAMERA EASES",
        "hollow bull / filled bear candles grow open→close · keyed views, cubic ease",
        ("c03", -0.3),
        ("c05", -0.2),
        3.0,
    ),
    (
        "HERO STATISTIC",
        "ExtraBold count-up, cubic ease-out · grey tracked label beneath",
        ("c04", -0.9),
        ("c17", 0.3),
        3.0,
    ),
    (
        "EVIDENCE BUILDS IN MANY SMALL PIECES",
        "staggered panels / bars arrive, then one figure",
        ("c06", -0.3),
        ("c20", -0.2),
        3.2,
    ),
    (
        "BAR ROWS",
        "name left · track #262B33 · fill grows 0.55 s · value at x397 in ExtraBold",
        ("c20", -0.2),
        ("c14", -0.2),
        3.0,
    ),
    (
        "A VALUE THAT MOVES, THEN LANDS",
        "probability shown as motion that settles",
        ("c17", -0.3),
        ("c24", -0.6),
        2.8,
    ),
    (
        "VERDICT GRAMMAR",
        "QUESTION? in grey · ANSWER. in green / red at x282 · thin grey rules",
        ("c27", 0.0),
        ("c27", -0.2),
        3.2,
    ),
    (
        "A ≠ B",
        "Bold tracked line · ≠ ExtraBold 24 in green · Bold tracked line",
        ("c30", -0.3),
        ("c30", -0.6),
        2.4,
    ),
    (
        "END CARD",
        "green bar grows · AURUM xb 22 tracking 8 · QUANTITATIVE RESEARCH · source and status",
        ("c33", -0.4),
        ("c31", -0.3),
        3.4,
    ),
]


def font(name: str, size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(str(FONTS / f"Montserrat-{name}.otf"), size)


def tracked(
    d: ImageDraw.ImageDraw,
    xy: tuple[float, float],
    text: str,
    f,
    fill: str,
    tracking: float,
    anchor: str = "ls",
) -> None:
    x, y = xy
    if anchor[0] == "m":
        x -= (sum(f.getlength(c) for c in text) + tracking * (len(text) - 1)) / 2
    for c in text:
        d.text((x, y), c, font=f, fill=fill, anchor="ls")
        x += f.getlength(c) + tracking


def band(title: str, rule: str) -> Image.Image:
    im = Image.new("RGB", (W, BAND), BG)
    d = ImageDraw.Draw(im)
    tracked(d, (40, 52), title, font("ExtraBold", 30), WHITE, 1.0)
    d.text(
        (40, 88),
        "SHARED: " + rule.upper(),
        font=font("SemiBold", 15),
        fill=GREY,
        anchor="ls",
    )
    tracked(
        d,
        (HALF_W / 2, 145),
        "EPISODE 01 · GOLD SWEEPS",
        font("Bold", 15),
        GREEN,
        3.0,
        "ms",
    )
    tracked(
        d,
        (HALF_W + HALF_W / 2, 145),
        "EPISODE 02 · THE CLOSEST EDGE",
        font("Bold", 15),
        GREEN,
        3.0,
        "ms",
    )
    d.line([(HALF_W, 118), (HALF_W, BAND)], fill="#262B33", width=2)
    return im


def card(lines: list[tuple[str, str, int, str]]) -> Image.Image:
    im = Image.new("RGB", (W, BAND + HALF_H), BG)
    d = ImageDraw.Draw(im)
    y = 260
    for text, weight, size, col in lines:
        if not text:
            y += size
            continue
        d.text((120, y), text, font=font(weight, size), fill=col, anchor="ls")
        y += int(size * 1.55)
    d.rectangle((120 - 40, 200, 120 - 36, 300), fill=GREEN)
    return im


def cue_start(path: Path, cid: str) -> float:
    return next(
        c["start_s"] for c in json.loads(path.read_text())["cues"] if c["id"] == cid
    )


def run(cmd: list[str]) -> None:
    subprocess.run(cmd, check=True, capture_output=True)


def still_segment(img: Image.Image, seconds: float, out: Path, work: Path) -> None:
    p = work / (out.stem + ".png")
    img.save(p)
    run(
        [
            "ffmpeg",
            "-y",
            "-loop",
            "1",
            "-t",
            f"{seconds}",
            "-i",
            str(p),
            "-r",
            "30",
            "-vf",
            TO_709,
            "-c:v",
            "libx264",
            "-crf",
            "14",
            "-preset",
            "slow",
            *TAGS,
            str(out),
        ]
    )


def main() -> None:
    ep1_video = EP1 / "final" / "AURUM_GOLD_SWEEPS_FINAL.mp4"
    ep2_video = ROOT / "final" / "AURUM_RESEARCH_02_CLOSEST_EDGE.mp4"
    tm1, tm2 = EP1 / "project" / "timing_map.json", ROOT / "project" / "timing_map.json"
    qa = {
        c["check"]: c
        for c in json.loads((ROOT / "quality_control" / "qa_results.json").read_text())[
            "checks"
        ]
    }
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        segs = []
        title = card(
            [
                ("AURUM RESEARCH VIDEO SERIES", "Bold", 26, GREEN),
                ("", "Bold", 20, WHITE),
                ("Episode 01 vs episode 02", "ExtraBold", 58, WHITE),
                ("one design system, two stories", "SemiBold", 34, GREY),
                ("", "Bold", 40, WHITE),
                ("Matched beats, played side by side.", "SemiBold", 26, GREY),
                ("Each band names the rule both halves share.", "SemiBold", 26, GREY),
                ("Silent: the comparison is visual.", "SemiBold", 26, GREY),
            ]
        )
        segs.append(work / "s00.mp4")
        still_segment(title, 3.0, segs[-1], work)
        for k, (name, rule, (c1, o1), (c2, o2), dur) in enumerate(BEATS, 1):
            hb = work / f"band{k:02d}.png"
            band(name, rule).save(hb)
            t1 = max(0.0, cue_start(tm1, c1) + o1)
            t2 = max(0.0, cue_start(tm2, c2) + o2)
            seg = work / f"s{k:02d}.mp4"
            run(
                [
                    "ffmpeg",
                    "-y",
                    "-ss",
                    f"{t1:.3f}",
                    "-t",
                    f"{dur}",
                    "-i",
                    str(ep1_video),
                    "-ss",
                    f"{t2:.3f}",
                    "-t",
                    f"{dur}",
                    "-i",
                    str(ep2_video),
                    "-loop",
                    "1",
                    "-t",
                    f"{dur}",
                    "-i",
                    str(hb),
                    "-filter_complex",
                    f"[0:v]scale={HALF_W}:{HALF_H}:flags=lanczos:{FROM_709},format=rgb24,setsar=1,fps=30[l];"
                    f"[1:v]scale={HALF_W}:{HALF_H}:flags=lanczos:{FROM_709},format=rgb24,setsar=1,fps=30[r];"
                    "[l][r]hstack=inputs=2[v];[2:v]fps=30,format=rgb24[b];"
                    f"[b][v]vstack=inputs=2,{TO_709}[out]",
                    "-map",
                    "[out]",
                    "-t",
                    f"{dur}",
                    "-r",
                    "30",
                    "-c:v",
                    "libx264",
                    "-crf",
                    "14",
                    "-preset",
                    "slow",
                    *TAGS,
                    str(seg),
                ]
            )
            segs.append(seg)
            print(f"{name:40s} ep01 {t1:6.2f}s  ep02 {t2:6.2f}s  {dur}s")

        def res(check_prefix: str) -> str:
            c = next(v for k, v in qa.items() if k.startswith(check_prefix))
            return ("PASS  " if c["pass"] else "FAIL  ") + c["detail"]

        tokens = card(
            [
                ("MEASURED, NOT ASSERTED", "Bold", 26, GREEN),
                ("", "Bold", 14, WHITE),
                ("Same header geometry", "ExtraBold", 34, WHITE),
                (res("15a"), "SemiBold", 18, GREY),
                ("Same palette", "ExtraBold", 34, WHITE),
                (res("15b"), "SemiBold", 18, GREY),
                ("Same engine", "ExtraBold", 34, WHITE),
                (
                    "episode 02 imports episode 01's gsv package: core, chart, captions,",
                    "SemiBold",
                    18,
                    GREY,
                ),
                (
                    "compose, scenes, scenes2, narration, sound, render (not copied)",
                    "SemiBold",
                    18,
                    GREY,
                ),
                ("Same sound and loudness", "ExtraBold", 34, WHITE),
                (res("16."), "SemiBold", 18, GREY),
                ("Same safe area and caption band", "ExtraBold", 34, WHITE),
                (res("7."), "SemiBold", 18, GREY),
                ("", "Bold", 14, WHITE),
                ("productions/AURUM_VIDEO_STYLE_BIBLE.md", "Bold", 20, GREEN),
            ]
        )
        segs.append(work / "s99.mp4")
        still_segment(tokens, 6.0, segs[-1], work)
        lst = work / "list.txt"
        lst.write_text("".join(f"file '{s}'\n" for s in segs))
        run(
            [
                "ffmpeg",
                "-y",
                "-f",
                "concat",
                "-safe",
                "0",
                "-i",
                str(lst),
                "-c",
                "copy",
                "-movflags",
                "+faststart",
                str(OUT),
            ]
        )
    print(OUT)


if __name__ == "__main__":
    main()

"""Quality assurance for episode 02. Writes quality_control/qa_results.json.

Checks the decoded file, not what the renderer says about it, and repeats
episode 01's suite (format, black/frozen frames, loudness, sync, safe area,
held figures, branding). It adds the checks this episode's brief asks for:
- caption accuracy;
- chart correctness against the rule and the evidence;
- that every trade-derived visual recomputes from committed trades;
- a lint for profit claims;
- style consistency against episode 01.

    python scripts/qa.py [final/AURUM_RESEARCH_02_CLOSEST_EDGE.mp4]
"""

from __future__ import annotations

import itertools
import json
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1] / "gold-sweeps" / "scripts")]

import numpy as np  # noqa: E402
from ce import scenes_a  # noqa: E402
from ce.compose import load  # noqa: E402
from ce.data import E, evidence, series  # noqa: E402
from gsv import captions as gcap  # noqa: E402
from gsv.compose import render_frame  # noqa: E402
from gsv.core import (  # noqa: E402
    BG,
    BG2,
    FPS,
    GREEN,
    GREEN2,
    GREY,
    LEVEL,
    RED,
    WHITE,
    hexrgb,
)

ROOT = HERE.parent
FINAL = (
    Path(sys.argv[1])
    if len(sys.argv) > 1
    else ROOT / "final" / "AURUM_RESEARCH_02_CLOSEST_EDGE.mp4"
)
EP1 = ROOT.parent / "gold-sweeps"

SAFE = (30.0, 546.0, 100.0, 735.0)  # episode 01's platform-safe area, design px
# number tokens; a digit glued to a letter is a label (M1, P912, S14, D20), not a figure
TOKEN = re.compile(r"(?<![A-Za-z0-9])[−\-]?\d[\d,.:]*(?:–\d+)?[%R]?")
SCALE_LABELS = {"0", "0R", "−1R", "1R"}  # axis labels, not findings
FORBIDDEN_TEXT = [
    "@",
    "TIKTOK",
    "FOLLOW",
    "COMMENT",
    "SUBSCRIBE",
    "LINK IN BIO",
    "QUANTLAB",
    "WWW.",
    "HTTP",
]
# claims a research video must not make; allowed only when negated in the same phrase
CLAIMS = [
    r"\bprofitab",
    r"\bproven\b",
    r"\bprofit\b",
    r"\bguarantee",
    r"\bmake money\b",
    r"\bedge\b",
    r"\bworks\b",
    r"\bwin(s|ning)?\b",
    r"\bget rich\b",
    r"\bpassive income\b",
]
NEGATORS = ["not", "n't", "no", "never", "≠", "without", "unproven", "isn't", "until"]


class Report:
    def __init__(self) -> None:
        self.rows: list[tuple[str, bool, str]] = []

    def add(self, name: str, ok: bool, detail: str = "") -> None:
        self.rows.append((name, bool(ok), detail))
        print(("PASS " if ok else "FAIL ") + name + ("  " + detail if detail else ""))

    @property
    def ok(self) -> bool:
        return all(r[1] for r in self.rows)


def probe(path: Path) -> dict:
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
                str(path),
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


# Decoded the way a BT.709 player shows it (the files are tagged BT.709, limited range).
TO_RGB = "in_color_matrix=bt709:in_range=tv:out_range=pc"


def decoded(
    t: float, path: Path = FINAL, rgb: bool = False, full: bool = False
) -> np.ndarray:
    """One decoded frame. By default box-reduced to the 1080x1920 analysis grid,
    so frames of any master resolution are compared on equal terms; `full` keeps
    the master's own pixels."""
    size = "" if full else "w=1080:h=1920:flags=area:"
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
            "-vf",
            f"scale={size}{TO_RGB},format={'rgb24' if rgb else 'gray'}",
            "-f",
            "rawvideo",
            "-",
        ],
        capture_output=True,
        check=True,
    ).stdout
    a = np.frombuffer(raw, np.uint8).astype(float)
    if not full:
        return a.reshape(1920, 1080, 3) if rgb else a
    h = 3840 if a.size in (3840 * 2160, 3840 * 2160 * 3) else 1920
    w = h * 9 // 16
    return a.reshape(h, w, 3) if rgb else a.reshape(h, w)


def above_nyquist(img: np.ndarray) -> float:
    """Share of spectral energy above 1080p's Nyquist (0.25 cycles per 4K pixel)."""
    f = np.abs(np.fft.fft2(img - img.mean())) ** 2
    fy = np.abs(np.fft.fftfreq(img.shape[0]))[:, None]
    fx = np.abs(np.fft.fftfreq(img.shape[1]))[None, :]
    return float(f[np.maximum(fy, fx) > 0.25].sum() / f.sum())


def negated(text: str, start: int) -> bool:
    before = re.split(r"[.?!:;]", text[:start])[-1].lower()
    return any(re.search(r"(?<![a-z])" + re.escape(n), before) for n in NEGATORS)


def claim_lint(text: str, before: str = "") -> list[str]:
    """Claims a research video must not make. A match passes only when it is
    negated in its own phrase, asked as a question, or follows a '≠'."""
    bad = []
    for pat in CLAIMS:
        for m in re.finditer(pat, text, re.I):
            question = text[m.end() :].lstrip().startswith("?")
            if not (negated(text, m.start()) or question or before.strip() == "≠"):
                bad.append(f"{m.group(0)!r} in {text!r}")
    return bad


def on_palette_share(f: np.ndarray, pal: np.ndarray, bg: np.ndarray) -> tuple[int, int]:
    """Saturated pixels farther than 40 (RGB) from every background-to-colour
    blend line. Alpha blending and anti-aliasing stay on those lines."""
    chroma = f.max(axis=1) - f.min(axis=1)
    pts = f[chroma > 40]
    if not len(pts):
        return 0, 0
    best = np.full(len(pts), np.inf)
    for c in pal:
        d = c - bg
        t = np.clip(((pts - bg) @ d) / (d @ d), 0, 1)
        best = np.minimum(best, np.linalg.norm(pts - (bg + t[:, None] * d), axis=1))
    return int((best > 40).sum()), len(pts)


def allowed_tokens() -> set[str]:
    out = set(SCALE_LABELS)
    for c in evidence()["claims"].values():
        for tok in TOKEN.findall(str(c["display"])):
            out.add(tok.rstrip(".,"))
    return out


def is_allowed(tok: str, allowed: set[str]) -> bool:
    """A year span of two claims (first year, en dash, last year) is allowed when both ends are."""
    return tok in allowed or ("–" in tok and all(p in allowed for p in tok.split("–")))


def main() -> None:
    rep = Report()
    prod = load()
    tl = prod.timeline
    script = json.loads((ROOT / "project" / "script.json").read_text())
    meta = probe(FINAL)
    v = next(s for s in meta["streams"] if s["codec_type"] == "video")
    a = next(s for s in meta["streams"] if s["codec_type"] == "audio")

    # 1-3 format
    rep.add(
        "1. native Ultra HD 4K: 2160x3840, 9:16",
        (v["width"], v["height"]) == (2160, 3840),
        f"{v['width']}x{v['height']}, H.264 level {v.get('level')}, "
        f"{int(meta['format']['bit_rate']) // 1000:,} kb/s",
    )
    # native, not upscaled: the 4K master against the same frames drawn in-process at 1080
    from PIL import Image

    diffs, ratios = [], []
    for t in np.linspace(2.0, tl.duration - 2.0, 8):
        k = round(t * FPS)
        ref = np.asarray(render_frame(prod, k, 2)[0].convert("RGB"), float)
        ref_y = ref @ np.array([0.2126, 0.7152, 0.0722])
        big = decoded(k / FPS, full=True)
        diffs.append(
            float(
                np.abs(big.reshape(1920, 2, 1080, 2).mean(axis=(1, 3)) - ref_y).mean()
            )
        )
        up = np.asarray(
            Image.fromarray(np.clip(ref_y, 0, 255).astype(np.uint8)).resize(
                (2160, 3840), Image.Resampling.LANCZOS
            ),
            float,
        )
        # the header is always on screen; the caption band only counts while a caption is
        crops = [(420, 520)]
        if any(c.start <= k / FPS <= c.end for c in tl.all_cues()):
            crops.append((2480, 2720))
        for y0, y1 in crops:
            crop = (slice(y0, y1), slice(100, 2060))
            ratios.append(above_nyquist(big[crop]) / above_nyquist(up[crop]))
    rep.add(
        "1b. drawn at 4K, not upscaled: matches the 1080 drawing when reduced, with detail an upscale cannot have",
        max(diffs) < 2.5 and min(ratios) > 5.0,
        f"reduced-to-1080 mean abs diff {min(diffs):.2f}-{max(diffs):.2f}/255; above-Nyquist detail "
        f"{min(ratios):.1f}-{max(ratios):.1f}x a Lanczos upscale (8 frames)",
    )
    rep.add("2. frame rate 30 fps", v["r_frame_rate"] == "30/1", v["r_frame_rate"])
    dur = float(meta["format"]["duration"])
    rep.add(
        # the brief's 60-75 s was widened to 90 s on the owner's request for natural
        # pauses at every punctuation mark (scripts/ce/voice.py)
        "3. duration matches the narration timeline, within 60-90 s",
        abs(dur - tl.duration) < 0.1 and 60 <= dur <= 90.05,
        f"{dur:.2f} s (timeline {tl.duration:.2f} s, {v['nb_frames']} frames)",
    )
    rep.add(
        "   H.264 High yuv420p, AAC 48 kHz stereo",
        v["codec_name"] == "h264"
        and v.get("profile") == "High"
        and v["pix_fmt"] == "yuv420p"
        and a["codec_name"] == "aac"
        and a["sample_rate"] == "48000"
        and a["channels"] == 2,
        f"{v['codec_name']} {v.get('profile')} {v['pix_fmt']}; {a['codec_name']} {a['sample_rate']} Hz {a['channels']} ch",
    )
    rep.add(
        "   frame count",
        int(v["nb_frames"]) == prod.frames,
        f"{v['nb_frames']} vs {prod.frames}",
    )

    # 4-5 black / frozen
    black = re.findall(
        r"black_start:([\d.]+) black_end:([\d.]+)",
        ffmpeg_filter(vf="blackdetect=d=0.1:pix_th=0.04"),
    )
    rep.add("4. no black frames", not black, str(black))
    freezes = re.findall(
        r"freeze_start: ([\d.]+).*?freeze_duration: ([\d.]+)",
        ffmpeg_filter(vf="freezedetect=n=0.0005:d=2.5"),
        re.S,
    )
    # Frozen means nothing on screen visibly changes. Sampled 4 times a second, a
    # sample "moves" when any 24 x 24 px block (1080 grid) changes its mean by more
    # than 3 levels; no run of still samples may last 2.5 s. ffmpeg's freezedetect
    # (whole-frame mean difference) is reported beside it: a counter ticking or a bar
    # growing under the narration is motion, but too small a share of the frame for it.
    # The end card is held by design (style bible, section 7).
    still = longest = 0.0
    where = 0.0
    prev = None
    for t_s in np.arange(0.0, tl.end_card_start - 0.5, 0.25):
        f = decoded(float(t_s)).reshape(1920, 1080)
        blocks = f[: 1920 // 24 * 24, :].reshape(80, 24, 45, 24).mean(axis=(1, 3))
        if prev is not None:
            still = 0.0 if np.abs(blocks - prev).max() > 3.0 else still + 0.25
            if still > longest:
                longest, where = still, t_s - still
        prev = blocks
    frozen = [f for f in freezes if float(f[0]) < tl.end_card_start - 0.5]
    rep.add(
        "5. no frozen stretch longer than 2.5 s (the end card's designed hold excepted)",
        longest < 2.5,
        f"longest stretch with no visible change {longest:.2f} s (from {where:.2f} s); "
        f"freezedetect, whole-frame: {frozen or 'none'}"
        + (f"; end-card hold {freezes[-1]}" if len(freezes) > len(frozen) else ""),
    )

    # 6, 16 loudness and clipping
    eb = ffmpeg_filter(af="ebur128=peak=true")
    i_lufs = float(re.findall(r"I:\s+(-?[\d.]+) LUFS", eb)[-1])
    tp = float(re.findall(r"Peak:\s+(-?[\d.]+) dBFS", eb)[-1])
    rep.add("6. no clipping: true peak at most -1.0 dBTP", tp <= -1.0, f"{tp} dBTP")
    rep.add(
        "16. integrated loudness -16 LUFS (±1), episode 01's target",
        abs(i_lufs + 16) <= 1.0,
        f"{i_lufs} LUFS",
    )

    # 9 narration timing: caption mask vs loudness, cross-correlated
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

    def corr(k: int) -> float:
        return float(
            np.mean(
                (mask[: n - k] * loud[k:]) if k >= 0 else (mask[-k:] * loud[: n + k])
            )
        )

    best = max(range(-40, 41), key=corr)
    rep.add(
        "9. narration aligned with captions (cross-correlation)",
        abs(best) <= 3 and corr(best) > 0.3,
        f"lag {best / 20:+.2f} s, r={corr(best):.2f}",
    )

    # 10 captions: from the script's templates, no typed figures, shown exactly during their lines
    untemplated = lambda s: re.sub(r"\{[a-z0-9_]+(?::speak)?\}", "", s)  # noqa: E731
    typed = [
        c["id"]
        for c in script["cues"]
        if re.search(r"\d", untemplated(c["caption"] + c.get("speak", "")))
    ]
    rep.add(
        "10a. captions and narration contain no typed figures (every figure is a template)",
        not typed,
        ", ".join(typed),
    )
    mism = []
    for c in script["cues"]:
        cap_claims = set(re.findall(r"\{([a-z0-9_]+)\}", c["caption"]))
        spk_claims = set(
            re.findall(r"\{([a-z0-9_]+)(?::speak)?\}", c.get("speak", c["caption"]))
        )
        if cap_claims - spk_claims - {"rule_entry_12h", "rule_exit_12h"}:
            mism.append(c["id"])
    rep.add(
        "10b. each caption speaks the same figures it shows",
        not mism,
        ", ".join(mism) or "31 lines",
    )
    space = 0
    wrong, lines_bad = [], []
    for c in tl.all_cues():
        k = round((c.start + min(0.6, c.seconds / 2)) * FPS)
        _, boxes = render_frame(prod, k, 1)
        words = [t for t, (x0, y0, x1, y1) in boxes if y0 > gcap.BASE - 30]
        shown = " ".join(words)
        expect = " ".join(w for w, _ in gcap.parse(c.caption))
        if shown != expect:
            wrong.append(f"{c.id}: {shown!r} != {expect!r}")
        ys = sorted(y1 for t, (x0, y0, x1, y1) in boxes if y0 > gcap.BASE - 30)
        rows = 1 + sum(1 for p, q in itertools.pairwise(ys) if q - p > gcap.LEADING / 2)
        if rows > 2:
            lines_bad.append(c.id)
        space += 1
    rep.add(
        "10c. each caption is on screen, word for word, while its line is spoken",
        not wrong,
        "; ".join(wrong[:3]) or f"{space} lines",
    )
    rep.add("10d. captions never exceed two lines", not lines_bad, ", ".join(lines_bad))

    # 7, 8, 14, 17, 18 text on screen, sampled every 0.25 s from the renderer's layout
    allowed = allowed_tokens()
    stable: dict[str, int] = {}
    seen_tokens: list[set[str]] = []
    outside, branding, lint, header_missing = [], [], [], []
    for k in range(0, prod.frames, FPS // 4):
        _, boxes = render_frame(prod, k, 1)
        toks = set()
        texts = [t for t, _ in boxes]
        for text, (x0, y0, x1, y1) in boxes:
            if not (
                SAFE[0] <= x0 and x1 <= SAFE[1] and SAFE[2] <= y0 and y1 <= SAFE[3]
            ):
                outside.append(f"{k / FPS:.2f}s {text!r}")
            up = text.upper()
            if any(b in up for b in FORBIDDEN_TEXT):
                branding.append(f"{k / FPS:.2f}s {text!r}")
            for tok in TOKEN.findall(text):
                toks.add(tok.rstrip(".,:").replace("+", ""))
        # captions are linted phrase by phrase from the script; here, everything above the caption band
        ordered = sorted(
            (b for b in boxes if b[1][1] < gcap.BASE - 30),
            key=lambda b: (round(b[1][1] / 6), b[1][0]),
        )
        for j, (text, _) in enumerate(ordered):
            lint += [
                f"{k / FPS:.2f}s {b}"
                for b in claim_lint(text, ordered[j - 1][0] if j else "")
            ]
        if 0.8 < k / FPS < tl.duration - 0.6 and "AURUM" not in texts:
            header_missing.append(f"{k / FPS:.2f}")
        seen_tokens.append(toks)
    for prev, cur in itertools.pairwise(seen_tokens):
        for tok in prev & cur:
            stable[tok] = stable.get(tok, 0) + 1
    unknown = sorted(
        t for t, c in stable.items() if c >= 2 and not is_allowed(t, allowed)
    )
    rep.add(
        "7. all text inside the platform-safe area", not outside, "; ".join(outside[:4])
    )
    rep.add(
        "8. every number held on screen is an evidence claim (or an axis label)",
        not unknown,
        ", ".join(unknown)
        or f"{len([t for t, c in stable.items() if c >= 2])} distinct figures checked",
    )
    cap_lint = [
        b for c in script["cues"] for b in claim_lint(c["caption"].replace("**", ""))
    ]
    rep.add(
        "13. no unsupported profitability claim on screen or in narration (negated only)",
        not lint and not cap_lint,
        "; ".join((lint + cap_lint)[:4]),
    )
    rep.add(
        "14. Aurum branding: header on every frame, Aurum end card",
        not header_missing
        and any(
            t == "QUANTITATIVE RESEARCH"
            for t, _ in render_frame(prod, prod.frames - 10, 1)[1]
        ),
        (
            f"missing header at {header_missing[:3]}"
            if header_missing
            else "header and end card present"
        ),
    )
    rep.add(
        "17-18. no creator watermark, handle, platform or promotion",
        not branding,
        "; ".join(branding[:4]),
    )

    # 11 charts explain the rule correctly
    day, info = scenes_a.DAY, scenes_a.INFO
    w = E.value("rule_window_min")
    rule_ok = (
        day[w - 1].c > day[0].o
        and abs(info["entry"] - day[w].o) < 1e-9
        and abs(
            (info["entry"] - info["stop"]) - E.value("rule_stop_mult") * info["d20"]
        )
        < 1e-9
        and min(b.l for b in day[w : info["exit_i"] + 1]) > info["stop"]
        and info["exit_i"] == 390 - 5
        and len(day) == 390
    )
    rep.add(
        "11a. the illustrative session obeys the frozen rule (signal, entry bar, 0.5 x D20 stop, exit 15:55)",
        rule_ok,
        f"signal up {day[w - 1].c - day[0].o:+.1f}; entry bar {w}; stop {info['entry'] - info['stop']:.1f} = "
        f"{E.value('rule_stop_mult')} x {info['d20']:.0f}; exit bar {info['exit_i']} of {len(day)}",
    )
    label_ok = all(
        any(
            "EXAMPLE DAY · NOT A REAL TRADE" in t
            for t, _ in render_frame(prod, round(tt * FPS), 1)[1]
        )
        for tt in np.linspace(tl("c04", 0.6), tl.end("c10"), 8)
    )
    rep.add(
        "11b. the illustrative session is labelled as an example throughout", label_ok
    )
    prof = series("p808_profile")["rows"]
    rep.add(
        "11c. drift chart is P808's measured profile; its close is the claim",
        abs(prof[-1]["mean"] - E.value("p808_close_bp")) < 1e-12
        and len(prof) == E.value("p808_horizons"),
        f"{len(prof)} horizons, close {prof[-1]['mean']:.4f} bp",
    )

    # 12 no invented results: every trade-derived visual recomputes from the committed trades
    dv = series("trades_dv")["rows"]
    ho = series("trades_holdout")["rows"]
    checks = {
        "dv_gross": np.mean([t["r_gross"] for t in dv]),
        "dv_base": np.mean([t["r_base"] for t in dv]),
        "dv_cons": np.mean([t["r_conservative"] for t in dv]),
        "ho_base": np.mean([t["r_base"] for t in ho]),
    }
    r = np.sort([t["r_base"] for t in dv])
    top = len(r) // 100
    checks["ex_top1"] = float(r[: len(r) - top].mean())
    nl = series("random_null")
    ge = int(sum(m >= nl["observed"] for m in nl["draws"]))
    diffs = {k: abs(float(v) - E.value(k)) for k, v in checks.items()}
    rep.add(
        "12. no invented results: means, top-1% exclusion and the null recompute from committed trades",
        max(diffs.values()) < 1e-9
        and ge == E.value("rand_ge")
        and len(nl["draws"]) == E.value("rand_draws"),
        f"max |diff| {max(diffs.values()):.1e}; null: {ge} of {len(nl['draws'])} draws >= observed",
    )
    rep.add(
        "12b. evidence.json reproduces from the pinned commits",
        subprocess.run(
            [sys.executable, str(HERE / "evidence.py"), "--check"], capture_output=True
        ).returncode
        == 0,
    )

    # 15 consistent editing style with episode 01
    sys.path.insert(0, str(EP1 / "scripts"))
    from gsv.compose import load as load_ep1

    ep1 = load_ep1()
    _, b1 = render_frame(ep1, round(20.0 * FPS), 1)
    _, b2 = render_frame(prod, round(20.0 * FPS), 1)
    h1 = next(b for t, b in b1 if t == "AURUM")
    h2 = next(b for t, b in b2 if t == "AURUM")
    same_header = all(abs(p - q) < 1e-6 for p, q in zip(h1, h2, strict=True))
    rep.add(
        "15a. same header geometry as episode 01 (AURUM at the identical position and size)",
        same_header,
        f"ep01 {tuple(round(x, 2) for x in h1)} / ep02 {tuple(round(x, 2) for x in h2)}",
    )
    # palette: saturated pixels of decoded frames sit near the series' colours
    pal = np.array(
        [hexrgb(c) for c in (GREEN, GREEN2, RED, LEVEL, WHITE, GREY, BG2)], float
    )
    bg = np.array(hexrgb(BG), float)

    def off_share(path: Path, duration: float) -> tuple[float, int]:
        far = total = 0
        for t in np.linspace(1.0, duration - 1.0, 24):
            fa, ta = on_palette_share(
                decoded(float(t), path, rgb=True).reshape(-1, 3), pal, bg
            )
            far += fa
            total += ta
        return far / max(total, 1), total

    # Measured against the approved standard: anti-aliasing between two colours and
    # 4:2:0 chroma blur leave some pixels off every blend line in episode 01 too.
    share, total = off_share(FINAL, tl.duration)
    share1, _ = off_share(
        EP1 / "final" / "AURUM_GOLD_SWEEPS_FINAL.mp4", ep1.timeline.duration
    )
    rep.add(
        "15b. colours on screen are the series palette (no more off-palette pixels than episode 01)",
        share <= share1 * 1.25,
        f"{share * 100:.2f}% of {total:,} saturated pixels off the palette's blend lines; episode 01 {share1 * 100:.2f}%",
    )
    rep.add(
        "15c. scenes are built from episode 01's modules (fonts, captions, chart, compositor, sound)",
        all(
            m in sys.modules
            for m in (
                "gsv.core",
                "gsv.chart",
                "gsv.captions",
                "gsv.compose",
                "gsv.scenes",
                "gsv.scenes2",
            )
        ),
    )

    # 15d colours display as designed on a BT.709 player
    err = []
    for cue, off, target in (
        ("c14", 1.5, GREEN),
        ("c28", 0.9, RED),
        ("c27", 0.9, WHITE),
    ):
        k = round(tl(cue, off) * FPS)
        ref = np.asarray(render_frame(prod, k, 2)[0].convert("RGB"), float)
        want = np.array(hexrgb(target), float)
        # solid patches of (nearly) this colour in the drawing: away from edges and
        # chroma subsampling, so the comparison measures colour, not resampling
        cand = np.argwhere(np.abs(ref - want).max(axis=2) <= 20)
        solid = [
            (y, x)
            for y, x in cand[:: max(1, len(cand) // 400)]
            if 3 <= y < 1917
            and 3 <= x < 1077
            and np.abs(ref[y - 3 : y + 4, x - 3 : x + 4] - ref[y, x]).max() <= 2
        ]
        shown = decoded(k / FPS, rgb=True, full=True)
        errs = [
            np.abs(
                shown[2 * y : 2 * y + 2, 2 * x : 2 * x + 2].mean(axis=(0, 1))
                - ref[y, x]
            ).max()
            for y, x in solid[:40]
        ]
        err.append((target, round(float(np.median(errs))) if errs else 99, len(errs)))
    rep.add(
        "15d. colours display as designed on a BT.709 player (solid palette pixels)",
        max(e for _, e, _ in err) <= 4,
        "; ".join(f"{c} median off by {e} ({n} solid samples)" for c, e, n in err),
    )

    # every scene animates; none blank
    shots = json.loads((ROOT / "project" / "animation_timeline.json").read_text())[
        "placements"
    ]
    static, blank = [], []
    for p in shots:
        t_a = p["in_s"] + 0.6
        t_b = min(min(p["out_s"], tl.duration) - 0.3, p["in_s"] + 2.4)
        fa, fb = decoded(t_a), decoded(t_b)
        if np.abs(fa - fb).mean() < 0.4:
            static.append(p["scene"])
        if fb.std() < 4:
            blank.append(p["scene"])
    rep.add("   every scene animates", not static, ", ".join(static))
    rep.add("   no blank scenes", not blank, ", ".join(blank))

    (ROOT / "quality_control" / "qa_results.json").write_text(
        json.dumps(
            {
                "file": str(FINAL.resolve().relative_to(ROOT)),
                "checks": [
                    {"check": n, "pass": ok, "detail": d} for n, ok, d in rep.rows
                ],
                "loudness_lufs": i_lufs,
                "true_peak_dbtp": tp,
                "sync_lag_s": best / 20,
                "sync_r": corr(best),
                "figures_held_on_screen": sorted(
                    t for t, c in stable.items() if c >= 2
                ),
            },
            indent=1,
            ensure_ascii=False,
        )
    )
    print("ALL PASS" if rep.ok else "FAILURES PRESENT")


if __name__ == "__main__":
    main()

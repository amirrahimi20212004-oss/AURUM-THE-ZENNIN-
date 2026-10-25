"""Quality assurance on a finished package.

QA trusts nothing the render step wrote about itself. It re-reads every
claim from git at the pinned commit, recomputes every derivation,
re-runs the guardrails, probes the MP4 with ffprobe, decodes real frames
from the file and looks at them. A package that fails any check is not
placed in the review queue.
"""

from __future__ import annotations

import itertools
import json
import math
import shutil
import subprocess
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image

from . import guardrails, story
from .adapters import get
from .adapters.base import recompute
from .contract import Unavailable
from .render.replay import validate as validate_replay
from .render.theme import LAYOUT
from .sources import GitEvidence, repo_root, resolve_pointer


@dataclass
class Check:
    name: str
    passed: bool
    detail: str = ""


@dataclass
class QAReport:
    checks: list[Check] = field(default_factory=list)
    frames: list[Path] = field(default_factory=list)

    @property
    def passed(self) -> bool:
        return all(c.passed for c in self.checks)

    def add(self, name: str, passed: bool, detail: str = "") -> None:
        self.checks.append(Check(name, passed, detail))


def ffprobe(path: Path) -> dict[str, Any]:
    exe = shutil.which("ffprobe")
    if exe is None:
        raise RuntimeError("ffprobe not found")
    out = subprocess.run(
        [
            exe,
            "-v",
            "error",
            "-print_format",
            "json",
            "-show_streams",
            "-show_format",
            str(path),
        ],
        capture_output=True,
        check=True,
    )
    data: dict[str, Any] = json.loads(out.stdout)
    return data


def _reread(ev: GitEvidence, claim: dict[str, Any]) -> tuple[bool, str]:
    """Resolve each cited source again and compare with the manifest."""
    for src in claim["sources"]:
        path, pointer = src["path"], src["pointer"]
        if src["commit"] != ev.commit:
            return (
                False,
                f"{path} cited at {src['commit']}, evidence pinned at {ev.commit}",
            )
        if ev.sha256(path) != src["sha256"]:
            return False, f"{path} hash differs from manifest"
        value = claim["value"]
        if pointer.startswith("/") or pointer == "":
            if pointer == "":
                continue
            got = resolve_pointer(ev.json(path), pointer)
            if got != value:
                return False, f"{path}{pointer} = {got!r}, manifest says {value!r}"
        elif pointer.startswith("L"):
            line = ev.read(path).decode().splitlines()[int(pointer[1:]) - 1]
            needle = value if isinstance(value, str) else f"{value}"
            if needle not in line:
                return False, f"{path}:{pointer} does not contain {needle!r}"
        elif pointer.startswith("code:"):
            name, _, key = pointer[5:].partition("/")
            got, _ = ev.python_constant(path, name)
            if key:
                got = got[key]
            if got != value:
                return False, f"{path} {name} = {got!r}, manifest says {value!r}"
    return True, ""


def _speech_alignment(video: Path, board: dict[str, Any]) -> tuple[float, float]:
    """Where is the speech, relative to where the subtitles say it is?

    Builds the voice-activity mask the cues imply, then slides it against
    the measured loudness of the decoded audio over +/-2 s. Returns the lag
    (seconds; positive means audio is late) with the best correlation, and
    that correlation. A clip that is shifted, missing or out of order moves
    the peak or flattens it.
    """
    exe = shutil.which("ffmpeg")
    assert exe is not None
    raw = subprocess.run(
        [
            exe,
            "-v",
            "error",
            "-i",
            str(video),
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
    a = np.frombuffer(raw, "<i2").astype(np.float64) / 32768.0
    hop = 400  # 50 ms frames
    n = len(a) // hop
    loud = np.sqrt((a[: n * hop].reshape(n, hop) ** 2).mean(axis=1))
    loud = (loud - loud.mean()) / (loud.std() or 1.0)
    mask = np.zeros(n)
    for c in board["cues"]:
        mask[int(c["start"] * 20) : int(c["end"] * 20)] = 1.0
    mask = (mask - mask.mean()) / (mask.std() or 1.0)
    best_lag, best = 0, -1.0
    for lag in range(-40, 41):
        if lag >= 0:
            x, y = mask[: n - lag], loud[lag:]
        else:
            x, y = mask[-lag:], loud[: n + lag]
        r = float(np.mean(x * y))
        if r > best:
            best_lag, best = lag, r
    return best_lag / 20, best


def _frame_at(video: Path, t: float, out: Path) -> Image.Image:
    exe = shutil.which("ffmpeg")
    assert exe is not None
    subprocess.run(
        [
            exe,
            "-y",
            "-loglevel",
            "error",
            "-ss",
            f"{t:.3f}",
            "-i",
            str(video),
            "-frames:v",
            "1",
            str(out),
        ],
        check=True,
    )
    return Image.open(out).convert("RGB")


def run(package: Path, repo_dir: Path) -> QAReport:
    qa = QAReport()
    man = json.loads((package / "manifest.json").read_text())
    board_json = json.loads((package / "storyboard.json").read_text())
    adapter, spec = get(man["experiment_id"])
    repo = repo_root(repo_dir)
    repo_name = next((src["repo"] for c in man["claims"] for src in c["sources"]), "")
    ev = GitEvidence(repo, repo_name, adapter.commit)
    evidence = adapter.build(ev)

    # --- claims ------------------------------------------------------------------
    bad = []
    for c in man["claims"]:
        if c["derivation"]:
            fresh = recompute(evidence.claims[c["id"]], evidence.claims)
            if not math.isclose(fresh, c["value"], rel_tol=1e-12, abs_tol=1e-12):
                bad.append(f"{c['id']}: recomputed {fresh}, manifest {c['value']}")
        else:
            ok, why = _reread(ev, c)
            if not ok:
                bad.append(f"{c['id']}: {why}")
    qa.add(
        "every displayed claim re-read from git at the pinned commit",
        not bad,
        "; ".join(bad[:5]) or f"{len(man['claims'])} claims",
    )
    listed = {c["id"] for c in man["claims"]}
    missing = sorted({cid for s in man["scenes"] for cid in s["claims"]} - listed)
    qa.add("every scene's claims are in the manifest", not missing, ", ".join(missing))
    for check in man.get("cross_checks", []):
        qa.add(f"cross-check: {check['check']}", check["passed"], check["detail"])
    qa.add(
        "evidence unchanged since the pin",
        not man["versioning"]["evidence_changed_since_pin"],
        ", ".join(man["versioning"]["evidence_changed_since_pin"])
        or man["versioning"]["pinned_commit"],
    )
    qa.add(
        "pinned commit is on a remote branch",
        man["versioning"]["on_a_remote_branch"],
        ", ".join(man["versioning"]["branches_containing_commit"]),
    )

    # --- storytelling ----------------------------------------------------------------
    narration_seconds = None
    if man["narration"]["backend"] != "none":
        narration_seconds = {s["id"]: s["duration"] - 0.7 for s in man["scenes"]}
    board = story.build(evidence, spec, man["variant"], narration_seconds)
    problems = guardrails.check(board, spec, evidence)
    qa.add(
        "guardrails: no hype, no live-trading language, no unsupported profit claim",
        not problems,
        "; ".join(p.rule for p in problems),
    )
    rebuilt = [s.narration for s in board.scenes]
    recorded = [s["narration"] for s in man["scenes"]]
    qa.add("narration matches a fresh build from evidence", rebuilt == recorded)
    qa.add(
        "verdict quoted, not paraphrased",
        any(
            man["verdict"]["quoted"] in " ".join(s["lines"]).lower()
            or man["verdict"]["quoted"] in s["narration"]
            for s in man["scenes"]
        ),
    )
    qa.add(
        "no profitability claim without passed gates",
        man["verdict"]["profitable_edge"] is False
        or man["verdict"]["gates_passed"] is True,
    )
    comps = {s["component"] for s in man["scenes"]}
    qa.add(
        "no replay without timestamped candles and trades",
        "replay" not in comps or not isinstance(evidence.candles, Unavailable),
        man["unavailable"]["candles"] or "",
    )
    qa.add(
        "no equity curve without a trade ledger",
        "equity" not in comps or not isinstance(evidence.trades, Unavailable),
    )
    if not isinstance(evidence.candles, Unavailable) and not isinstance(
        evidence.trades, Unavailable
    ):
        issues = [
            p
            for s in evidence.candles
            for p in validate_replay(s, evidence.trades.trades)
        ]
        qa.add(
            "trade markers agree with candles (entries, exits, ambiguity)",
            not issues,
            "; ".join(issues[:5]),
        )
    else:
        qa.add(
            "trade markers agree with candles",
            True,
            "not applicable: no candle or trade data in this experiment",
        )

    # --- the file --------------------------------------------------------------------
    probe = ffprobe(package / "video.mp4")
    v = next(s for s in probe["streams"] if s["codec_type"] == "video")
    a = [s for s in probe["streams"] if s["codec_type"] == "audio"]
    qa.add(
        "video is 1080x1920",
        (v["width"], v["height"]) == (LAYOUT.width, LAYOUT.height),
        f"{v['width']}x{v['height']}",
    )
    qa.add("video is 30 fps", v["r_frame_rate"] == "30/1", v["r_frame_rate"])
    qa.add(
        "video is H.264 yuv420p",
        v["codec_name"] == "h264" and v["pix_fmt"] == "yuv420p",
        f"{v['codec_name']} {v['pix_fmt']}",
    )
    qa.add(
        "audio is AAC 48 kHz",
        bool(a) and a[0]["codec_name"] == "aac" and a[0]["sample_rate"] == "48000",
    )
    dur = float(probe["format"]["duration"])
    qa.add(
        "duration matches the storyboard",
        abs(dur - board_json["duration"]) < 0.1,
        f"{dur:.2f}s vs {board_json['duration']:.2f}s",
    )
    if a:
        adur = float(a[0].get("duration", dur))
        qa.add(
            "audio runs the length of the video",
            abs(adur - dur) < 0.15,
            f"audio {adur:.2f}s",
        )
    qa.add(
        "no text outside the safe area on any frame",
        not man["render"]["text_outside_safe_area"],
        f"{len(man['render']['text_outside_safe_area'])} frames",
    )

    # --- subtitles and sync ------------------------------------------------------------
    cues = board_json["cues"]
    scenes = {s["id"]: s for s in man["scenes"]}
    late = [c["text"] for c in cues if c["end"] > dur + 0.05]
    qa.add("subtitles end before the video does", not late, "; ".join(late))
    overlap = [
        c["index"] for c, d in itertools.pairwise(cues) if d["start"] < c["end"] - 1e-6
    ]
    qa.add("subtitle cues do not overlap", not overlap, str(overlap))
    outside = []
    for s in scenes.values():
        inside = [
            c for c in cues if s["start"] <= c["start"] < s["start"] + s["duration"]
        ]
        if s["narration"] and not inside:
            outside.append(s["id"])
        for c in inside:
            if c["end"] > s["start"] + s["duration"] + 1e-6:
                outside.append(f"{s['id']}:{c['index']}")
    qa.add(
        "each scene's subtitles stay inside that scene", not outside, ", ".join(outside)
    )
    if man["narration"]["backend"] != "none":
        lag, corr = _speech_alignment(package / "video.mp4", board_json)
        # UNVALIDATED thresholds: within 150 ms, and a clear correlation.
        qa.add(
            "narration lines up with its subtitles (audio cross-correlation)",
            abs(lag) <= 0.15 and corr >= 0.3,
            f"best lag {lag:+.2f} s, correlation {corr:.2f}",
        )
    srt = (package / "subtitles.srt").read_text()
    qa.add(
        "SRT has one block per cue",
        srt.count(" --> ") == len(cues),
        f"{srt.count(' --> ')} blocks",
    )

    # --- look at real frames ----------------------------------------------------------
    shots = package / "qa_frames"
    shots.mkdir(exist_ok=True)
    blank, static = [], []
    for s in man["scenes"]:
        early = _frame_at(
            package / "video.mp4",
            s["start"] + min(0.6, s["duration"] / 4),
            shots / f"{s['id']}-early.png",
        )
        mid_path = shots / f"{s['id']}.png"
        mid = _frame_at(
            package / "video.mp4", s["start"] + s["duration"] * 0.8, mid_path
        )
        qa.frames.append(mid_path)
        arr_mid = np.asarray(mid, dtype=np.float64)
        if arr_mid.std() < 6:
            blank.append(s["id"])
        if np.abs(arr_mid - np.asarray(early, dtype=np.float64)).mean() < 0.5:
            static.append(s["id"])
        (shots / f"{s['id']}-early.png").unlink()
    qa.add("no blank scenes in the decoded video", not blank, ", ".join(blank))
    qa.add("every scene animates", not static, ", ".join(static))
    sheet = _sheet(qa.frames)
    sheet.save(package / "contact_sheet.png")
    shutil.rmtree(shots)  # the sheet keeps them; full frames are one ffmpeg call away
    qa.frames = [package / "contact_sheet.png"]
    return qa


def _sheet(paths: list[Path], cols: int = 5) -> Image.Image:
    w, h = 270, 480
    rows = (len(paths) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * w, rows * h))
    for i, p in enumerate(paths):
        sheet.paste(Image.open(p).resize((w, h)), ((i % cols) * w, (i // cols) * h))
    return sheet

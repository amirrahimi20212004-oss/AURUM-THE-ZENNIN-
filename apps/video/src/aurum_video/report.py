"""The rendering report: what was made, from what, and what it cannot show."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .qa import QAReport

LIMITATIONS_ALWAYS = [
    "Narration, when present, is a local text-to-speech voice. It reads the same resolved text as the "
    "subtitles; it is not a human performance.",
    "Scene selection weights (`STRENGTH_WEIGHT`) and finding `surprise` scores are design choices, "
    "UNVALIDATED, recorded in the manifest so a reviewer can disagree with them.",
    "Axis tick labels and structural labels are drawn by components and are scales, not claims; every "
    "measured value on screen is a claim.",
    "The review queue is the only route out. Nothing in this engine publishes.",
]


def _fmt_claim(c: dict[str, Any]) -> str:
    src = c["derivation"] or (c["sources"][0]["uri"] if c["sources"] else "")
    return f"| `{c['id']}` | {c['label']} | `{c['value']}` {c['unit']} | {c['kind']} | `{src}` |"


def write(package: Path, qa: QAReport) -> Path:
    man = json.loads((package / "manifest.json").read_text())
    duration = sum(s["duration"] for s in man["scenes"])
    lines = [
        f"# Render report — {man['experiment_id']} / {man['video_id']}",
        "",
        f"**Result: {'PASSED QA — placed in the review queue' if qa.passed else 'FAILED QA — not queued for review'}.**",
        "",
        f"- Experiment: **{man['experiment_id']} — {man['title']}**",
        f"- Variant: `{man['variant']}` · duration **{duration:.1f} s** · {man['render']['frames']} frames at {man['render']['fps']} fps",
        f"- Execution kind shown on screen: `{man['execution_kind']}` — \"{man['label_on_screen']}\"",
        f"- Narration: `{man['narration']['backend']}` {man['narration']['voice']}",
        f"- Audio: {man['audio_sources']}",
        f"- Engine `{man['engine_version']}`, template `{man['template']}`",
        f"- Raw frame stream SHA-256: `{man['render']['frame_digest_sha256']}` (a re-render must reproduce it)",
        "",
        "## Files",
        "",
        "| file | what it is |",
        "|---|---|",
        "| `video.mp4` | 1080×1920, 30 fps, H.264 yuv420p, AAC 48 kHz |",
        "| `thumbnail.png` | cover image, built from the same claims |",
        "| `subtitles.srt` | subtitles, identical to the burned-in captions |",
        "| `caption.txt` | platform caption |",
        "| `manifest.json` | provenance: every claim, its source file, commit, pointer and hash |",
        "| `storyboard.json` | scene timings and word-level cue timings |",
        "| `contact_sheet.png` | one decoded frame per scene, from the MP4 itself |",
        "",
        "## Evidence",
        "",
        f"Pinned commit `{man['versioning']['pinned_commit']}` on `{man['versioning']['expected_branch']}`; "
        f"branch tip at render time `{man['versioning']['branch_tip']}`. Evidence files changed since the pin: "
        f"{', '.join(man['versioning']['evidence_changed_since_pin']) or 'none'}.",
        "",
        "| file | SHA-256 |",
        "|---|---|",
        *(f"| `{p}` | `{h}` |" for p, h in man["versioning"]["evidence_files"].items()),
        "",
        "## Storyboard",
        "",
        f"Hook: `{man['story']['hook_finding']}` · twist: `{man['story']['twist_finding']}`.",
        "",
        *(f"- {line}" for line in man["story"]["selection_log"]),
        "",
        "| # | role | component | start | dur | narration |",
        "|---|---|---|---|---|---|",
        *(
            f"| {i + 1} | {s['role']} | {s['component']} | {s['start']:.1f} | {s['duration']:.1f} | {s['narration']} |"
            for i, s in enumerate(man["scenes"])
        ),
        "",
        "## Every value on screen",
        "",
        "| claim | label | value | kind | source or derivation |",
        "|---|---|---|---|---|",
        *(_fmt_claim(c) for c in man["claims"]),
        "",
        "## Quality assurance",
        "",
        "| check | result | detail |",
        "|---|---|---|",
        *(
            f"| {c.name} | {'PASS' if c.passed else '**FAIL**'} | {c.detail[:140].replace('|', '/')} |"
            for c in qa.checks
        ),
        "",
        "## What this video cannot show, and why",
        "",
        *(f"- **{k}**: {v}" for k, v in man["unavailable"].items() if v),
        *(
            f"- **{k}**: {v['unavailable']}"
            for k, v in man["contract_fields"].items()
            if "unavailable" in v and k not in man["unavailable"]
        ),
        "",
        "## Notes",
        "",
        *(f"- {n}" for n in man["notes"]),
        "",
        "## Render settings",
        "",
        f"Supersample ×{man['render']['supersample']}, {man['render']['workers']} worker processes. Timings (s): "
        + ", ".join(f"{k} {v}" for k, v in man["timings_seconds"].items()),
        "",
        "```",
        " ".join(man["render"]["ffmpeg"]),
        "```",
        "",
        "## Remaining limitations",
        "",
        *(f"- {x}" for x in LIMITATIONS_ALWAYS),
        "",
    ]
    out = package / "report.md"
    out.write_text("\n".join(lines), encoding="utf-8")
    return out

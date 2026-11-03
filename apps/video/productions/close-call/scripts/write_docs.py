"""Write VIDEO_11_SCRIPT.md, VIDEO_11_EVIDENCE_MAP.md and final/VIDEO_11_QA_REPORT.md
from the script, the evidence, the timing map and QA's results.

    python scripts/write_docs.py
"""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def load(p: str) -> dict:
    return json.loads((ROOT / p).read_text())


def main() -> None:
    script = load("project/script_resolved.json")
    timing = {c["id"]: c for c in load("project/timing_map.json")["cues"]}
    ev = load("project/evidence.json")
    pin = ev["pins"]["eager"]["commit"]

    out = [
        "# Aurum Research 11: The Closest Aurum Has Come — script",
        "",
        "The opening drift (Aurum P808 -> P911 H1 -> P912), the closest Aurum has come to an edge, retold in 60 "
        "seconds on the stage style. Figures are episode 02's extraction at its pinned commits; the world draws the "
        "real 27-row research inventory, P808's average path and its 95% band, P912's 1,000 random-direction draws "
        "and its 2,973 discovery-and-validation trades. "
        f"Pinned research commit `{pin[:12]}`.",
        "Written for a viewer with no trading background (style bible section 11). The narrator rests at every "
        "punctuation mark (episode 02's `ce/voice.py`).",
        "",
        "| # | time | scene | caption (spoken) | on screen |",
        "|---|---|---|---|---|",
    ]
    for c in script["cues"]:
        t = timing[c["id"]]
        cap = c["caption"].replace("|", "\\|")
        out.append(f"| {c['id']} | {t['start_s']:.2f}–{t['end_s']:.2f} | {c['scene']} | {cap} | {c.get('visual') or (c.get('head') or 'intro: AURUM wordmark and tagline')} |")
    (ROOT / "VIDEO_11_SCRIPT.md").write_text("\n".join(out) + "\n")

    out = [
        "# Aurum Research 11 — evidence map",
        "",
        f"Every figure the episode shows or speaks, with its source at `{pin}`. "
        "`scripts/evidence.py --check` re-reads them all (QA check 12). Tables are matched by row content, "
        "JSON by pointer.",
        "",
        "| claim | shown | what | source / derivation |",
        "|---|---|---|---|",
    ]
    for k, c in ev["claims"].items():
        src = "<br>".join(r.split("@")[-1] if "@" in r else r for r in c["refs"]) or f"derived: {c['derivation']}"
        out.append(f"| `{k}` | {c['display']} | {c['label']} | {src} |")
    (ROOT / "VIDEO_11_EVIDENCE_MAP.md").write_text("\n".join(out) + "\n")

    qa = load("quality_control/qa_results.json")
    render = load("final/AURUM_RESEARCH_11_CLOSE_CALL.render.json")
    ok = all(c["pass"] for c in qa["checks"])
    out = [
        "# Aurum Research 11: The Closest Aurum Has Come — QA report",
        "",
        f"**{'ALL PASS' if ok else 'FAILURES PRESENT'}.** Final: `final/AURUM_RESEARCH_11_CLOSE_CALL.mp4`, "
        f"{render['resolution']}, {render['frames']} frames, raw-frame digest `{render['frame_digest_sha256'][:16]}…`, "
        "series master profile (H.264 High 5.1, CRF 6, veryslow, BT.709).",
        "",
        "| check | result | detail |",
        "|---|---|---|",
    ]
    for c in qa["checks"]:
        out.append(f"| {c['check']} | {'PASS' if c['pass'] else '**FAIL**'} | {c['detail'].replace('|', chr(92) + '|')} |")
    out += [
        "",
        "## Remaining limitations",
        "",
        "- **The same story as episode 02**, newer style and shorter. Nothing in the research has moved since: the "
        "pinned commit is still the branch head, and P912 is still INCONCLUSIVE pending real cost data.",
        "- **Only the rule's diagram is drawn** (the box, the opening candle, the two arrows, the hold line); it is "
        "labelled while it shows. The average path, the band, the bars, the coin results and the trades are data.",
        "- **'Came closest'** follows episode 02's strategy selection: the one row of 27 still open after review. Five "
        "rows are untested; the video does not say the others were all disproven.",
        "- **'Strength of evidence'** is drawn as -log10 of the Holm-adjusted p for the discovery window (0.11) "
        "against the preregistered alpha (0.05); no number is shown. The validation window (0.72) missed by more.",
        "- **Dollar figures assume a $1,000 risk per trade** (the series' convention), from R.",
        "- **The 'data so far' bar** runs 2015 to the end of the holdout, 2026-09-30, against the 15 years P912's "
        "power estimate says proof would need.",
        "- **'The world's smartest market research engine'** (the house intro) is the owner's brand line, not a "
        "measured or comparative claim; QA does not check it.",
        "- **The voice is synthetic** (Kokoro-82M, voice bm_daniel, Apache-2.0, run locally; each line spoken on its own, punctuation-paced rests between lines). Caption words light by letter count, not measured word times. "
        "",
        f"- **Duration is {load('project/timing_map.json')['duration_s']:.1f} s**, the 60 seconds asked for, intro included.",
        "",
    ]
    (ROOT / "final" / "VIDEO_11_QA_REPORT.md").write_text("\n".join(out))
    print("wrote VIDEO_11_SCRIPT.md, VIDEO_11_EVIDENCE_MAP.md, final/VIDEO_11_QA_REPORT.md")


if __name__ == "__main__":
    main()

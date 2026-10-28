"""Write VIDEO_08_SCRIPT.md, VIDEO_08_EVIDENCE_MAP.md and final/VIDEO_08_QA_REPORT.md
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
    pin = ev["pins"]["barar_zenin"]["commit"]

    out = [
        "# Aurum Research 08: Our Best Idea Failed. Here's Why That's Good News — script",
        "",
        "BARAR-ZENIN's carry test (FX, after costs) and the two causes its findings page names for the failure, "
        "with the open experiment that follows from them. The experiment has not been run; the video says so. "
        f"Every figure is read at commit `{pin[:12]}` of BARAR-ZENIN.",
        "Written for a viewer with no trading background (style bible section 11). The narrator rests at every "
        "punctuation mark (episode 02's `ce/voice.py`).",
        "",
        "| # | time | scene | caption (spoken) | on screen |",
        "|---|---|---|---|---|",
    ]
    for c in script["cues"]:
        t = timing[c["id"]]
        cap = c["caption"].replace("|", "\\|")
        out.append(f"| {c['id']} | {t['start_s']:.2f}–{t['end_s']:.2f} | {c['scene']} | {cap} | {c['visual']} |")
    (ROOT / "VIDEO_08_SCRIPT.md").write_text("\n".join(out) + "\n")

    out = [
        "# Aurum Research 08 — evidence map",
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
    (ROOT / "VIDEO_08_EVIDENCE_MAP.md").write_text("\n".join(out) + "\n")

    qa = load("quality_control/qa_results.json")
    render = load("final/AURUM_RESEARCH_08_FAILURE_CLUES.render.json")
    ok = all(c["pass"] for c in qa["checks"])
    out = [
        "# Aurum Research 08: Our Best Idea Failed. Here's Why That's Good News — QA report",
        "",
        f"**{'ALL PASS' if ok else 'FAILURES PRESENT'}.** Final: `final/AURUM_RESEARCH_08_FAILURE_CLUES.mp4`, "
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
        "- **The fix is untested.** The 24-pair experiment has not been run (blocker B-01 stays open). If the "
        "rate spread across 24 pairs is still small, carry has nothing to trade here; the video says this.",
        "- **The causes are the research's diagnosis**, not a measured result. They explain the failure; they do "
        "not show that a wider universe would score better.",
        "- **The findings page also says the signal is 'roughly fifty times smaller than the noise'.** The video "
        "does not use that figure: it does not follow from the 0-2.5% and 8-10% ranges on their own, so only the "
        "two ranges are shown.",
        "- **The interest flow, the six arrows, the stacking bars and the pair grid are drawings of ideas**, "
        "labelled on screen.",
        "- **The voice is synthetic** (festival HTS) with punctuation-paced rests; a natural neural voice needs "
        "network access to huggingface.co.",
        f"- **Duration is {load('project/timing_map.json')['duration_s']:.1f} s**, inside the series' 60–90 s.",
        "",
    ]
    (ROOT / "final" / "VIDEO_08_QA_REPORT.md").write_text("\n".join(out))
    print("wrote VIDEO_08_SCRIPT.md, VIDEO_08_EVIDENCE_MAP.md, final/VIDEO_08_QA_REPORT.md")


if __name__ == "__main__":
    main()

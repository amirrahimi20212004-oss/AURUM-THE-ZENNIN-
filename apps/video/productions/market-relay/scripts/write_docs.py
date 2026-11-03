"""Write VIDEO_09_SCRIPT.md, VIDEO_09_EVIDENCE_MAP.md and final/VIDEO_09_QA_REPORT.md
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
        "# Aurum Research 09: How Does the Market Actually Work? — script",
        "",
        "Aurum M90's 9,554,056 real gold (XAU/USD) dealer quotes, May to August 2026: the spread (the toll) overall, "
        "by trading session and by month, and how many quotes each session carried. "
        f"Every figure is read at commit `{pin[:12]}` of the research branch.",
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
    (ROOT / "VIDEO_09_SCRIPT.md").write_text("\n".join(out) + "\n")

    out = [
        "# Aurum Research 09 — evidence map",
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
    (ROOT / "VIDEO_09_EVIDENCE_MAP.md").write_text("\n".join(out) + "\n")

    qa = load("quality_control/qa_results.json")
    render = load("final/AURUM_RESEARCH_09_HOW_MARKETS_WORK.render.json")
    ok = all(c["pass"] for c in qa["checks"])
    out = [
        "# Aurum Research 09: How Does the Market Actually Work? — QA report",
        "",
        f"**{'ALL PASS' if ok else 'FAILURES PRESENT'}.** Final: `final/AURUM_RESEARCH_09_HOW_MARKETS_WORK.mp4`, "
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
        "- **One instrument, four months.** Gold quotes from one data source, May-August 2026. Other markets and "
        "years may behave differently; M90 itself notes it has no year-over-year view for gold.",
        "- **The 'BOTH' stage is M90's London/New York overlap label.** 219,583 quotes outside all sessions are "
        "not shown.",
        "- **'Can jump to $2.75' is the 95th percentile**; the stressed regime sat near $2.70-$3.00. 'New York had "
        "the most nervous moments' is read from the session 90th percentiles ($2.10 vs London 77¢).",
        "- **Dealer quotes, not fills.** The spread is what was quoted; what a trader actually pays can differ.",
        "- **The price tags, relay track and tag field are drawings**, labelled on screen.",
        "- **The voice is synthetic** (Kokoro-82M, voice bm_daniel, Apache-2.0, run locally; each line spoken on its own, punctuation-paced rests between lines). Caption words light by letter count, not measured word times. "
        "",
        f"- **Duration is {load('project/timing_map.json')['duration_s']:.1f} s**, inside the series' 60–90 s.",
        "",
    ]
    (ROOT / "final" / "VIDEO_09_QA_REPORT.md").write_text("\n".join(out))
    print("wrote VIDEO_09_SCRIPT.md, VIDEO_09_EVIDENCE_MAP.md, final/VIDEO_09_QA_REPORT.md")


if __name__ == "__main__":
    main()

"""Write VIDEO_07_SCRIPT.md, VIDEO_07_EVIDENCE_MAP.md and final/VIDEO_07_QA_REPORT.md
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
        "# Aurum Research 07: Our Worst Trade Never Happened — script",
        "",
        "Aurum P911's worst backtest trade (US500, 2015-08-24) and Aurum P912's investigation of it: six minutes "
        "were missing from the data file, the loader copied the last price into them, and the simulated sell filled "
        f"at that copied price. Every figure is read at commit `{pin[:12]}` of the research branch.",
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
    (ROOT / "VIDEO_07_SCRIPT.md").write_text("\n".join(out) + "\n")

    out = [
        "# Aurum Research 07 — evidence map",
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
    (ROOT / "VIDEO_07_EVIDENCE_MAP.md").write_text("\n".join(out) + "\n")

    qa = load("quality_control/qa_results.json")
    render = load("final/AURUM_RESEARCH_07_PHANTOM_TRADE.render.json")
    ok = all(c["pass"] for c in qa["checks"])
    out = [
        "# Aurum Research 07: Our Worst Trade Never Happened — QA report",
        "",
        f"**{'ALL PASS' if ok else 'FAILURES PRESENT'}.** Final: `final/AURUM_RESEARCH_07_PHANTOM_TRADE.mp4`, "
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
        "- **One trade, told in full.** The other 545 trades that crossed copied minutes are counted, not each "
        "examined; P912 reports their total separately and the video does not use it.",
        "- **The price line joins recorded prices with straight lines.** P912 records the open, the close of the "
        "first minute, the close at 09:34, the copied minutes and the 09:41 bar; the path between them is not drawn "
        "from data, and the screen says so. The entry marker's minute within the copied stretch is illustrative.",
        "- **The loss in dollars assumes a $1,000 risk per trade** (the series' convention), from the R figure.",
        "- **The dot layout and the long background line in the lesson are illustrations**, labelled on screen.",
        "- **The voice is synthetic** (festival HTS) with punctuation-paced rests; a natural neural voice needs "
        "network access to huggingface.co.",
        f"- **Duration is {load('project/timing_map.json')['duration_s']:.1f} s**, inside the series' 60–90 s.",
        "",
    ]
    (ROOT / "final" / "VIDEO_07_QA_REPORT.md").write_text("\n".join(out))
    print("wrote VIDEO_07_SCRIPT.md, VIDEO_07_EVIDENCE_MAP.md, final/VIDEO_07_QA_REPORT.md")


if __name__ == "__main__":
    main()

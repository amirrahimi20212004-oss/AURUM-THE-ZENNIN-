"""Write VIDEO_12_SCRIPT.md, VIDEO_12_EVIDENCE_MAP.md and final/VIDEO_12_QA_REPORT.md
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
        "# Aurum Research 12: The Cost Wall — script",
        "",
        "Why Aurum cannot find an edge, and what building one would take, from the opening-range breakout "
        "programme: P810 (stable for 19 years, positive on 14 of 15 markets, smaller than the cost of trading it) "
        "and P812 (survives 0.89 bp of friction, 1.87 on large-gap mornings; a realistic round trip is about 3; "
        "the strongest of 80 statistical results is a false discovery). Basis points are shown as cents per $100. "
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
    (ROOT / "VIDEO_12_SCRIPT.md").write_text("\n".join(out) + "\n")

    out = [
        "# Aurum Research 12 — evidence map",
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
    (ROOT / "VIDEO_12_EVIDENCE_MAP.md").write_text("\n".join(out) + "\n")

    qa = load("quality_control/qa_results.json")
    render = load("final/AURUM_RESEARCH_12_COST_WALL.render.json")
    ok = all(c["pass"] for c in qa["checks"])
    out = [
        "# Aurum Research 12: The Cost Wall — QA report",
        "",
        f"**{'ALL PASS' if ok else 'FAILURES PRESENT'}.** Final: `final/AURUM_RESEARCH_12_COST_WALL.mp4`, "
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
        "- **The 'blueprint' is the research's own logic, not a recommendation.** P812 says no filter is "
        "recommended for deployment; the video lists the four conditions an edge would need and which three the "
        "research has met. Meeting the fourth (cost under 1.87 bp) is not shown to be possible.",
        "- **'Survives costs up to'** is the break-even round-trip friction, P812's ladder: 0.89 bp on all trades, "
        "1.87 bp on mornings after a large overnight gap. The ladder applies one uniform friction to every "
        "instrument, which P811 and P812 name as their largest limitation.",
        "- **'About 3¢'** is P810's realistic retail round trip as quoted in P812 ('about 3 bps'); P810 also notes "
        "a single penny of spread on a 25-dollar share is 4 bp. 'The missing 1.1¢' is 3 - 1.87, rounded.",
        "- **'Held steady for 19 years'** is P810's random-effects result on QQQ: the year-to-year differences are "
        "sampling noise (I-squared 0.2%). Single years vary widely and some are negative; the dots show them.",
        "- **'Positive in 14 of 15 markets'** is the gross average trade; only 8 are individually significant.",
        "- **'The best-looking one was luck'** is P812's week-of-month feature: it cleared the strictest statistical "
        "test of 80 and then failed out of sample.",
        "- **'The world's smartest market research engine'** (the house intro) is the owner's brand line, not a "
        "measured or comparative claim; QA does not check it.",
        "- **The voice is synthetic** (Kokoro-82M, voice bm_daniel, Apache-2.0, run locally; each line spoken on its own, punctuation-paced rests between lines). Caption words light by letter count, not measured word times. "
        "",
        f"- **Duration is {load('project/timing_map.json')['duration_s']:.1f} s**, the 60 seconds asked for, intro included.",
        "",
    ]
    (ROOT / "final" / "VIDEO_12_QA_REPORT.md").write_text("\n".join(out))
    print("wrote VIDEO_12_SCRIPT.md, VIDEO_12_EVIDENCE_MAP.md, final/VIDEO_12_QA_REPORT.md")


if __name__ == "__main__":
    main()

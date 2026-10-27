"""Write VIDEO_04_SCRIPT.md, VIDEO_04_EVIDENCE_MAP.md and final/VIDEO_04_QA_REPORT.md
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
        "# Aurum Research 04: Is the Market a Scam? We Checked 9.5 Million Prices — script",
        "",
        "The hook is the viewer's question; the answers are Aurum's own measurements: M90 (9,554,056 real gold "
        "dealer quotes, the spread by month and by session) and P833 (347 real stop exits measured second by second, "
        f"and the bad print it found). Every figure is read at commit `{pin[:12]}` of the research branch.",
        "",
        "Written for a viewer with no trading background (style bible section 11): the spread is 'the gap between "
        "the buy and sell price, their fee'; a stop-loss is a 'safety exit'. The narrator rests at every punctuation "
        "mark (episode 02's `ce/voice.py`).",
        "",
        "| # | time | scene | caption (spoken) | on screen |",
        "|---|---|---|---|---|",
    ]
    for c in script["cues"]:
        t = timing[c["id"]]
        cap = c["caption"].replace("|", "\\|")
        out.append(f"| {c['id']} | {t['start_s']:.2f}–{t['end_s']:.2f} | {c['scene']} | {cap} | {c['visual']} |")
    (ROOT / "VIDEO_04_SCRIPT.md").write_text("\n".join(out) + "\n")

    out = [
        "# Aurum Research 04 — evidence map",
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
    (ROOT / "VIDEO_04_EVIDENCE_MAP.md").write_text("\n".join(out) + "\n")

    qa = load("quality_control/qa_results.json")
    render = load("final/AURUM_RESEARCH_04_IS_THE_MARKET_A_SCAM.render.json")
    ok = all(c["pass"] for c in qa["checks"])
    out = [
        "# Aurum Research 04: Is the Market a Scam? — QA report",
        "",
        f"**{'ALL PASS' if ok else 'FAILURES PRESENT'}.** Final: `final/AURUM_RESEARCH_04_IS_THE_MARKET_A_SCAM.mp4`, "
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
        "- **One market, one window.** The spread figures are gold (XAU/USD) dealer quotes from one data source "
        "over 2.6 months (May–August 2026). Other markets, brokers and years were not measured here; the June "
        "wide-spread episode is a fact about that month, and its cause is not established.",
        "- **One strategy's exits.** The 347 stop exits are the afternoon exits of one strategy (P831–P834's "
        "opening-range panel) across several instruments. 'Five in eight filled exactly at the stop' is their "
        "measured share; it is not a claim about every broker or every stop.",
        "- **'No sign of rigging' is the absence of evidence in these measurements**, not proof that no market "
        "maker ever behaves badly. The video says 'in our data'. No firm is named.",
        "- **The dot grid shows the measured share, not the exits in time order**, and the quote ladder is an "
        "illustration; both say so on screen.",
        "- **The voice is synthetic** (festival HTS) with punctuation-paced rests; a natural neural voice needs "
        "network access to huggingface.co.",
        f"- **Duration is {load('project/timing_map.json')['duration_s']:.1f} s**, inside the series' 60–90 s.",
        "",
    ]
    (ROOT / "final" / "VIDEO_04_QA_REPORT.md").write_text("\n".join(out))
    print("wrote VIDEO_04_SCRIPT.md, VIDEO_04_EVIDENCE_MAP.md, final/VIDEO_04_QA_REPORT.md")


if __name__ == "__main__":
    main()

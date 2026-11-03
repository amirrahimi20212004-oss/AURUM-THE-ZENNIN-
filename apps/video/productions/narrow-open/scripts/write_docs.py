"""Write VIDEO_10_SCRIPT.md, VIDEO_10_EVIDENCE_MAP.md and final/VIDEO_10_QA_REPORT.md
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
        "# Aurum Research 10: The Narrow Open — script",
        "",
        "Aurum P805's investigation of the published 5-minute opening-range breakout (P804's reconstruction of "
        "Zarattini & Aziz, 2023): of 4,328 trades, the 109 that reached the 10x target concentrate on days the "
        "opening range was narrow (7.15x, narrowest fifth over widest), because a fixed multiple of a small risk puts "
        "the target nearer; and those days pay the most in fees per unit of risk. "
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
        out.append(f"| {c['id']} | {t['start_s']:.2f}–{t['end_s']:.2f} | {c['scene']} | {cap} | {c.get('visual') or (c.get('head') or 'intro: AURUM wordmark and tagline')} |")
    (ROOT / "VIDEO_10_SCRIPT.md").write_text("\n".join(out) + "\n")

    out = [
        "# Aurum Research 10 — evidence map",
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
    (ROOT / "VIDEO_10_EVIDENCE_MAP.md").write_text("\n".join(out) + "\n")

    qa = load("quality_control/qa_results.json")
    render = load("final/AURUM_RESEARCH_10_NARROW_OPEN.render.json")
    ok = all(c["pass"] for c in qa["checks"])
    out = [
        "# Aurum Research 10: The Narrow Open — QA report",
        "",
        f"**{'ALL PASS' if ok else 'FAILURES PRESENT'}.** Final: `final/AURUM_RESEARCH_10_NARROW_OPEN.mp4`, "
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
        "- **The charts are drawings.** The narrow and wide days, the ruler, the launching trades and the 53 cards "
        "explain the rule and the count; they are not price data, and the screen says so whenever they show. The bars "
        "on the two boards are drawn from the claims.",
        "- **'Only one thing did' simplifies P805.** 19 of 53 features survived, but 12 of them describe what happened "
        "after the entry (a target hit by definition) and six of the seven knowable at entry measure the same thing: "
        "a narrow opening range. P805 also says that this explains only 34.6% of the gap; the other 65.4% is the day "
        "running, which nothing measured forecasts. The video does not say a narrow open predicts a hit.",
        "- **Not a profit claim.** P805's own point, kept in the video: more target hits is not more profit. The "
        "narrowest fifth earned less than the second-narrowest after costs. The fees board shows the median cost as a "
        "share of the risk, by box width, with no figures.",
        "- **'Famous rule'.** The opening-range breakout as published by Zarattini & Aziz (2023), reconstructed by P804 "
        "with nine unstated decisions documented there.",
        "- **'The world's smartest market research engine'** (the house intro, style bible 15) is the owner's "
        "brand line, not a measured or comparative claim; no evidence in this repository ranks Aurum against "
        "other research tools, and QA does not check it.",
        "- **The style is copied from two reference shorts** (kept local, not committed): camera moves, rhythm, type "
        "and palette were measured from their frames (style bible, section 14). No asset, watermark or handle is used.",
        "- **The voice is synthetic** (Kokoro-82M, voice bm_daniel, Apache-2.0, run locally; each line spoken on its own, punctuation-paced rests between lines). Caption words light by letter count, not measured word times. "
        "",
        f"- **Duration is {load('project/timing_map.json')['duration_s']:.1f} s**, inside the 50-90 s the stage style allows.",
        "",
    ]
    (ROOT / "final" / "VIDEO_10_QA_REPORT.md").write_text("\n".join(out))
    print("wrote VIDEO_10_SCRIPT.md, VIDEO_10_EVIDENCE_MAP.md, final/VIDEO_10_QA_REPORT.md")


if __name__ == "__main__":
    main()

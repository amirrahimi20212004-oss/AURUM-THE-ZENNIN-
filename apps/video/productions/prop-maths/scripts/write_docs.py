"""Write VIDEO_06_SCRIPT.md, VIDEO_06_EVIDENCE_MAP.md and final/VIDEO_06_QA_REPORT.md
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
        "# Aurum Research 06: Beat the Prop Firms With Maths? — script",
        "",
        "Aurum P910's simulation of a published $100,000 one-step prop-firm challenge (5,000 traders per setting, "
        "four risk levels, zero skill shown), and P909's industry figures (FPFX 2024: 14% pass, 7% paid). Every "
        f"figure is read at commit `{pin[:12]}` of the research branch. The firm is named in the evidence, not on screen.",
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
    (ROOT / "VIDEO_06_SCRIPT.md").write_text("\n".join(out) + "\n")

    out = [
        "# Aurum Research 06 — evidence map",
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
    (ROOT / "VIDEO_06_EVIDENCE_MAP.md").write_text("\n".join(out) + "\n")

    qa = load("quality_control/qa_results.json")
    render = load("final/AURUM_RESEARCH_06_PROP_FIRM_MATHS.render.json")
    ok = all(c["pass"] for c in qa["checks"])
    out = [
        "# Aurum Research 06: Beat the Prop Firms With Maths? — QA report",
        "",
        f"**{'ALL PASS' if ok else 'FAILURES PRESENT'}.** Final: `final/AURUM_RESEARCH_06_PROP_FIRM_MATHS.mp4`, "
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
        "- **A simulation, not a measurement of any firm.** P910 assumes trades are independent with a fixed "
        "win/loss shape; real markets have streaks, gaps and fat tails, which make breaches more likely. The video "
        "says so.",
        "- **The payout-refusal rate is judgement** (1.5% per claim in P910); no one has measured it. The video says "
        "'nobody measures how often'.",
        "- **The positive average at zero skill is the payout option**, not skill: the loss is capped at the fee and "
        "payouts are not. Most simulated traders still lose the fee (74% at 1.4% risk), and the average rests on the "
        "independence assumption.",
        "- **Industry figures are one vendor's dataset** (FPFX, 2024, as reported and cited in P909), not this firm's.",
        "- **The payoff shape and the order of the trader dots are illustrations**, labelled on screen.",
        "- **The voice is synthetic** (festival HTS) with punctuation-paced rests; a natural neural voice needs "
        "network access to huggingface.co.",
        f"- **Duration is {load('project/timing_map.json')['duration_s']:.1f} s**, inside the series' 60–90 s.",
        "",
    ]
    (ROOT / "final" / "VIDEO_06_QA_REPORT.md").write_text("\n".join(out))
    print("wrote VIDEO_06_SCRIPT.md, VIDEO_06_EVIDENCE_MAP.md, final/VIDEO_06_QA_REPORT.md")


if __name__ == "__main__":
    main()

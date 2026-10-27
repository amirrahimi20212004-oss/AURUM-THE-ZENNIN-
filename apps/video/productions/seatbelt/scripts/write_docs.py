"""Write VIDEO_03_SCRIPT.md, VIDEO_03_EVIDENCE_MAP.md and final/VIDEO_03_QA_REPORT.md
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
        "# Aurum Research 03: The Seatbelt — script",
        "",
        "Research: BARAR-ZENIN's scoreboard (three return ideas and a random guesser against buy-and-hold, "
        "on real crypto and currency prices, costs charged) and its two-period check of volatility targeting. "
        f"Every figure is read from `research-notes/findings.md` at BARAR-ZENIN commit `{pin[:12]}`.",
        "",
        "Written for a viewer with no trading background (style bible section 11): the Sharpe ratio is "
        "'the score: what you earn for the bumps you sit through', a drawdown is 'the worst fall', volatility "
        "targeting is 'the seatbelt'. The narrator rests at every punctuation mark (episode 02's `ce/voice.py`).",
        "",
        "| # | time | scene | caption (spoken) | on screen |",
        "|---|---|---|---|---|",
    ]
    for c in script["cues"]:
        t = timing[c["id"]]
        cap = c["caption"].replace("|", "\\|")
        out.append(f"| {c['id']} | {t['start_s']:.2f}–{t['end_s']:.2f} | {c['scene']} | {cap} | {c['visual']} |")
    (ROOT / "VIDEO_03_SCRIPT.md").write_text("\n".join(out) + "\n")

    out = [
        "# Aurum Research 03 — evidence map",
        "",
        f"Every figure the episode shows or speaks, with its source: BARAR-ZENIN at `{pin}`. "
        "`scripts/evidence.py --check` re-reads them all (QA check 12). A row is matched by its content, "
        "never its line number, and milestone 001 must state the same drawdowns.",
        "",
        "| claim | shown | what | source / derivation |",
        "|---|---|---|---|",
    ]
    for k, c in ev["claims"].items():
        src = "<br>".join(r.split("@")[-1] if "@" in r else r for r in c["refs"]) or f"derived: {c['derivation']}"
        out.append(f"| `{k}` | {c['display']} | {c['label']} | {src} |")
    (ROOT / "VIDEO_03_EVIDENCE_MAP.md").write_text("\n".join(out) + "\n")

    qa = load("quality_control/qa_results.json")
    render = load("final/AURUM_RESEARCH_03_SEATBELT.render.json")
    ok = all(c["pass"] for c in qa["checks"])
    out = [
        "# Aurum Research 03: The Seatbelt — QA report",
        "",
        f"**{'ALL PASS' if ok else 'FAILURES PRESENT'}.** Final: `final/AURUM_RESEARCH_03_SEATBELT.mp4`, "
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
        "- **The figures are a findings table, not raw results.** BARAR-ZENIN commits its scoreboard as markdown; "
        "no per-day equity curves are committed, so the worst-fall bars are drawn from the table's percentages and "
        "no real price path is shown. The seatbelt's market line is an illustration and says so on screen.",
        "- **The coins in the crypto universe are not named** in the findings, so the video says 'crypto prices'.",
        "- **The worst-fall result is for the random-guess portfolio with the seatbelt added** (the findings' setup), "
        "not for buy-and-hold with a seatbelt. The video says 'same portfolio'.",
        "- **The score is the Sharpe ratio**, explained as 'what you earn for the bumps you sit through'; the "
        "statistics behind 'no edge' (Gate 2, edge versus null) stay in the evidence map.",
        "- **The voice is synthetic** (festival HTS) with punctuation-paced rests; a natural neural voice needs "
        "network access to huggingface.co.",
        f"- **Duration is {load('project/timing_map.json')['duration_s']:.1f} s**, inside the series' 60–90 s.",
        "",
    ]
    (ROOT / "final" / "VIDEO_03_QA_REPORT.md").write_text("\n".join(out))
    print("wrote VIDEO_03_SCRIPT.md, VIDEO_03_EVIDENCE_MAP.md, final/VIDEO_03_QA_REPORT.md")


if __name__ == "__main__":
    main()

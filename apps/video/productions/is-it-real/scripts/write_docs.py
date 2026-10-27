"""Write VIDEO_05_SCRIPT.md, VIDEO_05_EVIDENCE_MAP.md and final/VIDEO_05_QA_REPORT.md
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
        "# Aurum Research 05: Found an Edge? How to Know if It's Real — script",
        "",
        "A method in seven checks, each illustrated by one of Aurum's own results: the frozen P911 rule, BARAR-ZENIN's "
        "scoreboard, M90's measured costs, BARAR-ZENIN's two-period check, P912's coin-flip and best-1% tests, and "
        "BARAR-ZENIN's bug table. Figures are re-extracted by the earlier episodes' own extractors at their pinned "
        f"commits (research branch `{pin[:12]}`), so each keeps its original source.",
        "",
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
    (ROOT / "VIDEO_05_SCRIPT.md").write_text("\n".join(out) + "\n")

    out = [
        "# Aurum Research 05 — evidence map",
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
    (ROOT / "VIDEO_05_EVIDENCE_MAP.md").write_text("\n".join(out) + "\n")

    qa = load("quality_control/qa_results.json")
    render = load("final/AURUM_RESEARCH_05_IS_IT_REAL.render.json")
    ok = all(c["pass"] for c in qa["checks"])
    out = [
        "# Aurum Research 05: Found an Edge? — QA report",
        "",
        f"**{'ALL PASS' if ok else 'FAILURES PRESENT'}.** Final: `final/AURUM_RESEARCH_05_IS_IT_REAL.mp4`, "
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
        "- **A method, not a promise.** Passing all seven checks does not make an idea profitable; it makes it "
        "worth testing further. Aurum's closest idea passed some checks and failed others, and is still unproven.",
        "- **Each check is illustrated by one result**, from different studies and markets (crypto, gold, US stock "
        "indexes). The video does not claim each lesson was learned on the same data.",
        "- **The rule cards and the dot order are illustrations**; both say so on screen. The coin-flip count (8 of "
        "1,000) and the best-1% result are recomputed from committed trades in episode 02's evidence.",
        "- **'Eight bugs, no error messages'** is BARAR-ZENIN's table at its pinned commit; Aurum's own data defects "
        "(the forward-filled session, the bad print) are covered in episodes 02 and 04.",
        "- **The voice is synthetic** (festival HTS) with punctuation-paced rests; a natural neural voice needs "
        "network access to huggingface.co.",
        f"- **Duration is {load('project/timing_map.json')['duration_s']:.1f} s**, inside the series' 60–90 s.",
        "",
    ]
    (ROOT / "final" / "VIDEO_05_QA_REPORT.md").write_text("\n".join(out))
    print("wrote VIDEO_05_SCRIPT.md, VIDEO_05_EVIDENCE_MAP.md, final/VIDEO_05_QA_REPORT.md")


if __name__ == "__main__":
    main()

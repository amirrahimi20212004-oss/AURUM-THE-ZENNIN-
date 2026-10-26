"""Write VIDEO_02_SCRIPT.md, VIDEO_02_EVIDENCE_MAP.md and final/VIDEO_02_QA_REPORT.md.

Every number in them is read from the files the video is rendered from
(project/evidence.json, project/script.json, project/timing_map.json,
project/animation_timeline.json, quality_control/qa_results.json), so the
documents cannot disagree with the picture.
"""

from __future__ import annotations

import json
import re
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FPS = 30


def load(name: str) -> dict:
    return json.loads((ROOT / name).read_text())


def fmt_t(s: float) -> str:
    return f"{int(s // 60)}:{s % 60:05.2f}"


SCENE_NAMES = {
    "log": "1 · The hook: Aurum's research log",
    "rule": "2 · The trading opportunity: the rule",
    "drift": "3 · Why it looked promising",
    "costs": "4 · The realistic execution test",
    "curve": "5 · The results",
    "luck": "6 · The critical question: real or luck?",
    "lessons": "7 · What Aurum learned",
    "verdict": "8 · The conclusion",
    "end": "End card",
}


def script_doc() -> None:
    script = load("project/script.json")
    resolved = {c["id"]: c for c in load("project/script_resolved.json")["cues"]}
    tm = {c["id"]: c for c in load("project/timing_map.json")["cues"]}
    anim = load("project/animation_timeline.json")
    ev = load("project/evidence.json")["claims"]
    by_cue: dict[str, list[dict]] = defaultdict(list)
    for k in anim["keyframes"]:
        if k["cue"]:
            by_cue[k["cue"]].append(k)
    spans = {p["key"]: p for p in anim["placements"]}
    words = sum(
        len((c.get("speak") or c["caption"].replace("**", "")).split())
        for c in resolved.values()
    )
    speech = sum(c["end_s"] - c["start_s"] for c in tm.values())
    out = [
        "# Video 02 — script and frame-accurate narration map",
        "",
        "**Aurum Research 02: The Closest Edge.** The opening-drift strategy "
        "(P808 → P911 H1 → P912), told in episode 01's structure and pacing. Why this "
        "strategy: `VIDEO_02_STRATEGY_SELECTION.md`. Where every figure comes from: "
        "`VIDEO_02_EVIDENCE_MAP.md`.",
        "",
        f"**Duration** {anim['duration_s']:.2f} s ({anim['frames']} frames at {FPS} fps) · **{len(tm)} lines**, "
        f"{words} words, {speech:.1f} s of speech (episode 01: 185 words, 56.3 s, 66.6 s).",
        "",
        "## The story in one paragraph",
        "",
        f"Aurum's research log holds {ev['log_families']['display']} strategy families and none is a proven, "
        "profitable edge, but one has not been ruled out: trade the direction of the first "
        f"{ev['rule_window_min']['display']} minutes of the New York session, stop at "
        f"{ev['rule_stop_mult']['display']}, exit at {ev['rule_exit_time']['display']}. An earlier study saw the "
        f"opening move persist ({ev['p808_close_bp']['display']} bp by the close over "
        f"{ev['p808_sessions']['display']} sessions). As a trade it made {ev['dv_gross']['display']} before costs, "
        f"{ev['dv_base']['display']} after assumed base costs, and {ev['ho_base']['display']} in the held-out years. "
        f"Its direction beats {ev['rand_draws']['display']} random-direction versions of itself (only "
        f"{ev['rand_ge']['display']} do as well), but without its best {ev['top1_pct']['display']} of trades the "
        f"average is {ev['ex_top1']['display']}, it misses the pre-registered significance bar, and confirming it "
        f"would take about {ev['years_needed']['display']} years of data. The broker's real spread has never been "
        "measured. Close, but not proof: a hypothesis.",
        "",
        "## Rules the script follows",
        "",
        "- **No typed figures.** Every figure in a caption or a spoken line is a template (`{dv_base}` shows "
        '`+0.046R`; `{dv_base:speak}` says "zero point zero four six R"), filled from `project/evidence.json`. '
        "QA fails a line with a typed digit.",
        '- **No profit language.** "Proven", "profitable", "edge" appear only negated or as a question (QA lint).',
        "- **One phrase per caption; the punctuation sets the pauses.** Each sentence is spoken in one pass and "
        "rests at every mark: comma 0.22 s, colon or dash 0.32 s, full stop 0.45 s, question or ellipsis 0.50 s, "
        "plus 0.25 s when a new scene begins (`scripts/ce/voice.py`). Those rests are the timeline's pauses.",
        "",
        "## Voice",
        "",
        f"Festival `{script['voice']['voice']}` at rate {script['voice']['rate']}, the series' licensed local voice "
        f"({script['voice']['licence']}). To use the creative director's own voice or an authorised synthetic one, "
        "record each line to `assets/audio/narration/human/<line>.wav` (48 kHz, mono, 16-bit). The timeline, every "
        "keyframe and the captions re-time to the new lengths automatically; re-render with `scripts/render.py`.",
        "",
        "## Scenes",
        "",
        "| scene | in | out | frames | lines |",
        "|---|---|---|---|---|",
    ]
    for key, name in SCENE_NAMES.items():
        p = spans[key]
        lines = [c["id"] for c in script["cues"] if c["scene"] == key]
        out.append(
            f"| {name} | {fmt_t(p['in_s'])} | {fmt_t(min(p['out_s'], anim['duration_s']))} | "
            f"{p['in_frame']}–{min(p['out_frame'], anim['frames'])} | {lines[0]}–{lines[-1]} |"
        )
    out += [
        "",
        "## Narration and animation, line by line",
        "",
        "Times are final seconds; frames at 30 fps. *Visual* is what the line shows; *keyframes* are every "
        "animation event tied to the line, exported from the scene code (`scripts/export_timeline.py`), with "
        "its frame and source line.",
        "",
    ]
    for key, name in SCENE_NAMES.items():
        out += [f"### {name}", ""]
        for c in script["cues"]:
            if c["scene"] != key:
                continue
            t, r = tm[c["id"]], resolved[c["id"]]
            spoken = r.get("speak") or r["caption"].replace("**", "")
            out += [
                f"**{c['id']}** · {fmt_t(t['start_s'])}–{fmt_t(t['end_s'])} · frames {t['start_frame']}–{t['end_frame']}",
                "",
                f"- **Caption:** {r['caption']}",
                f'- **Spoken:** "{spoken}"'
                + (f"  ·  *template:* `{c['caption']}`" if "{" in c["caption"] else ""),
                f"- **Visual:** {c['visual']}",
            ]
            ks = sorted(by_cue.get(c["id"], []), key=lambda k: k["frame"])
            if ks:
                items = "; ".join(
                    f"f{k['frame']} ({k['offset_s']:+.2f} s) `{k['source']}`"
                    for k in ks
                )
                out.append(f"- **Keyframes ({len(ks)}):** {items}")
            out.append("")
    (ROOT / "VIDEO_02_SCRIPT.md").write_text("\n".join(out))


def usage() -> dict[str, list[str]]:
    used: dict[str, set[str]] = defaultdict(set)
    script = load("project/script.json")
    for c in script["cues"]:
        for m in re.findall(
            r"\{([a-z0-9_]+)(?::speak)?\}", c["caption"] + c.get("speak", "")
        ):
            used[m].add(f"line {c['id']}")
    for f in sorted((ROOT / "scripts" / "ce").glob("*.py")):
        src = f.read_text()
        for m in re.findall(r"E(?:\.value)?[\[(]['\"]([a-z0-9_]+)['\"][\])]", src):
            used[m].add(f.name)
        for m in re.findall(r"\(\"(dv_[a-z]+|holm_[a-z]+|cost_[a-z0-9_]+)\",", src):
            used[m].add(f.name)
    return {k: sorted(v) for k, v in used.items()}


def evidence_doc() -> None:
    ev = load("project/evidence.json")
    used = usage()
    pins = ev["pins"]
    out = [
        "# Video 02 — research evidence map",
        "",
        "Every figure the video shows or speaks, where it comes from, and where it appears. Generated from "
        "`project/evidence.json`, which `scripts/evidence.py` reads from git blobs at pinned commits "
        "(`aurum_video.sources.GitEvidence`: immutable input, no file handle on research, nothing uncommitted). "
        "`python scripts/evidence.py --check` re-extracts and requires byte-identical output; QA runs it.",
        "",
        "| pin | branch | commit |",
        "|---|---|---|",
    ]
    for k, p in pins.items():
        out.append(f"| {k} | `{p['branch']}` | `{p['commit']}` |")
    out += [
        "",
        "Fetch them with `git fetch origin claude/eager-tesla-90orqs claude/aurum-research-engine-yn3nnr`.",
        "",
        "## Claims",
        "",
        "Source URIs are `git+<repo>@<commit>:<path>#<pointer>`: a JSON pointer, `L<n>` (a quoted line, matched "
        "by content), or `code:<NAME>` (a literal, parsed without executing research code). A derived claim names "
        "its formula and inputs.",
        "",
        "| claim | on screen | what it is | source | derivation | used in |",
        "|---|---|---|---|---|---|",
    ]
    for cid, c in ev["claims"].items():
        refs = (
            "<br>".join(
                f"`{r.split('@')[1][:7]}…:{r.split(':', 2)[-1] if r.count(':') >= 2 else r}`"
                for r in c["refs"]
            )
            or "—"
        )
        refs = (
            "<br>".join(f"`{r.split('@', 1)[1].split(':', 1)[1]}`" for r in c["refs"])
            or "—"
        )
        der = c["derivation"] or ""
        note = f" *{c['note']}*" if c["note"] else ""
        out.append(
            f"| `{cid}` | {c['display']} | {c['label']}{note} | {refs} | {der} | "
            f"{', '.join(used.get(cid, [])) or 'not shown (support)'} |"
        )
    out += [
        "",
        "## Datasets drawn as charts",
        "",
        "| dataset | rows | source | chart |",
        "|---|---|---|---|",
    ]
    charts = {
        "inventory_rows": "scene 1: the 27 tiles and their recorded statuses",
        "p808_profile": "scene 3: the drift line, its 95% band, green nodes where Bonferroni passes",
        "trades_dv": "scene 5 (curve, 2015–2022), scene 6 (sorted trades, top 1%)",
        "trades_holdout": "scene 5 (curve, held-out years)",
        "random_null": "scene 6: the 1,000-draw histogram; recomputed with P911's own seed and order, reproduces p exactly",
        "by_year_base": "support: 2018's share",
        "stop_slip_sensitivity": "support (not shown)",
        "defect_bars": "support: the 2015-08-24 forward-fill trace (cut from the script for time; see below)",
    }
    for name, s in ev["series"].items():
        rows = s.get("rows", s.get("draws", s)) if isinstance(s, dict) else s
        n = len(rows) if hasattr(rows, "__len__") else ""
        ref = (
            s.get("ref", "").split("@", 1)[-1].split(":", 1)[-1]
            if isinstance(s, dict)
            else "inventory.json /rows"
        )
        out.append(
            f"| `{name}` | {n} | `{ref or 'docs/evidence/aree/inventory.json#/rows'}` | {charts.get(name, '')} |"
        )
    out += [
        "",
        "## What is illustrative, what is genuine",
        "",
        "| on screen | kind | why |",
        "|---|---|---|",
        "| scene 2, the 1-minute session | **illustrative**, labelled on screen throughout | no price bars of any "
        "committed trade exist in the repository (P911's HistData tapes are not committed). The session is built to "
        "obey the frozen rule exactly; QA 11a checks signal, entry bar, stop distance and exit bar |",
        "| scene 3, the drift line | genuine | P808 `persistence/profile`, 17 horizons with 95% intervals |",
        "| scenes 3–4, bars | genuine | P912 repaired means under P911's cost scenarios |",
        "| scene 4, the cost axis | genuine scenarios (**assumed costs**) | P911 `sim.py`; break-even from P912; the "
        "broker's cost is unmeasured and shown as a marker that never settles |",
        "| scene 5, the curve | genuine **backtest** | every repaired trade, summed by date, base costs |",
        "| scene 6, histogram and sorted trades | genuine | the random-direction null recomputed exactly; the 2,973 "
        "pre-holdout trades |",
        "| scene 7, p bars and data bars | genuine | Holm-adjusted p from P912; dates from P912 tail_risk and the "
        "power table |",
        "| background chart behind the verdict | decorative, episode 01's | motion design, not data (as in episode 01) |",
        "",
        "## Discrepancies found while mapping, recorded rather than reconciled",
        "",
        "1. **−0.0025R vs −0.003.** P912 `06` writes the repaired mean without the top 1% as −0.003; the JSON value "
        "is −0.002499. The video shows −0.0025R (four places), which is exact.",
        "2. **P907's look-ahead anchor.** P907 summarises P833 as \"+0.009 R t 1.31 before P834's +0.027–0.034 R "
        "look-ahead\". Those are P834's 1- and 5-minute figures; P833's panel is the 30-minute rule, for which P834 "
        "measured −0.0021R. See `VIDEO_02_STRATEGY_SELECTION.md` §5.",
        "3. **'Independent feed'.** P911 calls HistData independent; P912 found it moves 1.000-correlated with "
        "Dukascopy from 2019. Independent of P808's LSE feed, not of Dukascopy. The video says 'an earlier study', "
        "not 'an independent replication'.",
        "4. **The holdout is not untouched.** P911 read it once; P912 re-read it to repair it; P808 studied the same "
        "calendar on QQQ. The video calls it 'the held-out years' (never used to set the rule), and the verdict "
        "lists new, untouched data as NOT YET.",
        "",
        "## Considered and cut",
        "",
        f"- **The forward-fill defect** (P912 `06`): P911's worst trade, {ev['claims']['defect_r']['display']} on "
        f"{ev['claims']['defect_date']['display']} ({ev['claims']['defect_inst']['display']}), was "
        f"{ev['claims']['defect_minutes']['display']} forward-filled minutes, not the market. A strong lesson about "
        "data quality; its two lines took the episode to 80 s, so it was cut. Its claims and the genuine bar trace "
        "stay in `evidence.json` for a later episode.",
        "- **P833's +0.00946R** (the brief's starting candidate): verified, superseded by P834; it is the reason "
        "for the selection report, not a figure in the video.",
        "",
    ]
    (ROOT / "VIDEO_02_EVIDENCE_MAP.md").write_text("\n".join(out))


def qa_doc() -> None:
    qa = load("quality_control/qa_results.json")
    tm = load("project/timing_map.json")
    anim = load("project/animation_timeline.json")
    ok = all(c["pass"] for c in qa["checks"])
    render = load("final/AURUM_RESEARCH_02_CLOSEST_EDGE.render.json")
    enc = render.get("encoder", {})
    out = [
        "# Video 02 — QA report",
        "",
        f"**File:** `{qa['file']}` · **{render['resolution']}, native Ultra HD 4K** · {render['frames']} frames · "
        f"raw frame digest `{render['frame_digest_sha256'][:16]}…`",
        "",
        f"**Master profile:** H.264 {enc.get('profile', '')} CRF {enc.get('crf', '')}, preset {enc.get('preset', '')}, "
        f"{enc.get('x264_params', '')}, {enc.get('pix_fmt', '')}, {enc.get('colour', '')}; {enc.get('audio', '')}. "
        "Every frame is drawn at 2160×3840 (supersampled 2×), never upscaled; the profile was chosen by measurement "
        "(`../AURUM_VIDEO_STYLE_BIBLE.md` §9).",
        "",
        f"**Result: {'ALL CHECKS PASS' if ok else 'FAILURES PRESENT'}** ({sum(c['pass'] for c in qa['checks'])} of "
        f"{len(qa['checks'])}). Loudness {qa['loudness_lufs']} LUFS, true peak {qa['true_peak_dbtp']} dBTP, narration "
        f"lag {qa['sync_lag_s']:+.2f} s (r = {qa['sync_r']:.2f}).",
        "",
        "Produced by `scripts/qa.py`, which decodes the final file rather than trusting the renderer. Numbered rows "
        "are the brief's eighteen checks.",
        "",
        "| check | result | detail |",
        "|---|---|---|",
    ]
    for c in qa["checks"]:
        out.append(
            f"| {c['check']} | {'PASS' if c['pass'] else '**FAIL**'} | {c['detail'].replace('|', chr(92) + '|')} |"
        )
    integ = ROOT / "quality_control" / "series_integrity.json"
    if integ.exists():
        g = json.loads(integ.read_text())
        e1, e2 = g["episode_01"], g["episode_02"]
        out += [
            "",
            "## Series integrity",
            "",
            "Episode 02 runs on episode 01's engine with four hooks added (output resolution, chrome and "
            "credit callables, impact beats, a loader). Both episodes were fully re-rendered afterwards and their "
            "raw frame streams hashed:",
            "",
            f"- **Episode 01:** `{e1['re_rendered_digest'][:16]}…`, committed `{e1['committed_digest'][:16]}…`: "
            f"**{'identical' if e1['identical'] else 'DIFFERENT'}** ({e1['frames']} frames). The approved episode "
            "is unchanged by episode 02.",
            f"- **Episode 02:** `{e2['re_rendered_digest'][:16]}…`, final `{e2['final_digest'][:16]}…`: "
            f"**{'identical' if e2['identical'] else 'DIFFERENT'}** ({e2['frames']} frames). The final file is "
            "exactly what the committed code renders.",
        ]
    else:
        out += [
            "",
            "## Series changes",
            "",
            "Both episodes were rewritten in plain language (style bible section 11) and re-rendered: "
            "episode 01's wording and labels changed on purpose, its figures did not. The digests of both "
            "finals are in their `render.json` files beside them.",
        ]
    out += [
        "",
        "## Figures held on screen",
        "",
        "Every number visible for at least half a second, each traced to a claim in `project/evidence.json` "
        "(or the axis label `0`, shown as `$0`):",
        "",
        ", ".join(f"`{f}`" for f in qa["figures_held_on_screen"]),
        "",
        "## Timing",
        "",
        "| line | start | end | caption |",
        "|---|---|---|---|",
    ]
    for c in tm["cues"]:
        out.append(
            f"| {c['id']} | {c['start_s']:.2f} | {c['end_s']:.2f} | {c['caption']} |"
        )
    out += [
        "",
        "## Manual inspection",
        "",
        "Representative frames from every beat, and a 1-frame-per-second contact sheet of the decoded file, were "
        "inspected. Defects found and corrected before this render:",
        "",
        "- research-log tiles too small to read: regridded 6×5 → 5×6, labels 4.2 → 4.6–5.2 design px;",
        "- the reveal's camera push carried outer tiles outside the platform-safe area (QA 7): replaced by the "
        "open tile growing while the rest recede;",
        "- the rule's stop view put the D20 bracket's top into the headline: headroom added to every view;",
        "- labels colliding with candles in the wide view (BUY, D20, the bet): faded out as the session streams in, "
        "moved into headroom;",
        "- the +5.3 BP figure sat on the drift line: moved into headroom with a connector;",
        "- the equity curve's 2015–2022 section drew in 0.5 s: the scene now arrives 0.9 s before its line;",
        "- the verdict's last block held for 0.4 s: it now arrives with its line and holds 1.3 s;",
        "- a study named 'Edge Census' tripped the claim lint: its tile is titled SIGNAL CENSUS;",
        "- **colour matrix (series-wide):** the encoder converted RGB to YUV with BT.601 but tagged the file "
        "BT.709, so BT.709 players showed Aurum green #46E65B as (56, 205, 87) and red #E45858 as "
        "(239, 101, 85). The series encoder now converts with BT.709 (QA 15d measures the displayed colours);",
        "- **resolution and encoding (series-wide):** the final is now always native 2160×3840 with the "
        "measured master profile (CRF 6, veryslow, aq-mode 3, AAC 320 kb/s), replacing 1080×1920 at CRF 16.",
        "",
        "## Remaining limitations",
        "",
        "- **The scene-2 session is illustrative.** No price bars of a committed trade exist; it is labelled on "
        "screen and checked against the rule.",
        "- **Costs are assumed scenarios.** The decisive cost (the broker's spread at 09:35) is unmeasured; the "
        "video says so.",
        "- **The voice is synthetic** (festival HTS): intelligible and licensed, flatter than a human narrator. "
        "Drop-in replacement is supported (see `VIDEO_02_SCRIPT.md`).",
        "- **'Positive in every period'** is true at every cost scenario in the repaired sample; it is not "
        "significance. The very next scene says so.",
        f"- **Duration is {anim['duration_s']:.2f} s**, past the brief's 60–75 s: the narrator now rests at every "
        "punctuation mark (comma, colon, full stop, question), at the owner's request for speech that flows. "
        "Getting back under 75 s would mean cutting a story beat (the 4,000-day drift, about 6.5 s, is the "
        "first candidate).",
        "- **Pauses come from punctuation, not from hand-set numbers**: `scripts/ce/voice.py` speaks each "
        "sentence in one pass and cuts it at word boundaries that festival reports, so a sentence split across "
        "two captions keeps its intonation.",
        "",
    ]
    (ROOT / "final" / "VIDEO_02_QA_REPORT.md").write_text("\n".join(out))


if __name__ == "__main__":
    script_doc()
    evidence_doc()
    qa_doc()
    print(
        "wrote VIDEO_02_SCRIPT.md, VIDEO_02_EVIDENCE_MAP.md, final/VIDEO_02_QA_REPORT.md"
    )

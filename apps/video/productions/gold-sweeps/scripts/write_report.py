"""Write final/AURUM_QA_REPORT.md from measured results. Run after qa.py."""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

DIFFERENCES = [
    (
        "By design: not a 1:1 copy",
        "The reference is QuantLab's original work. Layout, pacing, motion and typography are matched; the wording of "
        "the hook and the headlines is Aurum's own, and every first-person line ('we tested', 'we compared') is "
        "reattributed to QuantLab so Aurum never claims the test. QuantLab is credited by name on screen and in the "
        "narration, and the figures are marked 'not independently verified by Aurum'.",
    ),
    (
        "Charts are illustrative",
        "The reference's underlying gold prices could not be recovered. Every chart is a seeded illustrative path "
        "driven through waypoints read off the reference frames, matched for candle spacing, body width, level "
        "positions and camera framing at measured key frames (0.8, 1.6, 2.4, 3.9, 4.4, 4.8, 5.6, 6.6, 8.0, 9.7, "
        "10.9 s). Individual candles differ. A line on screen says the paths are illustrative.",
    ),
    (
        "Grid labels",
        "The reference labels its six example days with years (2019-2025). Because Aurum's paths are illustrative, "
        "they are labelled 'EX. 01-06' rather than implying real days. The thin vertical tick from each sweep ring "
        "is not reproduced.",
    ),
    (
        "Verdict wording",
        "'EDGE? NO.' became 'EDGE? NOT FOUND.': the study found no significant advantage over a control, which is "
        "an absence of evidence rather than proof of none.",
    ),
    (
        "Narration",
        "New narration, clearly identified: festival with the CMU ARCTIC 'slt' HTS voice (EST/BSD licence, any "
        "purpose), at one uniform rate. It is intelligible but plainly synthetic and less natural than the "
        "reference's narrator. A human voice-over can be dropped into assets/audio/narration/human/<cue>.wav and the "
        "timeline re-times to it automatically. macOS 'say' was not used: Apple licenses its system voices for "
        "personal, non-commercial use.",
    ),
    (
        "Timing",
        "Each line starts at the reference's spacing unless the previous line is still being spoken. Offsets from "
        "the reference range from about -1.9 s (after the promotional cut) to +1.25 s (end card). The educational "
        "part runs about 61.3 s against 61.0 s in the reference; with the Aurum end card the video is about 66.6 s.",
    ),
    (
        "Sound",
        "Music and effects are original and synthesised to the measured profile (a low pad 12-18 dB under the voice, "
        "sparse whooshes on dissolves, three soft low impacts on key reveals). They are not the reference's audio.",
    ),
    (
        "Developing candles",
        "New candles grow from open to close over about 0.1 s. That is a design choice that suits illustrative data; "
        "the reference's candles appear almost whole.",
    ),
    (
        "Additions not in the reference",
        "An Aurum header in place of the creator's; a small attribution line near the bottom of the frame; an Aurum "
        "end card in place of the removed promotion and platform card.",
    ),
]


def main() -> None:
    qa = json.loads((ROOT / "quality_control" / "qa_results.json").read_text())
    tm = json.loads((ROOT / "project" / "timing_map.json").read_text())
    rows = qa["checks"]
    ok = all(r["pass"] for r in rows)
    lines = [
        "# AURUM gold sweeps: QA report",
        "",
        f"**Result: {'all checks passed' if ok else 'FAILURES PRESENT, see below'}.**",
        "",
        "## What this is",
        "",
        "An Aurum production that rebuilds the visual language, pacing and narrative structure of QuantLab's "
        "gold PDH/PDL sweep video from scratch. Every graphic was drawn programmatically; no reference footage, "
        "audio or watermark is used in the final video. The research and its figures are QuantLab's and are "
        "credited as such and marked as not independently verified by Aurum.",
        "",
        "**Format:** the final is native Ultra HD 4K, 2160x3840, drawn at 4K (never upscaled), encoded with the "
        "series master profile: H.264 High CRF 6, veryslow, aq-mode 3, BT.709 matrix and tags, AAC 320 kb/s. "
        "It was re-rendered from the same frames as the first 1080p delivery; that delivery's RGB-to-YUV "
        "conversion used BT.601 under a BT.709 tag, which dulled Aurum green on BT.709 players. Fixed in the "
        "series encoder (see ../AURUM_VIDEO_STYLE_BIBLE.md, section 9).",
        "",
        "## Checks (measured on the decoded final file)",
        "",
        "| check | result | detail |",
        "|---|---|---|",
        *(
            f"| {r['check']} | {'PASS' if r['pass'] else '**FAIL**'} | {str(r['detail'])[:150].replace('|', '/')} |"
            for r in rows
        ),
        "",
        f"Loudness {qa['loudness_lufs']} LUFS integrated, true peak {qa['true_peak_dbtp']} dBTP. "
        f"Narration/caption alignment: best lag {qa['sync_lag_s']:+.2f} s, r = {qa['sync_r']:.2f}.",
        "",
        "Figures held on screen (each matched against the reference's figures): "
        + ", ".join(f"`{f}`" for f in qa["figures_held_on_screen"])
        + ".",
        "",
        "## Timeline: reference to final",
        "",
        "Removed reference spans (promotion and platform card): "
        + "; ".join(f"{a:.2f}–{b:.2f} s" for a, b in tm["removed_reference_spans_s"])
        + ".",
        "",
        "| cue | reference caption | ref start (s) | final start (s) | offset (s) | final frames | caption |",
        "|---|---|---|---|---|---|---|",
        *(
            f"| {c['id']} | {c['ref_caption'] or 'new'} | {c['ref_start_s']} | {c['start_s']} | "
            f"{'' if c['offset_from_reference_s'] is None else f'{c['offset_from_reference_s']:+.2f}'} | "
            f"{c['start_frame']}–{c['end_frame']} | {c['caption'].replace('**', '')} |"
            for c in tm["cues"]
        ),
        "",
        "## Differences from the reference that remain, and why",
        "",
        *(f"- **{h}.** {t}" for h, t in DIFFERENCES),
        "",
        "## Visual inspection",
        "",
        "Reference and reconstruction were compared side by side at corresponding timestamps through the timing "
        "map (`quality_control/AURUM_REFERENCE_COMPARISON.mp4`, `quality_control/AURUM_COMPARISON_CONTACT_SHEET.png`; "
        "both contain reference footage and are kept off the repository). The opening was iterated three times "
        "against measured frames before the remaining scenes were built.",
        "",
        "Not claimed: a perfect 1:1 reconstruction. The comparison shows matching composition, hierarchy, timing "
        "and motion grammar, with the differences listed above.",
        "",
    ]
    (ROOT / "final" / "AURUM_QA_REPORT.md").write_text(
        "\n".join(lines), encoding="utf-8"
    )
    print("wrote final/AURUM_QA_REPORT.md")


if __name__ == "__main__":
    main()

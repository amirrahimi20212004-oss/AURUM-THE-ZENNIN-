# Aurum Research 02: The Closest Edge

Episode two of the Aurum research video series. It covers the opening-drift
strategy (P808 → P911 H1 → P912), the closest Aurum has come to a net edge,
and why that is still not proof.

It is built on episode 01's production system: `../gold-sweeps/scripts/gsv`
is **imported, not copied**, and the rules are written down in
`../AURUM_VIDEO_STYLE_BIBLE.md`.

| deliverable | where |
|---|---|
| **Final video: native Ultra HD 4K**, 2160×3840 | `final/AURUM_RESEARCH_02_CLOSEST_EDGE.mp4`. Drawn at 4K, never upscaled; series master profile (H.264 High CRF 6 veryslow, BT.709, AAC 320 kb/s). Not in git (size): it rebuilds exactly, and its frame digest is in `final/*.render.json` |
| 1080p preview (not the deliverable) | `preview/AURUM_RESEARCH_02_CLOSEST_EDGE_1080p_preview.mp4` |
| Editable project | `final/AURUM_VIDEO_02_EDITABLE.zip` (this directory, scripts and assets) |
| Script and frame-accurate map | `VIDEO_02_SCRIPT.md` |
| Strategy selection | `VIDEO_02_STRATEGY_SELECTION.md` |
| Evidence map | `VIDEO_02_EVIDENCE_MAP.md` |
| QA report | `final/VIDEO_02_QA_REPORT.md` |
| Episode 01 vs 02 | `quality_control/AURUM_VIDEO_01_VS_02_COMPARISON.mp4` |

## Build

```bash
git fetch origin claude/eager-tesla-90orqs claude/aurum-research-engine-yn3nnr   # the research, pinned
python3.12 -m venv .venv && .venv/bin/pip install numpy pillow opencv-python-headless scipy
sudo apt install ffmpeg festival festvox-us-slt-hts
.venv/bin/python scripts/evidence.py          # every figure, from git blobs at pinned commits
.venv/bin/python scripts/render.py            # the final, native 4K -> renders/aurum_research_02.mp4 (+ mix, digest)
.venv/bin/python scripts/render.py --res 1080 --audio renders/mix.wav   # a 1080p preview
.venv/bin/python scripts/export_timeline.py   # keyframe map from the scene code
.venv/bin/python scripts/qa.py final/AURUM_RESEARCH_02_CLOSEST_EDGE.mp4
.venv/bin/python scripts/write_docs.py        # script, evidence map, QA report
.venv/bin/python scripts/compare_series.py    # episode 01 vs 02
.venv/bin/python scripts/package.py           # final/AURUM_VIDEO_02_EDITABLE.zip
```

Frames are pure functions of time: a re-render is bit-identical, and the raw
frame digest is written next to each render.

## Edit

| to change | edit |
|---|---|
| Narration, captions, pauses | `project/script.json`. Figures are templates (`{dv_base}` shows, `{dv_base:speak}` says); QA rejects a typed digit |
| The voice | record `assets/audio/narration/human/<line>.wav` (48 kHz mono); the timeline, keyframes and captions follow its length |
| A figure | never by hand: `scripts/evidence.py` reads it from the research at a pinned commit |
| Scenes | `scripts/ce/scenes_a.py` (log, rule, drift, costs), `scenes_b.py` (curve, luck, lessons, verdict, end card). Keyframes are `T("<line>", <offset>)`; positions in the series' 576×1024 design space |
| Scene order, dissolves, credit lines, impact beats | `scripts/ce/compose.py` |
| Look, motion, sound | not here. That is the series design system in `../gold-sweeps/scripts/gsv`; see the style bible |

## How it uses episode 01's engine

Episode 01's files changed only by adding hooks, with every default left as
before:
- `core.py`: output resolution from `AURUM_RES`;
- `compose.py`: optional `chrome` and `credit_draw` on `Production`;
- `sound.py`: an `impacts` argument;
- `render.py`: a `loader` argument.

Episode 01 re-renders bit-identically: its raw frame digest is unchanged
(see the QA report).

## Licences and sources

- **Research:** Aurum's own milestones P808, P911 and P912 and the AREE
  inventory. Figures are read from them at pinned commits. Costs are
  assumed scenarios, and the video says so.
- **Montserrat:** SIL OFL (`../gold-sweeps/assets/fonts`).
- **Voice:** festival `cmu_us_slt_arctic_hts` (CMU ARCTIC; BSD-style, any purpose).
- **Music and effects:** synthesised by `gsv/sound.py`, seeded; no
  third-party audio.
- **The scene-2 session** is illustrative: it is labelled on screen and
  checked against the frozen rule by QA. Every other chart is drawn from
  committed backtest output.

# AURUM gold sweeps: editable production

An Aurum video that rebuilds the visual language, pacing and narrative
structure of QuantLab's gold PDH/PDL sweep video. Every frame is drawn from
code; no reference footage, audio or watermark is used in the output. The
research and its figures are QuantLab's, credited on screen and in the
narration, and marked as not independently verified by Aurum.

| deliverable | where |
|---|---|
| Final video | `final/AURUM_GOLD_SWEEPS_FINAL.mp4`: **native Ultra HD 4K, 2160×3840**, 30 fps, H.264 High (series master profile: CRF 6, veryslow, BT.709), AAC 320 kb/s 48 kHz, −16 LUFS. Not in git (size); it rebuilds exactly, and its frame digest is in `final/*.render.json` |
| 1080p preview (not the deliverable) | `preview/AURUM_GOLD_SWEEPS_1080p_preview.mp4` |
| QA report | `final/AURUM_QA_REPORT.md` |
| Shot breakdown (reference → final) | `final/AURUM_SHOT_BREAKDOWN.csv` |
| Editable project | this directory (`scripts/`, `project/`, `assets/`) |
| Reference comparison | `quality_control/AURUM_REFERENCE_COMPARISON.mp4` (local only, see below) |

## Re-render

```bash
python3.12 -m venv .venv && .venv/bin/pip install numpy pillow opencv-python-headless scipy
sudo apt install ffmpeg festival festvox-us-slt-hts      # macOS: brew install ffmpeg festival (voice: see below)
.venv/bin/python scripts/render.py                         # the final, native 4K -> renders/aurum_gold_sweeps.mp4
.venv/bin/python scripts/render.py --res 1080             # a 1080p preview
.venv/bin/python scripts/render.py --from 0 --to 12        # a stage render
.venv/bin/python scripts/render.py --still 7.5             # one frame
cp renders/aurum_gold_sweeps.mp4 final/AURUM_GOLD_SWEEPS_FINAL.mp4
.venv/bin/python scripts/export_timeline.py && .venv/bin/python scripts/qa.py && .venv/bin/python scripts/write_report.py
.venv/bin/python scripts/compare.py video                  # side by side with the reference (needs reference/reference.mp4)
```

Frames are pure functions of time, so a re-render is bit-identical; the raw
frame digest is written next to each render.

## Edit

| to change | edit |
|---|---|
| Narration wording, captions (`**bold**`) | `project/script.json` |
| Use a human voice-over | drop `assets/audio/narration/human/<cue>.wav` (48 kHz mono); timing follows it |
| Any visual, its timing or easing | `scripts/gsv/scenes.py` (opening), `scripts/gsv/scenes2.py` (the rest). Keyframes are reference times, `K(7.0)`; positions are reference pixels (576×1024) |
| Colours, fonts | `scripts/gsv/core.py` |
| Music and effects | `scripts/gsv/sound.py` |
| Promotional cuts, gaps | `scripts/gsv/timeline.py` (`REMOVED`, `MIN_GAP`) |

`project/timing_map.json` records every cue's reference and final time;
`project/animation_timeline.json` is exported from the scene code and lists
every keyframe with its frame number and source line.

## Layout

| requested | here |
|---|---|
| reference/ | `reference/` (the reference MP4, local only) |
| reference_analysis/ | measurements, storyboard, shot breakdown, animation spec, audio timeline |
| assets/fonts, audio | `assets/fonts` (Montserrat, OFL), `assets/audio/narration` |
| assets/graphics, charts | none: graphics and charts are code (`scripts/gsv/chart.py`) |
| scenes/, compositions/ | `scripts/gsv/scenes*.py`, `scripts/gsv/compose.py` |
| renders/, final/, quality_control/ | as named |
| scripts/, project/ | as named |

## Licences and sources

- **Montserrat**: SIL Open Font License, `assets/fonts/OFL-Montserrat-copyright.txt`.
- **Voice**: festival + `cmu_us_slt_arctic_hts` (CMU ARCTIC; EST-2003 / BSD-3: any purpose). macOS `say` voices
  are licensed for personal, non-commercial use and are not used.
- **Music and effects**: synthesised here, seeded; no third-party audio.
- **Charts**: illustrative, seeded paths; the reference's price data was not recovered.
- **Figures**: QuantLab's (92.1%, 85%, 15 minutes, 1,694 days, 1,351/862/745 trades, 49–51%,
  −0.069R/−0.078R/−0.052R). Not verified by Aurum.

## Local only

The reference video, frames extracted from it, the side-by-side comparison and the
comparison contact sheets reproduce QuantLab's footage. They are kept out of the
repository (`.gitignore`) and exist only on the machine that produced them.

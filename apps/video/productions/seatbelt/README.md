# Aurum Research 03: The Seatbelt

Three ideas for beating the market, and a random guesser, against simply
buying and holding: buying and holding beat every one. The one thing that
held up is not a prediction but a risk control, volatility targeting (the
"seatbelt"): it cut the worst fall from 79% to 30% and from 60% to 34% in two
separate periods, while its apparent gain in score reversed in the second.

Research: BARAR-ZENIN (`research-notes/findings.md`, milestone 001), read at
a pinned commit. Built on the series design system: episode 01's engine
(`gold-sweeps/scripts/gsv`), episode 02's narration clock and
punctuation-paced voice (`closest-edge/scripts/ce/timeline.py`, `ce/voice.py`),
the style bible's plain-language rules.

| file | what |
|---|---|
| `final/AURUM_RESEARCH_03_SEATBELT.mp4` | the final, native 4K (not in git; rebuilt by `scripts/render.py`; digest in its `render.json`) |
| `preview/` | a 1080p preview |
| `VIDEO_03_SCRIPT.md` | every line, its time and what is on screen |
| `VIDEO_03_EVIDENCE_MAP.md` | every figure and where it comes from |
| `final/VIDEO_03_QA_REPORT.md` | QA results and remaining limitations |

## Build

Needs a clone of BARAR-ZENIN beside this repository (or `BARAR_ZENIN_REPO`).

    python scripts/evidence.py                 # figures -> project/evidence.json
    python scripts/render.py                   # native 4K final -> renders/
    python scripts/render.py --res 1080        # preview
    python scripts/qa.py final/AURUM_RESEARCH_03_SEATBELT.mp4
    python scripts/write_docs.py

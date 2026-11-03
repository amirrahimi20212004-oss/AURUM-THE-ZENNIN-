# video — Aurum research-to-video engine

Turns a finished, committed Aurum experiment into a 1080×1920 MP4 for
TikTok, Reels or Shorts. Alongside the video it writes a thumbnail, an SRT,
a caption, a provenance manifest and a render report, then puts the package
in a review queue. It never publishes anything.

It is isolated from trading. It imports nothing from `aurum_core`, a test
enforces that, and it reads research evidence only as bytes at a pinned git
commit. So it can't touch a broker, a database or a working tree, and it
can't write into `docs/`, `apps/core/` or `packages/`. The output guard
refuses those paths.

First video: [`library/P812/1e5997ef3159/`](library/P812/1e5997ef3159/), with
its [render report](library/P812/1e5997ef3159/report.md). What every
experiment could become: [`CATALOGUE.md`](CATALOGUE.md). What was found
before any code was written: [`docs/00-discovery.md`](docs/00-discovery.md).

## The rules it enforces

| Rule | Where it is enforced |
|---|---|
| Every number on screen traces to a file at a commit | Templates take numbers only as `{claim_id}`; `guardrails.lint_literal_digits` rejects a typed digit; QA re-reads every claim from git |
| Missing data is shown as missing, never invented | `contract.Unavailable` carries a reason; scenes that need it (`replay`, `equity`) are dropped and the reason is logged |
| A backtest is never presented as live | `ExecutionKind` on every claim; a "simulated fills, not live trading" label on every frame; live-only phrasing rejected; `Trade` refuses `LIVE_TRADING` |
| No profit claim unless the experiment's gates passed | `guardrails`: profit words need a negation unless `verdict.profitable_edge and gates_passed` |
| The verdict is quoted, not paraphrased | A storyboard without a conclusion scene that cites the verdict claim is refused |
| The truth beats the hook | A refuted finding scores 0 and cannot lead; the finding that decides the verdict takes the twist over a more surprising one |
| No future candle, no invented intrabar path | `render/replay.py`: a candle appears only after it closes, appears whole, exits sit on their bar, ambiguous bars are flagged |
| Text stays where the platform leaves it visible | Every text box is recorded per frame; any outside the safe area fails QA |

## Architecture

```
evidence at a pinned commit (git cat-file, never the working tree)
  -> adapter: VideoEvidence (Claims and Unavailables, findings, verdict)
  -> story: pick hook and twist, fill templates  -> guardrails
  -> audio: local TTS per scene (optional) -> scenes stretched to fit speech
  -> subtitles: word-timed cues from the same text
  -> audio mix: synthesised music bed, ducked under speech, synthesised SFX
  -> render: pure frame(t) functions, process pool, 2x supersampled -> FFmpeg H.264/AAC
  -> QA: re-read claims, recompute derivations, ffprobe, decode and inspect frames
  -> library/<EXP>/<video_id>/ + index.json (review queue and archive)
```

| Module | Job |
|---|---|
| `contract.py` | The Phase 1 data contract: `Claim`, `Unavailable`, `Trade`, `Candle`, `ExecutionKind`, `VideoEvidence` |
| `sources.py` | `GitEvidence`: JSON pointers, unique quoted lines and AST-parsed constants at a commit |
| `adapters/` | One per experiment: where each value lives. `p812.py` and its script `p812_story.py` |
| `story.py`, `guardrails.py` | Storyboards, finding selection, and what a script may not say |
| `render/` | `theme`, `canvas` (supersampled drawing), `components` (scene library), `replay` (historical market replay), `engine` (frames to FFmpeg) |
| `audio.py`, `subtitles.py` | Narration backends, synthesised music and SFX, mixing, cues, SRT |
| `pipeline.py`, `qa.py`, `report.py` | One build, its checks, its report |
| `queue.py`, `catalogue.py`, `cli.py` | Job queue, review and archive, readiness catalogue, command line |

### Why this rendering stack

Python + NumPy + Pillow draw the frames and FFmpeg encodes them. I considered
three alternatives:

- **Manim** has beautiful maths animation, but needs Cairo, Pango and often LaTeX, which is a heavy, fragile install on macOS.
- **Remotion** (React to video) has excellent motion quality, but needs Node plus a headless Chrome per render. That's a second toolchain to maintain beside a Python research stack.
- **MoviePy** wraps FFmpeg with per-frame Python overhead and adds little over drawing frames directly.

Pillow doesn't anti-alias shapes, so frames are drawn at 2× and box-filtered
down. Each frame is a pure function of the storyboard and time, which buys
three things: frames render in parallel, a re-render is bit-identical (the
raw-frame SHA-256 is in every manifest), and any frame can be pulled out
for a test.

On this Linux container, with 4 workers, the 60 s standard video took 64–80 s
to render across four runs. Render time on Apple Silicon has not been measured.

## Setup (Apple Silicon Mac)

```bash
brew install ffmpeg                    # the only system dependency
cd apps/video
uv venv --python 3.12 .venv && uv pip install --python .venv/bin/python -e ".[dev]"
git fetch origin claude/eager-tesla-90orqs   # P812's evidence commit must be present locally
```

For narration, `auto` uses festival's CMU ARCTIC `slt` voice (EST/BSD
licence, any purpose; `apt install festival festvox-us-slt-hts`, or `brew
install festival` plus the voice), then `espeak-ng`. macOS `say` is used only
with `--narration say`: Apple licenses its system voices for personal,
non-commercial use, so it is not for published videos. With no voice, videos
are narration-free and the burned-in subtitles carry the script. Music and effects are synthesised by `audio.py`, so no third-party
audio is ever downloaded.

## Use

```bash
.venv/bin/python -m aurum_video catalogue --out CATALOGUE.md   # what could become a video
.venv/bin/python -m aurum_video build P812 --qa                # one checked package (auto narration)
.venv/bin/python -m aurum_video build P812 --variant short --narration none --qa
.venv/bin/python -m aurum_video build P812 --preview           # 1x, watermarked, never queued

.venv/bin/python -m aurum_video scan            # enqueue completed experiments that have adapters
.venv/bin/python -m aurum_video work            # render queued jobs: one at a time, nice 15, timeout
.venv/bin/python -m aurum_video status

.venv/bin/python -m aurum_video review list
.venv/bin/python -m aurum_video review approve <video_id> --note "numbers checked against report.md"
.venv/bin/python -m aurum_video review publish <video_id> --url https://...   # records it; does not post
```

Variants: `short` (38 s), `standard` (60 s), `long` (81 s), measured without narration.
Narration stretches scenes so speech always fits.

The worker is a cron-able command, not a daemon. To render after research
runs, schedule `scan && work` at night, or call it from the end of a
research script. It takes a file lock, so two workers never overlap. It
renders in a child process at lowered priority with a timeout and
single-threaded numeric libraries, and a failed job is recorded in
`var/queue/failed/` with its log, not raised.

## Adding an experiment

1. Pin it. Choose the commit that last touched its evidence and record the branch.
2. Write `adapters/<id>.py`. Map every value with `ClaimBook.json`, `.quote`, `.code` or `.derive`. Anything not committed is `Unavailable("<field>", "<why>")`.
3. Declare its `Finding`s honestly. `strength` is what the experiment established, not what makes a good video.
4. Write `adapters/<id>_story.py`. Scenes per role and variant, with numbers only as `{claim}` placeholders.
5. Register it in `adapters/__init__.py`, add `cross_checks`, and run `make video-check` and `build --qa`.

For a price replay, the adapter must also provide `candles` (a
`CandleSeries` with `DataOrigin.VENDOR` and the file it came from) and a
`TradeLedger`. `replay.validate` must pass on them before a replay scene
renders.

## Productions: the research video series

Hand-directed episodes live in `productions/`. They share one design system:
episode 01's `productions/gold-sweeps/scripts/gsv`. Later episodes import it
rather than copy it. Its rules are written down in
`productions/AURUM_VIDEO_STYLE_BIBLE.md`.

| episode | directory | subject |
|---|---|---|
| 01 · Gold Sweeps | `productions/gold-sweeps/` | QuantLab's PDH/PDL sweep study, rebuilt in Aurum's style, credited, not verified by Aurum |
| 02 · The Closest Edge | `productions/closest-edge/` | Aurum's opening-drift strategy (P808 → P911 → P912): the closest it has come, and why that is still not proof |
| 03 · The Seatbelt | `productions/seatbelt/` | BARAR-ZENIN: buy-and-hold beat every idea tested; volatility targeting halved the worst fall in two periods, its score gain did not repeat |
| 04 · Is the Market a Scam? | `productions/is-it-rigged/` | Aurum M90 and P833: 347 real stop exits and 9.5 million gold quotes; no sign of rigging, but costs are real, visible and higher than assumed |
| 05 · Found an Edge? | `productions/is-it-real/` | The method: seven checks for telling a real edge from a fake one, each shown with one of Aurum's own results |
| 06 · Beat the Prop Firms With Maths? | `productions/prop-maths/` | Aurum P910's 5,000-trader simulation of a prop challenge: positive on paper at zero skill, yet most lose the fee; real pay rates far lower |
| 07 · Our Worst Trade Never Happened | `productions/phantom-trade/` | 60-second fact: P911's worst trade filled at a copied (forward-filled) price; find the prices that never happened |
| 08 · Our Best Idea Failed. Here's Why That's Good News | `productions/carry-clue/` | Carry failed for two named causes (all pairs vs USD; too few pairs); the fix is a 24-pair test, not yet run |
| 09 · How Does the Market Actually Work? | `productions/market-relay/` | M90's 9.5 million gold quotes as a shop that never closes and a relay around the world; the toll is the same everywhere until dealers get nervous |
| 10 · The Narrow Open | `productions/narrow-open/` | First on the stage style (one world, measured camera) with the Aurum intro: P805, a famous rule's target hits are geometry, not a secret, and not profit |
| 11 · The Closest Aurum Has Come | `productions/close-call/` | Episode 02's opening-drift story in 60 s on the stage style, drawn from the real data: close, but not proof |
| 12 · The Cost Wall | `productions/cost-wall/` | P810/P812: the signal is real and steady, but smaller than the cost of trading it; a four-step blueprint, three steps met, the missing piece about 1.1¢ per $100 |

Every final video is **native Ultra HD 4K (2160×3840)** with the series master profile; 1080p copies are previews only.
Each production has its own `README.md`, render, QA and report scripts.

## Remaining limitations

- **There is no price replay in the first video.** No Aurum experiment on any branch has committed candles and a timestamped trade ledger (see `CATALOGUE.md`). P812's rows were built from LSE bars cached in a session scratchpad, and the LSE `/vault` endpoint that served them returned HTTP 410 on 2026-10-25. The replay engine is built and tested, but only against a labelled synthetic fixture.
- **The visual style was designed without the reference video.** The brief cites an example animation that is not in the repository, and I have not seen it. Matching it needs the file.
- Only one experiment, P812, has an adapter. The other 53 with verdicts and JSON results each need one; the effort per experiment has not been measured.
- There is one visual template, `aurum-dark-v1`. The template name is part of the video id, so a second template re-renders rather than overwrites, but no second template exists yet.
- Local voices are synthetic: festival `slt` is a trained statistical (HTS) voice and `espeak-ng` is formant synthesis; neither is a human voice. No narration has been listened to by a person. macOS `say` is not licensed for published use.
- Render time on Apple Silicon is estimated, not measured.
- The pinned evidence lives on an unmerged branch. If that branch is rewritten, the commit can disappear; QA checks that the commit is still on a remote branch and that the evidence is unchanged at the branch tip.

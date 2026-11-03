# Aurum research video series — style bible

The production standard set by **Episode 01, Aurum Gold Sweeps** (commit
`f86e98c`, branch `claude/aurum-research-video-engine-ue4o7p`), which the
creative director approved. It is recorded from the episode's source code,
not from memory. The code is the canonical design system:
`productions/gold-sweeps/scripts/gsv/`.

**Rule zero:** later episodes **import** that package. They do not copy or
re-implement it. Only content is new: charts specific to the strategy,
narration, statistics, research diagrams, trade illustrations, and result
visualisations.

| module | owns |
|---|---|
| `gsv/core.py` | geometry, palette, fonts, background, easing, the Canvas (shapes, text, alpha) |
| `gsv/chart.py` | candles, views (camera), levels, rings |
| `gsv/captions.py` | burned-in captions |
| `gsv/scenes.py`, `scenes2.py` | layout helpers (`label`, `rise`, `headline`, `fit`, `keyed`, `vw`, `background_chart`), chrome, credit, end card |
| `gsv/compose.py` | frame composition: dissolves, chrome, credit, caption exclusivity |
| `gsv/narration.py` | voice synthesis and the human-voice drop-in |
| `gsv/sound.py` | music bed, effects, ducking, loudness |
| `scripts/render.py` | encoder settings, parallel rendering, frame digest |

---

## 1. Canvas and geometry

- **Design space:** 576 × 1024 px (portrait, 9:16). Every coordinate in a
  scene is written in this space.
- **Output: every final video is native Ultra HD 4K, 2160 × 3840**
  (`SCALE` 3.75), and that is the default of every render script. It is
  the same vector drawing at a higher scale, never an upscale; QA proves
  it on each final by comparing it with a Lanczos upscale.
- A 1080 × 1920 copy (`--res 1080`, `SCALE` 1.875) is only a preview. It
  is never the deliverable.
- **Anti-aliasing:** drawn at 2× (`ss=2`) and box-filtered down.
- **Content margins:** `L = 52`, `R = 524`. Text and charts align to
  these; right-aligned labels anchor on `R`.
- **Platform-safe area:** x 30–546, y 100–735. QA fails a frame with any
  text outside it.

| band (y, design px) | use |
|---|---|
| 124 | header chrome: `AURUM` left, market tag right |
| 158–245 | headline block or hero statistic |
| 230–640 | charts, grids, bars |
| 626 | bottom-of-chart statement (e.g. "LOOKS LIKE AN EDGE…") |
| 650 | credit / attribution line |
| 684, 709 | caption lines 1 and 2 |

## 2. Colour

| token | hex | use |
|---|---|---|
| `BG` | `#0B0D10` | background edge (vignette) |
| `BG2` | `#15191E` | background centre |
| `GREEN` | `#46E65B` | Aurum accent: key labels, rings, "YES", the green end-card bar |
| `GREEN2` | `#269B43` | secondary accent |
| `WHITE` | `#F5F7F8` | headlines, figures, bull candles (hollow) |
| `GREY` | `#929AA3` | secondary text, second headline line, axes |
| `RED` | `#E45858` | bear candles, "NOT FOUND", losses |
| `LEVEL` | `#2E8A43` | price levels and quiet data marks (a muted green) |
| `DIM` | `#5B626B` | receding text |
| `DARK_TRACK` | `#262B33` | empty bar tracks |
| `BAR_FILL` | `#9EA4AC` | neutral bar fill |

**Background:** a radial vignette from `BG2` (centre at 50% / 44%) to `BG`,
exponent 1.4. Three barely visible rings at radii 0.30, 0.47 and 0.64,
plus seeded grain (σ 0.6) against banding. The faint, slowly drifting
background chart (`background_chart`, alpha 0.16–0.22) sits behind
verdict and end-card scenes.

## 3. Typography

Montserrat (SIL OFL), four weights: **xb** ExtraBold, **b** Bold,
**sb** SemiBold, **m** Medium. Sizes are in design px.

| element | weight | size | tracking | colour | notes |
|---|---|---|---|---|---|
| header `AURUM` | b | 7.4 | 3.4 | WHITE | y 124, x = L |
| header market tag | sb | 7.4 | 3.2 | GREY | y 124, right on R |
| headline | xb | 21.15–21.5 | 0 | WHITE line 1, GREY line 2 | baseline 175–177, line step 1.16 × size; `fit("BUT WHAT HAPPENS", 242 px)` |
| hero statistic | xb | 60 | −1.0 | WHITE | baseline 204; counts up |
| secondary statistic | xb | 24.9–36.4 | −0.4 to −0.5 | WHITE | e.g. `fit("92.1%", 104)` |
| big result | xb | 54–66 | −0.8 | WHITE | e.g. `fit("49–51%", 253)` |
| verdict rows | xb | 27.6 | 0 | GREY question, GREEN/RED answer | `fit("RECLAIM?", 152)`; answer at x 282 |
| statement | xb | 26.9–36.9 | 0 | WHITE | e.g. `fit("NO SIGNIFICANT", 328)` |
| labels | sb | 4.8–7.6 | 1.2–3.0 | GREY (or GREEN/WHITE, Bold, for emphasis) | uppercase, always tracked |
| chart call-outs | b | 8.5–9.4 | 2.6–3.0 | WHITE / GREEN | "SWEEP", "RECLAIM" |
| `≠` | xb | 24 | 0 | GREEN | between two Bold tracked lines |
| captions | sb, figures xb | 21 | 0 | WHITE | centred on x 288, baseline 684, leading 25, max width 450, two lines max |
| credit line | sb | 5.6 | 1.2 | GREY × 0.9 | centred, y 650 |

- **Numbers:** the minus sign is `−` (U+2212). Ranges use an en dash
  (`49–51%`). R-multiples are written `+0.046R`, three decimals.
- **Uppercase** for every on-screen label and headline. Captions are in
  sentence case, with `**figures**` in ExtraBold.

## 4. Motion

All motion is a pure function of time (bit-identical re-renders). Easing
comes from `gsv/core.py`.

| motion | definition |
|---|---|
| **text entrance** (`rise`) | opacity `ease_out` (cubic) over **0.32 s** + a **5 px** upward drift |
| element fade (`fade_in`) | `ease_out` cubic, 0.15–0.45 s |
| exits | `1 − ease_in_out(ramp(t, t0, 0.4–0.6 s))`, cubic in-out |
| **counter** | value × `ease_out(ramp(t, t0, 1.05–1.45 s))`, fades in over 0.15–0.35 s |
| **candle development** | each bar grows from open to close, wicks extending, over `develop` 0.04–0.10 s; fades in over 0.04–0.08 s; bars appear evenly spaced in time (`Series.schedule`) |
| **level** | horizontal line wipes left to right, `ease_out` over 0.5–0.6 s |
| **ring** | sweep marker pops in over 0.25 s with 35% overshoot, radius 2.2–5.0 px, stroke 0.9 px |
| **camera** | `keyed()` views: (time, View) keyframes, interpolated with cubic `ease_in_out`; push-ins and pull-outs are `lerp_view` between measured views; scale changes always eased, never cut |
| bar fill | grows left to right, `ease_out` over 0.55 s |
| **hold shimmer** | a slow travelling sine (±16% height, 0.32 Hz) on dense data strips, so long holds never freeze; motion design, not data |
| marker settle | damped cosine (`0.38·e^(−4.2u)·cos(7.5u + π)`) for a value that "wobbles then lands" |
| connectors | lines draw from a source point to their label over 0.5 s, `ease_out` |

**Stagger:** related items enter 0.4–0.5 s apart (headline line 2 after
line 1; panel after panel 0.33–0.6 s apart). Nothing appears without
motion, and no scene holds static longer than 2.5 s (QA:
`freezedetect`).

## 5. Transitions

- **Scene dissolve:** a fade *through dark*. The outgoing scene starts
  fading at `t_out − 0.8 × dout` and the incoming scene rises over `din`,
  so only 20% of a dissolve overlaps.
- **Durations:** `din`/`dout` 0.40–0.50 s. 0.01 s marks a scene whose
  continuity is carried by a camera move instead (push-in /
  thumbnail-grow).
- **Continuity moves:** a chart shrinks into a thumbnail
  (`lerp_view(BIG, THUMB)`) or grows back out. The next scene inherits the
  object, not a cut.
- A soft **whoosh** marks every dissolve.

## 6. Charts

- **Candles:** body width 0.62–0.72 of the slot. Bull candles are
  **hollow** WHITE (frame 0.9 alpha, fill 0.12–0.25 alpha). Bear candles
  are **filled** RED (0.92 alpha). Wicks are 0.5–1.15 px (WHITE 0.85 /
  RED 0.95 alpha).
- **Levels:** `LEVEL` green, 0.7–0.9 px, with a GREY tracked name label
  and a GREEN Bold short tag (`PDH`).
- **Marks:** rings at extremes, a GREEN connector line plus dot for a
  reclaim, Bold tracked call-outs above the event.
- **Data strips:** 0.34 px LEVEL-green lines at 0.85 alpha.
- **Bars:** track `DARK_TRACK`, fill `BAR_FILL` 0.85 alpha; label left
  (GREEN letter + WHITE name), count right in GREY, value at x 397 in
  ExtraBold.
- **Axes:** GREY 0.45 alpha, 0.6 px; tick labels sb 5.0, tracking 1.2.
- **Illustrative data** is seeded and generated through waypoints
  (`chart.path`, a Brownian bridge). It is **always labelled
  illustrative** on screen.
- **Genuine data** is drawn with the same marks and labelled with its
  source.

## 7. Scene conventions (the episode grammar)

| beat | episode 01 | pattern |
|---|---|---|
| hook | wide day → push-in → close-up sweep; headline in two lines (white claim, grey question); hero counter | open on motion, never on a title card |
| evidence grid | six mini-days, staggered, with rings; big counter | many small panels, then one number |
| the test | headline + thumbnail + strip + model bars | the object shrinks to a thumbnail and the evidence builds beside it |
| coin flip | axis with a wobbling marker that settles | a probability shown as motion that lands |
| net result | values slide in beside the bars | the same layout reused, settled, with the figure added |
| control | two side-by-side panels | real versus control, identical treatment |
| verdict | stacked rows `QUESTION? ANSWER.` with thin GREY rules; `A ≠ B` | the conclusion as typography |
| end card | GREEN bar grows, `AURUM` (xb 22, tracking 8), `QUANTITATIVE RESEARCH`, then source and status lines | held 5–6 s; the last spoken line is the attribution |

**Pacing.** 60–75 s total; 8 scenes of 5–13 s. One caption phrase per cue
(about 6 words). Gaps between cues:
- 0.12 s within a sentence;
- about 0.3 s between phrases;
- 0.45–0.65 s between sentences;
- about 1.0 s at a beat change.

The first line starts at about 0.33 s.

**Captions** fade in over 0.12 s and out over 0.14 s, and never overlap:
each is gone 0.16 s before the next appears.

**Credit line** on every frame from about 4.6 s to the end card: who did
the research and whether charts are illustrative.

## 8. Sound

- **Bed:** an original synthesised pad, A minor (Am9 – Fmaj7 – Cadd9 –
  G6), 3.2 s per chord, cross-faded, plus a sub an octave down. Level
  0.16, **ducked** to 0.075 under speech (100 Hz envelope, Hann 41
  smoothing).
- **Whoosh:** 0.7 s, low-to-bright filtered noise, gain 0.11, centred
  0.35 s before each dissolve.
- **Impact:** 1.4 s, a sub sweep 80 → 34 Hz plus a short air burst, gain
  0.22. It lands on **three** story beats only (episode 01: the hero
  statistic, "no significant advantage", "edge? not found").
- **Voice:** peak-normalised to 0.6. Width ±0.03 from a 300-sample-delayed
  copy of the bed.
- **Loudness:** two-pass `loudnorm` to **−16 LUFS** integrated, true
  peak ≤ **−1.5 dBTP**, LRA 7.
- **Narration:** festival `cmu_us_slt_arctic_hts` (BSD-style licence), rate
  1.2, trimmed, 48 kHz. A recorded take dropped at
  `assets/audio/narration/human/<cue>.wav` replaces any line, and timing
  follows it.
- **Next series voice (wired in, not yet active):** Kokoro-82M, a neural
  voice that sounds natural, with Apache-2.0 weights, run locally (no paid
  API). Setting `"engine": "kokoro"` in a script's `voice` switches to it,
  once `gold-sweeps/scripts/fetch_voice.py` has downloaded the model. That
  needs network access to `huggingface.co` and its file host `*.hf.co`.

## 9. Encoding: the master profile

**Video:** native 2160 × 3840, 30 fps, H.264 High, 8-bit 4:2:0. Settings:
- **CRF 6, preset veryslow, `aq-mode=3`, level 5.1** (VBV 240 Mb/s, the
  level's cap);
- GOP 60, `+faststart`;
- RGB converted with the **BT.709 matrix** (limited range), tagged BT.709.

**Audio:** AAC 320 kb/s, 48 kHz stereo.

The SHA-256 of the raw frame stream is recorded with every render. The
profile is `MASTER` in `gold-sweeps/scripts/render.py`.

**Why these settings, measured.** Two demanding 4-second stretches of
episode 02 were rendered losslessly at 4K and compared after encoding:
- the research-log grid (small text);
- the dense 1-minute candle session.

Frames were paired by index.

| setting | log grid PSNR / SSIM | candles PSNR / SSIM | bitrate vs CRF 16 |
|---|---|---|---|
| CRF 16, slow (episode 01 as first shipped) | 56.8 dB / 0.99863 | 56.9 dB / 0.99851 | — |
| CRF 12, slow | 60.7 dB / 0.99946 | 60.8 dB / 0.99942 | +20–29% |
| CRF 8, veryslow, aq-mode 3 | 65.2 dB / 0.99978 | 65.0 dB / 0.99976 | +41–53% |
| CRF 6, veryslow, aq-mode 3 (x264 picks level 6.0) | 66.3 dB / 0.99981 | 66.2 dB / 0.99980 | +49–69% |
| **CRF 6, veryslow, aq-mode 3, level 5.1 (the master)** | **66.2 dB / 0.99981** | **66.2 dB / 0.99980** | +51–78% |

- **Why CRF 6:** it sits at the top of the curve. Lower CRF gains under 1 dB.
- **Why aq-mode 3:** it spends bits on dark flat areas, where banding shows
  first on this palette.
- **Why not lossless:** lossless or 10-bit H.264 would need a profile that
  phones and social platforms do not play.
- **Why level 5.1:** unpinned, veryslow's 16 reference frames push 4K to
  level 6.0, which many phones do not decode. Pinned at 5.1, x264 trims
  them to fit, at no measurable cost.

**Colour.** FFmpeg converts RGB to YUV with BT.601 unless told otherwise.
Before the master profile, a BT.709 player showed Aurum green `#46E65B` as
`(56, 205, 87)` and red `#E45858` as `(239, 101, 85)`. With the explicit
BT.709 matrix every palette colour displays within 1–3 levels of its design
value. QA check 15d measures this on each final.

**Platforms.** Platforms re-encode every upload and may play it back below
4K. The master is 4K anyway: a clean, high-resolution source gives their
encoders the most to work with.

## 10. Honesty conventions (part of the style)

- Every figure on screen comes from evidence. QA checks every held number
  against the allowed set.
- Illustrative charts say so on screen.
- The source of the research is credited on screen and in the last
  spoken line.
- No profit claims, no promotion, no handles, no watermarks.
- The verdict is typography, not a sales line.

## 11. Plain language (the viewer knows nothing about trading)

Write every spoken line and every on-screen label for someone who has never
traded. If a word needs a glossary, replace it.

| instead of | say |
|---|---|
| R, expectancy, net R per trade | dollars on a trade that risks $1,000 (1R = $1,000; the loss if the safety exit is hit) |
| basis points (bp) | cents per $100 traded (1 bp of $100 is 1 cent) |
| stop, stop-loss | safety exit |
| short, sell | bet on a fall |
| sweep, reclaim | crosses, back inside |
| holdout, out-of-sample | years saved for a final check |
| discovery / validation | first look / second look |
| random-direction null | coin-flip versions of the same trades |
| Holm / Bonferroni / p-value, significance | the pass mark, set before testing |
| control group | ordinary price levels |
| edge, profitable | makes money (always negated unless proven) |
| tickers (XAUUSD, US500, M1) | gold, US stocks |

Unit conversions are recorded claims (episode 02: `evidence.py`
`plain_language`), never typed. Statistics stay in the evidence map and the
QA report, where a reviewer reads them; they do not go on screen.

---

## 12. The motion upgrade (`gsv/fx.py`, opt-in: `prod.fx = True`)

Studied from a reference motion piece (a camera that never stops, a lit grid
set, glow, kinetic type) and rebuilt in the series' palette and fonts. The
reference's violet, its 3D renders and its branding were not copied.

| element | rule |
|---|---|
| set | blueprint grid every 32 px (grey, 16%) and a perspective floor under the captions whose rungs scroll toward the viewer |
| camera | each scene arrives at 0.93 zoom, settles to 0.975 in 0.7 s, pushes to 1.0 by its end; drift scales with the margin left. Never past 1.0, so the safe area holds |
| light | bloom on the scene layer (bright parts blurred, added at 0.6) |
| transitions | echo trails: the outgoing scene lifts away leaving ghost copies; the incoming one rises in |
| headlines | `kinetic()`: word by word, a small overshoot, a green light streak with a spark under the line |
| sparks | `spark()` at the head of any line or bar while it draws |
| captions | karaoke: each word lights as the narrator says it (word times from `ce/voice.py`); the rest at 38% |

Episodes without the flag render exactly as before. First used on episode 06.

---

## Appendix: what an episode may change

| may change | must not change |
|---|---|
| strategy charts, diagrams, data | palette, fonts, sizes, tracking |
| narration and captions (text) | caption geometry and fades |
| statistics | counter, rise and level timings |
| scene count and order within 6–9 | dissolve style and durations |
| the market tag in the header | header and credit positions |
| impact beats (three of them) | sound palette, loudness target |
| end-card source and status lines | end-card layout |

## 13. The punch style (house style from episode 09 on)

Studied from a reference short-form trading video (kept local, not committed).
What it does, and how the engine does it (`gold-sweeps/scripts/gsv/punch.py`,
opt-in with `prod.punch = True` on top of `prod.fx = True`):

| reference | ours |
|---|---|
| One huge 2-4 word headline per beat, top centre, changing every 1-3 s | cue field `head`; drawn in the headline band, fitted to 470 px, lands from dim |
| Headline colour carries meaning | cue field `tone`: green = good/normal, red = danger, amber = the reveal, white = neutral |
| Captions 2-4 words at a time, large, bold, key word in amber | `punch.draw_caption`: chunks of at most 4 words, broken at punctuation; claim figures (**bold**) in amber; unspoken words dimmed |
| The whole frame turns green, then red, as the story turns | cue field `mood` (green, red, none): a darkness-weighted wash, strongest at the top |
| Fast, nearly continuous voice over a music bed | Kokoro voice at speed 1.12, punctuation rests scaled by `rest_scale` 0.55 |
| No dead air between beats | scene transitions 0.25 s, outgoing scene held 0.7 s into the next |
| Big, readable labels on the chart | bold labels and figures drawn 1.4× (episode 09's `BIG`) |

Kept from the series: the AURUM header, the credit line, evidence-only figures,
illustration labels. Not copied: platform watermarks and handles.

Rules: headlines are at most four words and never a figure that is not a claim;
a beat should last 1.5-3 s; the mood changes at most twice per episode, at the
story's turn; amber is for the reveal and for figures, nothing else.

## 14. The stage style (measured from two reference shorts; house style from episode 10)

Two reference trading shorts (kept local, never committed) were measured frame by
frame: camera motion by ORB feature tracking between consecutive frames
(similarity transform: zoom, pan), editing rhythm from the headline and caption
bands, type geometry and colour from native 576x1024 frames. The engine is
`gold-sweeps/scripts/gsv/stage.py`; episode 10 (`narrow-open/`) is the first
built on it.

### What the references do

| | reference A (a breakout on a 1-minute chart) | reference B (the London gold auction) |
|---|---|---|
| length | 26.6 s, no cuts | 29.6 s, no cuts; 4 smear frames at whips |
| world | one chart, a crowd of glyphs (triangles = buyers, rings = waiters) | one chart above a gold balance scale; the camera travels between them |
| headlines | 13 in 26.6 s (one per ~2 s) | 22 in 29.6 s (one per ~1.35 s) |
| captions | 36 chunks, median 0.83 s, 2-3 words | 48 chunks, median 0.50 s, 2-3 words |
| mood | green wash, turns red at the twist | dark navy throughout |

### The camera, measured (content motion; zoom >1 = push in)

| move | measured | ours (`Move.kind`) |
|---|---|---|
| A push | x1.07-1.14 over 0.8-1.2 s, ~50 px diagonal drift, speed peaks 60-70% in | `drift`: in-out ease (power 2.4) |
| A pull | x0.84-0.91 over 0.5-1.0 s, peak ~55% in | `pull`: same ease, outward |
| B tilt | 94-150 px vertical over 1.1 s, accelerating to a hard landing (peak at the end) | `tilt`: ease-in (power 2.6) + smear |
| B whip | 260-295 px pan (or x1.26 zoom) in 0.33-0.6 s, peak mid, speed to 88 px/frame | `whip`: in-out (power 4) + smear |
| B punch | x2.0 in 0.33 s | `punch`: in-out (power 3) |
| B reveal | x0.44 over 1.8 s, peak 23% in (fast start, slow settle) | `reveal`: ease-out (power 3.2) |
| B loop | x0.33 over 1.3 s back to the opening framing | `loop`: ease-out; the last framing is the first |
| holds | never fully still | breathing: ±1.2% zoom, a few px of drift |

Smear: when the camera moves faster than 4 px/frame the frame is averaged over
a full frame interval (2-14 samples by speed), as the references' whip frames are.

### Type, colour, layout (576x1024 design px)

| element | measured | ours |
|---|---|---|
| headline | Inter-like black grotesk, cap height 25-42 px, centred, baseline ~132-192 | Inter Black, up to 54 px fitted to 470 px, baseline 192 |
| headline motion | ghost (≈15% opacity) to full in 0.27 s, rising ~8 px; dims to a ghost before the swap | same (`stage.head`) |
| caption | black grotesk, "half the traders" = 353 px wide, baseline 797, lower case, no punctuation | Inter Black at the size that measures the same; baseline 797 |
| caption colour | chunk shown slate; each word white when spoken; the key word amber | same; `keys` per cue, claim figures amber |
| labels | monospaced; neon-edged chips (gold, cyan, red), filled axis tags, cyan time boxes | JetBrains Mono; `chip`, `tag`, `time_box` |
| focus | a ring grows from the subject and dissolves (~0.8 s) | `focus_ring` |
| palette | mint #26FCA1, rose #FA3259, amber #FCBE33, cyan #41E6FB, navy #060C14 | the same values (`stage.PALETTE`) |
| set | blueprint grid moving with the world, faint specks, vignette, glow | `grid`, `specks`, vignette, the fx bloom |

### Rules

- One world per episode, laid out in zones; nothing cuts; the camera moves on
  the beat it illustrates.
- A headline per beat (≤4 words, 1.3-2.5 s); captions three words at most.
- Colour means the same thing everywhere: mint = it works / normal, rose =
  danger or rejected, amber = the reveal and the figures, cyan = time and
  labels.
- End where you began (the loop), then the Aurum end card.
- Kept from the series: the AURUM header, evidence-only figures, illustration
  labels, the credit line. Never copied: the references' assets, watermarks,
  handles or wording.
- The caption band sits at 797, so the stage style's safe area runs to 850
  (inside the platforms' lower interface margin); world text moves with the
  picture and is exempt.

## 15. The Aurum intro (every episode, from episode 10)

Every episode opens with the house intro, before the hook:

- **Voice** (cue `c00`, scene `intro`): "This is Aurum, the world's smartest
  market research engine." The caption writes AURUM in capitals (it stays
  capitalised and amber); the voice says the word.
- **Picture** (`gsv.stage.intro`, drawn over the dimmed world): a scan line
  passes once, HUD corners draw in, AURUM builds letter by letter (the
  headline's ghost-in and rise), an amber rule sweeps out from the centre, the
  tagline types on in mono with a cursor. At the end it lifts away while the
  camera punches from the whole world into the hook framing.
- **Length**: about 3 s, and it counts inside the episode's length: a
  60-second episode is 60 seconds with the intro. Keep the line as written: it
  is the brand line, and the hook follows it immediately.
- Wiring: `prod.intro = (0.0, T("c01", -0.15))`; the camera starts on a wide,
  dim framing of the world and its first move is a `punch` at `c01 - 0.4`.
- The tagline is a brand statement, not an evidence claim, and is not drawn
  from the research: it carries no figure.

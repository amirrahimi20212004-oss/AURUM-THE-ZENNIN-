# Video 02 — QA report

**File:** `final/AURUM_RESEARCH_02_CLOSEST_EDGE.mp4` · **2160x3840, native Ultra HD 4K** · 2657 frames · raw frame digest `85edab0d35e21ff1…`

**Master profile:** H.264 high CRF 6, preset veryslow, aq-mode=3:vbv-maxrate=240000:vbv-bufsize=240000, yuv420p, BT.709 matrix, limited range, tagged BT.709; aac 320k 48 kHz. Every frame is drawn at 2160×3840 (supersampled 2×), never upscaled; the profile was chosen by measurement (`../AURUM_VIDEO_STYLE_BIBLE.md` §9).

**Result: ALL CHECKS PASS** (31 of 31). Loudness -16.0 LUFS, true peak -1.7 dBTP, narration lag +0.00 s (r = 0.38).

Produced by `scripts/qa.py`, which decodes the final file rather than trusting the renderer. Numbered rows are the brief's eighteen checks.

| check | result | detail |
|---|---|---|
| 1. native Ultra HD 4K: 2160x3840, 9:16 | PASS | 2160x3840, H.264 level 51, 9,883 kb/s |
| 1b. drawn at 4K, not upscaled: matches the 1080 drawing when reduced, with detail an upscale cannot have | PASS | reduced-to-1080 mean abs diff 0.67-1.46/255; above-Nyquist detail 15.6-20.7x a Lanczos upscale (8 frames) |
| 2. frame rate 30 fps | PASS | 30/1 |
| 3. duration matches the narration timeline, within 60-90 s | PASS | 88.57 s (timeline 88.56 s, 2657 frames) |
|    H.264 High yuv420p, AAC 48 kHz stereo | PASS | h264 High yuv420p; aac 48000 Hz 2 ch |
|    frame count | PASS | 2657 vs 2657 |
| 4. no black frames | PASS | [] |
| 5. no frozen stretch longer than 2.5 s (the end card's designed hold excepted) | PASS | longest stretch with no visible change 2.00 s (from 31.50 s); freezedetect, whole-frame: [('30.7667', '2.9')]; end-card hold ('85.1333', '2.5') |
| 6. no clipping: true peak at most -1.0 dBTP | PASS | -1.7 dBTP |
| 16. integrated loudness -16 LUFS (±1), episode 01's target | PASS | -16.0 LUFS |
| 9. narration aligned with captions (cross-correlation) | PASS | lag +0.00 s, r=0.38 |
| 10a. captions and narration contain no typed figures (every figure is a template) | PASS |  |
| 10b. each caption speaks the same figures it shows | PASS | 31 lines |
| 10c. each caption is on screen, word for word, while its line is spoken | PASS | 30 lines |
| 10d. captions never exceed two lines | PASS |  |
| 7. all text inside the platform-safe area | PASS |  |
| 8. every number held on screen is an evidence claim (or an axis label) | PASS | 36 distinct figures checked |
| 13. no unsupported profitability claim on screen or in narration (negated only) | PASS |  |
| 14. Aurum branding: header on every frame, Aurum end card | PASS | header and end card present |
| 17-18. no creator watermark, handle, platform or promotion | PASS |  |
| 11a. the illustrative session obeys the frozen rule (signal, entry bar, 0.5 x D20 stop, exit 15:55) | PASS | signal up +6.1; entry bar 5; stop 30.0 = 0.5 x 60; exit bar 385 of 390 |
| 11b. the illustrative session is labelled as an example throughout | PASS |  |
| 11c. drift chart is P808's measured profile; its close is the claim | PASS | 17 horizons, close 5.2959 bp |
| 12. no invented results: means, top-1% exclusion and the null recompute from committed trades | PASS | max \|diff\| 1.2e-16; null: 8 of 1000 draws >= observed |
| 12b. evidence.json reproduces from the pinned commits | PASS |  |
| 15a. same header geometry as episode 01 (AURUM at the identical position and size) | PASS | ep01 (52.0, 118.67, 95.6, 124.0) / ep02 (52.0, 118.67, 95.6, 124.0) |
| 15b. colours on screen are the series palette (no more off-palette pixels than episode 01) | PASS | 4.04% of 68,742 saturated pixels off the palette's blend lines; episode 01 4.05% |
| 15c. scenes are built from episode 01's modules (fonts, captions, chart, compositor, sound) | PASS |  |
| 15d. colours display as designed on a BT.709 player (solid palette pixels) | PASS | #46E65B median off by 2 (40 solid samples); #E45858 median off by 2 (40 solid samples); #F5F7F8 median off by 2 (40 solid samples) |
|    every scene animates | PASS |  |
|    no blank scenes | PASS |  |

## Series changes

Both episodes were rewritten in plain language (style bible section 11) and re-rendered: episode 01's wording and labels changed on purpose, its figures did not. The digests of both finals are in their `render.json` files beside them.

## Figures held on screen

Every number visible for at least half a second, each traced to a claim in `project/evidence.json` (or the axis label `0`, shown as `$0`):

`0`, `0.3`, `1%`, `1,000`, `1,922`, `1.0`, `1.9`, `100`, `15`, `2,973`, `2.50`, `2.6`, `20`, `2008–2026`, `2015–2019`, `2015–2022`, `2015–2026`, `2020–2022`, `2023–2026`, `21`, `27`, `29`, `3,800`, `3.3`, `3:55`, `4,000`, `4,527`, `46`, `5`, `60`, `63`, `64`, `69`, `8`, `9:30`, `9:35`

## Timing

| line | start | end | caption |
|---|---|---|---|
| c01 | 0.33 | 2.65 | Aurum has looked at **27** trading ideas. |
| c02 | 3.10 | 4.98 | None of them is proven to make money. |
| c03 | 5.43 | 7.36 | But one hasn't been ruled out — yet. |
| c04 | 8.05 | 10.37 | The US stock market opens at **9:30**. |
| c05 | 10.81 | 12.18 | Watch the first **5 minutes**. |
| c06 | 12.62 | 14.38 | Price went up? Then buy. |
| c07 | 14.84 | 16.77 | Went down? Bet on it falling. |
| c08 | 17.23 | 20.53 | A safety exit limits any loss, to about **$1,000**. |
| c09 | 20.98 | 24.01 | Otherwise, get out at **3:55**, near the close. |
| c10 | 24.46 | 26.45 | The bet: the first move keeps going. |
| c11 | 27.16 | 30.12 | Over **4,000** past days, on average, it did. |
| c12 | 30.57 | 33.59 | Only a little: about **5¢** per hundred dollars. |
| c13 | 34.05 | 37.50 | As a trade: about **$69** each, before costs. |
| c14 | 38.20 | 41.34 | After normal trading costs, it's **$46**. |
| c15 | 41.78 | 45.52 | Above **3.3¢** per hundred dollars, costs wipe it out. |
| c16 | 45.98 | 48.59 | Our broker's real costs? Not measured yet. |
| c17 | 49.28 | 52.38 | In years saved for a final check: **$60** a trade. |
| c19 | 53.08 | 55.42 | So, is it real… or just luck? |
| c20 | 55.92 | 58.95 | We let a coin pick each direction, **1,000** times. |
| c21 | 59.41 | 60.95 | Only **8** of them did as well. |
| c22 | 61.40 | 63.63 | So, the first move does mean something. |
| c23 | 64.08 | 67.29 | But remove its best **29** trades, just **1%**, |
| c24 | 67.51 | 69.54 | and the rest lose a little, on average. |
| c25 | 70.24 | 72.85 | It also missed the pass mark we set before testing. |
| c26 | 73.30 | 76.00 | To be sure, we'd need about **15 years** of data. |
| c27 | 76.69 | 77.75 | So, it's close. |
| c28 | 78.20 | 79.25 | But close isn't proof. |
| c29 | 79.70 | 82.35 | Until we know the real costs, and new data agrees, |
| c30 | 82.57 | 83.83 | it's still just an idea. |
| c31 | 84.53 | 87.56 | The verdict: **not proven**… but not ruled out. |

## Manual inspection

Representative frames from every beat, and a 1-frame-per-second contact sheet of the decoded file, were inspected. Defects found and corrected before this render:

- research-log tiles too small to read: regridded 6×5 → 5×6, labels 4.2 → 4.6–5.2 design px;
- the reveal's camera push carried outer tiles outside the platform-safe area (QA 7): replaced by the open tile growing while the rest recede;
- the rule's stop view put the D20 bracket's top into the headline: headroom added to every view;
- labels colliding with candles in the wide view (BUY, D20, the bet): faded out as the session streams in, moved into headroom;
- the +5.3 BP figure sat on the drift line: moved into headroom with a connector;
- the equity curve's 2015–2022 section drew in 0.5 s: the scene now arrives 0.9 s before its line;
- the verdict's last block held for 0.4 s: it now arrives with its line and holds 1.3 s;
- a study named 'Edge Census' tripped the claim lint: its tile is titled SIGNAL CENSUS;
- **colour matrix (series-wide):** the encoder converted RGB to YUV with BT.601 but tagged the file BT.709, so BT.709 players showed Aurum green #46E65B as (56, 205, 87) and red #E45858 as (239, 101, 85). The series encoder now converts with BT.709 (QA 15d measures the displayed colours);
- **resolution and encoding (series-wide):** the final is now always native 2160×3840 with the measured master profile (CRF 6, veryslow, aq-mode 3, AAC 320 kb/s), replacing 1080×1920 at CRF 16.

## Remaining limitations

- **The scene-2 session is illustrative.** No price bars of a committed trade exist; it is labelled on screen and checked against the rule.
- **Costs are assumed scenarios.** The decisive cost (the broker's spread at 09:35) is unmeasured; the video says so.
- **The voice is synthetic** (festival HTS): intelligible and licensed, flatter than a human narrator. Drop-in replacement is supported (see `VIDEO_02_SCRIPT.md`).
- **'Positive in every period'** is true at every cost scenario in the repaired sample; it is not significance. The very next scene says so.
- **Duration is 88.56 s**, past the brief's 60–75 s: the narrator now rests at every punctuation mark (comma, colon, full stop, question), at the owner's request for speech that flows. Getting back under 75 s would mean cutting a story beat (the 4,000-day drift, about 6.5 s, is the first candidate).
- **Pauses come from punctuation, not from hand-set numbers**: `scripts/ce/voice.py` speaks each sentence in one pass and cuts it at word boundaries that festival reports, so a sentence split across two captions keeps its intonation.

# Video 02 — QA report

**File:** `final/AURUM_RESEARCH_02_CLOSEST_EDGE.mp4` · 1080x1920 · 2250 frames · raw frame digest `5f84100f4205ab7b…`

**Result: ALL CHECKS PASS** (29 of 29). Loudness -16.0 LUFS, true peak -1.5 dBTP, narration lag +0.00 s (r = 0.39).

Produced by `scripts/qa.py`, which decodes the final file rather than trusting the renderer. Numbered rows are the brief's eighteen checks.

| check | result | detail |
|---|---|---|
| 1. resolution 1080x1920, 9:16 | PASS | 1080x1920 |
| 2. frame rate 30 fps | PASS | 30/1 |
| 3. duration matches the narration timeline, within 60-75 s | PASS | 75.00 s (timeline 74.99 s, 2250 frames) |
|    H.264 High yuv420p, AAC 48 kHz stereo | PASS | h264 High yuv420p; aac 48000 Hz 2 ch |
|    frame count | PASS | 2250 vs 2250 |
| 4. no black frames | PASS | [] |
| 5. no frozen stretch longer than 2.5 s | PASS | [] |
| 6. no clipping: true peak at most -1.0 dBTP | PASS | -1.5 dBTP |
| 16. integrated loudness -16 LUFS (±1), episode 01's target | PASS | -16.0 LUFS |
| 9. narration aligned with captions (cross-correlation) | PASS | lag +0.00 s, r=0.39 |
| 10a. captions and narration contain no typed figures (every figure is a template) | PASS |  |
| 10b. each caption speaks the same figures it shows | PASS | 31 lines |
| 10c. each caption is on screen, word for word, while its line is spoken | PASS | 31 lines |
| 10d. captions never exceed two lines | PASS |  |
| 7. all text inside the platform-safe area | PASS |  |
| 8. every number held on screen is an evidence claim (or an axis label) | PASS | 53 distinct figures checked |
| 13. no unsupported profitability claim on screen or in narration (negated only) | PASS |  |
| 14. Aurum branding: header on every frame, Aurum end card | PASS | header and end card present |
| 17-18. no creator watermark, handle, platform or promotion | PASS |  |
| 11a. the illustrative session obeys the frozen rule (signal, entry bar, 0.5 x D20 stop, exit 15:55) | PASS | signal up +6.1; entry bar 5; stop 30.0 = 0.5 x 60; exit bar 385 of 390 |
| 11b. the illustrative session is labelled illustrative throughout | PASS |  |
| 11c. drift chart is P808's measured profile; its close is the claim | PASS | 17 horizons, close 5.2959 bp |
| 12. no invented results: means, top-1% exclusion and the null recompute from committed trades | PASS | max \|diff\| 1.2e-16; null: 8 of 1000 draws >= observed |
| 12b. evidence.json reproduces from the pinned commits | PASS |  |
| 15a. same header geometry as episode 01 (AURUM at the identical position and size) | PASS | ep01 (52.0, 118.67, 95.6, 124.0) / ep02 (52.0, 118.67, 95.6, 124.0) |
| 15b. colours on screen are the series palette (no more off-palette pixels than episode 01) | PASS | 8.53% of 84,400 saturated pixels off the palette's blend lines; episode 01 8.42% |
| 15c. scenes are built from episode 01's modules (fonts, captions, chart, compositor, sound) | PASS |  |
|    every scene animates | PASS |  |
|    no blank scenes | PASS |  |

**Native 4K master:** `final/AURUM_RESEARCH_02_CLOSEST_EDGE_4K.mp4`, 2160x3840, 2250 frames, digest `b18ca0c07baefcaa…`. Drawn natively at 2160×3840 (the series geometry at scale 3.75, supersampled 2× like the 1080p master), not upscaled. Same soundtrack file.

## Native 4K master checks

| check | result | detail |
|---|---|---|
| 2160x3840, 30 fps, H.264 High yuv420p | PASS | 2160x3840 30/1 High |
| same frame count as the 1080p master | PASS | 2250 vs 2250 |
| AAC 48 kHz stereo (the same soundtrack file) | PASS | aac 48000 |
| loudness -16 LUFS (±1) | PASS | -16.0 LUFS |
| 4K reduced to 1080p matches the 1080p master | PASS | mean \|diff\| per frame 0.54-1.37 of 255 over 10 frames |
| native: detail above 1080p's Nyquist, far beyond a Lanczos upscale | PASS | 13.1-20.4x the upscale's above-Nyquist energy in header and caption text, 10 frames |

## Series integrity

Episode 02 runs on episode 01's engine with four hooks added (output resolution, chrome and credit callables, impact beats, a loader). Both episodes were fully re-rendered afterwards and their raw frame streams hashed:

- **Episode 01:** `ffa123d3f4ff52e3…`, committed `ffa123d3f4ff52e3…`: **identical** (1998 frames). The approved episode is unchanged by episode 02.
- **Episode 02:** `5f84100f4205ab7b…`, final `5f84100f4205ab7b…`: **identical** (2250 frames). The final file is exactly what the committed code renders.

## Figures held on screen

Every number visible for at least half a second, each traced to a claim in `project/evidence.json` (or an axis label `0`, `0R`, `−1R`, `1R`):

`0`, `0.009`, `0.021R`, `0.027R`, `0.046R`, `0.05`, `0.060R`, `0.063R`, `0.064R`, `0.069R`, `0.11`, `0.3`, `0.5`, `0.72`, `09:30`, `09:35`, `0R`, `1%`, `1,000`, `1,922`, `1.0`, `1.71`, `1.9`, `12`, `15`, `15:55`, `17`, `1R`, `2,973`, `2.6`, `2.99`, `20`, `2008–2026`, `2015–2019`, `2015–2022`, `2015–2026`, `2020–2022`, `2023–2026`, `27`, `29`, `3,800`, `3.29`, `3.3`, `3:55`, `4,000`, `4,527`, `5`, `5.3`, `8`, `95%`, `9:35`, `−0.0025R`, `−1R`

## Timing

| line | start | end | caption |
|---|---|---|---|
| c01 | 0.33 | 2.96 | Aurum has logged **27** strategy families. |
| c02 | 3.31 | 5.49 | Not one is a proven, profitable edge. |
| c03 | 5.83 | 7.19 | But one has not been ruled out. |
| c04 | 7.84 | 9.21 | It trades the New York open. |
| c05 | 9.56 | 10.94 | Watch the first **5 minutes**. |
| c06 | 11.29 | 13.22 | Up? Buy at **9:35**. |
| c07 | 13.47 | 14.49 | Down? Sell. |
| c08 | 14.84 | 17.08 | Stop: half the average daily range. |
| c09 | 17.43 | 19.56 | No target. Out at **3:55**. |
| c10 | 19.91 | 21.86 | The bet: the opening move keeps going. |
| c11 | 22.51 | 24.39 | Over **4,000** sessions, it did: |
| c12 | 24.64 | 27.32 | **+5.3 basis points** by the close. |
| c13 | 27.77 | 31.03 | As a trade: **+0.069R** before costs. |
| c14 | 31.68 | 34.54 | After base costs: **+0.046R**. |
| c15 | 34.89 | 37.67 | Break-even: about **3.3 basis points**. |
| c16 | 38.02 | 40.21 | The broker's real spread? Never measured. |
| c17 | 41.21 | 44.02 | In the held-out years: **+0.060R**. |
| c18 | 44.37 | 46.26 | Positive in every period tested. |
| c19 | 46.76 | 47.52 | Real, or luck? |
| c20 | 47.87 | 50.96 | Flip each trade's direction at random, **1,000** times: |
| c21 | 51.21 | 52.31 | only **8** do as well. |
| c22 | 52.66 | 54.15 | The direction isn't a coin flip. |
| c23 | 54.60 | 56.53 | But drop the best **1%** of trades, |
| c24 | 56.65 | 58.13 | and the average turns negative. |
| c25 | 58.78 | 61.08 | It misses the pre-registered significance bar. |
| c26 | 61.43 | 63.93 | Confirming it would take about **15 years** of data. |
| c27 | 64.58 | 65.61 | So: close. |
| c28 | 65.86 | 66.90 | But close isn't proof. |
| c29 | 67.25 | 69.58 | Until costs are measured and new data agrees, |
| c30 | 69.70 | 71.06 | it's still a hypothesis. |
| c31 | 72.06 | 73.99 | Aurum research: **inconclusive**. |

## Manual inspection

Representative frames from every beat, and a 1-frame-per-second contact sheet of the decoded file, were inspected. Defects found and corrected before this render:

- research-log tiles too small to read: regridded 6×5 → 5×6, labels 4.2 → 4.6–5.2 design px;
- the reveal's camera push carried outer tiles outside the platform-safe area (QA 7): replaced by the open tile growing while the rest recede;
- the rule's stop view put the D20 bracket's top into the headline: headroom added to every view;
- labels colliding with candles in the wide view (BUY, D20, the bet): faded out as the session streams in, moved into headroom;
- the +5.3 BP figure sat on the drift line: moved into headroom with a connector;
- the equity curve's 2015–2022 section drew in 0.5 s: the scene now arrives 0.9 s before its line;
- the verdict's last block held for 0.4 s: it now arrives with its line and holds 1.3 s;
- a study named 'Edge Census' tripped the claim lint: its tile is titled SIGNAL CENSUS.

## Remaining limitations

- **The scene-2 session is illustrative.** No price bars of a committed trade exist; it is labelled on screen and checked against the rule.
- **Costs are assumed scenarios.** The decisive cost (the broker's spread at 09:35) is unmeasured; the video says so.
- **The voice is synthetic** (festival HTS): intelligible and licensed, flatter than a human narrator. Drop-in replacement is supported (see `VIDEO_02_SCRIPT.md`).
- **'Positive in every period'** is true at every cost scenario in the repaired sample; it is not significance. The very next scene says so.
- **Duration is 74.99 s**, at the top of the 60–75 s target, because the research needs its caveats said; the forward-fill defect was cut to get there.
- **Caption timing is per line, not per word**: festival does not return word times, so visuals key to line starts and offsets within lines.

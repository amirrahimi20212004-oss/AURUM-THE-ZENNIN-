# Aurum Research 12: The Cost Wall — QA report

**ALL PASS.** Final: `final/AURUM_RESEARCH_12_COST_WALL.mp4`, 2160x3840, 1792 frames, raw-frame digest `357c497c52e5711c…`, series master profile (H.264 High 5.1, CRF 6, veryslow, BT.709).

| check | result | detail |
|---|---|---|
| 1. native Ultra HD 4K: 2160x3840, 9:16 | PASS | 2160x3840, H.264 level 51, 20,457 kb/s |
| 1b. drawn at 4K, not upscaled: matches the 1080 drawing when reduced, with detail an upscale cannot have | PASS | reduced-to-1080 mean abs diff 0.52-1.24/255; above-Nyquist detail 12.1-33.0x a Lanczos upscale (8 frames) |
| 2. frame rate 30 fps | PASS | 30/1 |
| 3. duration matches the narration timeline, within 50-90 s (the punch style is faster) | PASS | 59.73 s (timeline 59.74 s, 1792 frames) |
|    H.264 High yuv420p, AAC 48 kHz stereo | PASS | h264 High yuv420p; aac 48000 Hz 2 ch |
|    frame count | PASS | 1792 vs 1792 |
| 4. no black frames | PASS | [] |
| 5. no frozen stretch longer than 2.5 s (the end card's designed hold excepted) | PASS | longest stretch with no visible change 0.25 s (from 15.25 s); freezedetect, whole-frame: none |
| 6. no clipping: true peak at most -1.0 dBTP | PASS | -1.5 dBTP |
| 16. integrated loudness -16 LUFS (±1), episode 01's target | PASS | -16.0 LUFS |
| 9. narration aligned with captions (cross-correlation) | PASS | lag +0.05 s, r=0.33 |
| 10a. captions and narration contain no typed figures (every figure is a template) | PASS |  |
| 10b. each caption speaks the same figures it shows | PASS | 31 lines |
| 10c. each caption is on screen, word for word, while its line is spoken | PASS | 22 lines |
| 10d. captions never exceed one line per chunk | PASS |  |
| 7. all screen text inside the platform-safe area (world text moves with the picture) | PASS |  |
| 8. every number held on screen is an evidence claim (or an axis label) | PASS | 13 distinct figures checked |
| 13. no unsupported profitability claim on screen or in narration (negated only) | PASS |  |
| 14. Aurum branding: header on every frame, Aurum end card | PASS | header and end card present |
| 17-18. no creator watermark, handle, platform or promotion | PASS |  |
| 11. the wall, the bars and the year dots are drawn to scale from the claims and series | PASS |  |
| 12. evidence.json reproduces from P810 and P812 at the pinned commit | PASS |  |
| 15a. same header geometry as episode 01 (AURUM at the identical position and size) | PASS | ep01 (52.0, 118.67, 95.6, 124.0) / ep02 (52.0, 118.67, 95.6, 124.0) |
| 15b. colours on screen are the stage palette (no more off-palette pixels than episode 01 has off its own) | PASS | 0.17% of 14,333,921 saturated pixels off the palette's blend lines; episode 01 4.05% |
| 15c. scenes are built from episode 01's modules (fonts, captions, chart, compositor, sound) | PASS |  |
| 15d. colours display as designed on a BT.709 player (solid palette pixels) | PASS | #26FCA1 median off by 2 (40 solid samples); #FA3259 median off by 1 (40 solid samples); #F5F7F8 median off by 2 (40 solid samples) |
|    every scene animates | PASS |  |
|    no blank scenes | PASS |  |

## Remaining limitations

- **The 'blueprint' is the research's own logic, not a recommendation.** P812 says no filter is recommended for deployment; the video lists the four conditions an edge would need and which three the research has met. Meeting the fourth (cost under 1.87 bp) is not shown to be possible.
- **'Survives costs up to'** is the break-even round-trip friction, P812's ladder: 0.89 bp on all trades, 1.87 bp on mornings after a large overnight gap. The ladder applies one uniform friction to every instrument, which P811 and P812 name as their largest limitation.
- **'About 3¢'** is P810's realistic retail round trip as quoted in P812 ('about 3 bps'); P810 also notes a single penny of spread on a 25-dollar share is 4 bp. 'The missing 1.1¢' is 3 - 1.87, rounded.
- **'Held steady for 19 years'** is P810's random-effects result on QQQ: the year-to-year differences are sampling noise (I-squared 0.2%). Single years vary widely and some are negative; the dots show them.
- **'Positive in 14 of 15 markets'** is the gross average trade; only 8 are individually significant.
- **'The best-looking one was luck'** is P812's week-of-month feature: it cleared the strictest statistical test of 80 and then failed out of sample.
- **'The world's smartest market research engine'** (the house intro) is the owner's brand line, not a measured or comparative claim; QA does not check it.
- **The voice is synthetic** (Kokoro-82M, voice bm_daniel, Apache-2.0, run locally; each line spoken on its own, punctuation-paced rests between lines). Caption words light by letter count, not measured word times. 
- **Duration is 59.7 s**, the 60 seconds asked for, intro included.

# Aurum Research 11: The Closest Aurum Has Come — QA report

**ALL PASS.** Final: `final/AURUM_RESEARCH_11_CLOSE_CALL.mp4`, 2160x3840, 1800 frames, raw-frame digest `48a97643a47b2468…`, series master profile (H.264 High 5.1, CRF 6, veryslow, BT.709).

| check | result | detail |
|---|---|---|
| 1. native Ultra HD 4K: 2160x3840, 9:16 | PASS | 2160x3840, H.264 level 51, 24,018 kb/s |
| 1b. drawn at 4K, not upscaled: matches the 1080 drawing when reduced, with detail an upscale cannot have | PASS | reduced-to-1080 mean abs diff 0.56-0.86/255; above-Nyquist detail 8.2-28.0x a Lanczos upscale (8 frames) |
| 2. frame rate 30 fps | PASS | 30/1 |
| 3. duration matches the narration timeline, within 50-90 s (the punch style is faster) | PASS | 60.00 s (timeline 60.01 s, 1800 frames) |
|    H.264 High yuv420p, AAC 48 kHz stereo | PASS | h264 High yuv420p; aac 48000 Hz 2 ch |
|    frame count | PASS | 1800 vs 1800 |
| 4. no black frames | PASS | [] |
| 5. no frozen stretch longer than 2.5 s (the end card's designed hold excepted) | PASS | longest stretch with no visible change 0.25 s (from 5.75 s); freezedetect, whole-frame: none |
| 6. no clipping: true peak at most -1.0 dBTP | PASS | -1.6 dBTP |
| 16. integrated loudness -16 LUFS (±1), episode 01's target | PASS | -16.0 LUFS |
| 9. narration aligned with captions (cross-correlation) | PASS | lag +0.05 s, r=0.33 |
| 10a. captions and narration contain no typed figures (every figure is a template) | PASS |  |
| 10b. each caption speaks the same figures it shows | PASS | 31 lines |
| 10c. each caption is on screen, word for word, while its line is spoken | PASS | 22 lines |
| 10d. captions never exceed one line per chunk | PASS |  |
| 7. all screen text inside the platform-safe area (world text moves with the picture) | PASS |  |
| 8. every number held on screen is an evidence claim (or an axis label) | PASS | 17 distinct figures checked |
| 13. no unsupported profitability claim on screen or in narration (negated only) | PASS |  |
| 14. Aurum branding: header on every frame, Aurum end card | PASS | header and end card present |
| 17-18. no creator watermark, handle, platform or promotion | PASS |  |
| 11. the rule's diagram is labelled an illustration whenever it is on screen | PASS |  |
| 12. evidence.json reproduces from P808, P911 and P912 at the pinned commits (episode 02's extraction) | PASS |  |
| 15a. same header geometry as episode 01 (AURUM at the identical position and size) | PASS | ep01 (52.0, 118.67, 95.6, 124.0) / ep02 (52.0, 118.67, 95.6, 124.0) |
| 15b. colours on screen are the stage palette (no more off-palette pixels than episode 01 has off its own) | PASS | 0.13% of 14,013,818 saturated pixels off the palette's blend lines; episode 01 4.05% |
| 15c. scenes are built from episode 01's modules (fonts, captions, chart, compositor, sound) | PASS |  |
| 15d. colours display as designed on a BT.709 player (solid palette pixels) | PASS | #26FCA1 median off by 2 (40 solid samples); #FA3259 median off by 1 (40 solid samples); #F5F7F8 median off by 2 (40 solid samples) |
|    every scene animates | PASS |  |
|    no blank scenes | PASS |  |

## Remaining limitations

- **The same story as episode 02**, newer style and shorter. Nothing in the research has moved since: the pinned commit is still the branch head, and P912 is still INCONCLUSIVE pending real cost data.
- **Only the rule's diagram is drawn** (the box, the opening candle, the two arrows, the hold line); it is labelled while it shows. The average path, the band, the bars, the coin results and the trades are data.
- **'Came closest'** follows episode 02's strategy selection: the one row of 27 still open after review. Five rows are untested; the video does not say the others were all disproven.
- **'Strength of evidence'** is drawn as -log10 of the Holm-adjusted p for the discovery window (0.11) against the preregistered alpha (0.05); no number is shown. The validation window (0.72) missed by more.
- **Dollar figures assume a $1,000 risk per trade** (the series' convention), from R.
- **The 'data so far' bar** runs 2015 to the end of the holdout, 2026-09-30, against the 15 years P912's power estimate says proof would need.
- **'The world's smartest market research engine'** (the house intro) is the owner's brand line, not a measured or comparative claim; QA does not check it.
- **The voice is synthetic** (Kokoro-82M, voice bm_daniel, Apache-2.0, run locally; each line spoken on its own, punctuation-paced rests between lines). Caption words light by letter count, not measured word times. 
- **Duration is 60.0 s**, the 60 seconds asked for, intro included.

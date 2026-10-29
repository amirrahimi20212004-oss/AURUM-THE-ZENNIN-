# Aurum Research 08: Our Best Idea Failed. Here's Why That's Good News — QA report

**ALL PASS.** Final: `final/AURUM_RESEARCH_08_FAILURE_CLUES.mp4`, 2160x3840, 2343 frames, raw-frame digest `ecc3a3cde7cc9bd8…`, series master profile (H.264 High 5.1, CRF 6, veryslow, BT.709).

| check | result | detail |
|---|---|---|
| 1. native Ultra HD 4K: 2160x3840, 9:16 | PASS | 2160x3840, H.264 level 51, 112,807 kb/s |
| 1b. drawn at 4K, not upscaled: matches the 1080 drawing when reduced, with detail an upscale cannot have | PASS | reduced-to-1080 mean abs diff 1.01-1.39/255; above-Nyquist detail 14.6-19.5x a Lanczos upscale (8 frames) |
| 2. frame rate 30 fps | PASS | 30/1 |
| 3. duration matches the narration timeline, within 60-90 s | PASS | 78.10 s (timeline 78.11 s, 2343 frames) |
|    H.264 High yuv420p, AAC 48 kHz stereo | PASS | h264 High yuv420p; aac 48000 Hz 2 ch |
|    frame count | PASS | 2343 vs 2343 |
| 4. no black frames | PASS | [] |
| 5. no frozen stretch longer than 2.5 s (the end card's designed hold excepted) | PASS | longest stretch with no visible change 0.75 s (from 17.00 s); freezedetect, whole-frame: none |
| 6. no clipping: true peak at most -1.0 dBTP | PASS | -2.3 dBTP |
| 16. integrated loudness -16 LUFS (±1), episode 01's target | PASS | -16.0 LUFS |
| 9. narration aligned with captions (cross-correlation) | PASS | lag +0.00 s, r=0.33 |
| 10a. captions and narration contain no typed figures (every figure is a template) | PASS |  |
| 10b. each caption speaks the same figures it shows | PASS | 31 lines |
| 10c. each caption is on screen, word for word, while its line is spoken | PASS | 23 lines |
| 10d. captions never exceed two lines | PASS |  |
| 7. all text inside the platform-safe area | PASS |  |
| 8. every number held on screen is an evidence claim (or an axis label) | PASS | 11 distinct figures checked |
| 13. no unsupported profitability claim on screen or in narration (negated only) | PASS |  |
| 14. Aurum branding: header on every frame, Aurum end card | PASS | header and end card present |
| 17-18. no creator watermark, handle, platform or promotion | PASS |  |
| 11. the drawings of ideas are labelled illustrations throughout | PASS |  |
| 12. evidence.json reproduces from BARAR-ZENIN at the pinned commit | PASS |  |
| 15a. same header geometry as episode 01 (AURUM at the identical position and size) | PASS | ep01 (52.0, 118.67, 95.6, 124.0) / ep02 (52.0, 118.67, 95.6, 124.0) |
| 15b. colours on screen are the series palette (no more off-palette pixels than episode 01) | PASS | 1.79% of 622,387 saturated pixels off the palette's blend lines; episode 01 4.05% |
| 15c. scenes are built from episode 01's modules (fonts, captions, chart, compositor, sound) | PASS |  |
| 15d. colours display as designed on a BT.709 player (solid palette pixels) | PASS | #46E65B median off by 1 (40 solid samples); #E45858 median off by 2 (40 solid samples); #F5F7F8 median off by 2 (40 solid samples) |
|    every scene animates | PASS |  |
|    no blank scenes | PASS |  |

## Remaining limitations

- **The fix is untested.** The 24-pair experiment has not been run (blocker B-01 stays open). If the rate spread across 24 pairs is still small, carry has nothing to trade here; the video says this.
- **The causes are the research's diagnosis**, not a measured result. They explain the failure; they do not show that a wider universe would score better.
- **The findings page also says the signal is 'roughly fifty times smaller than the noise'.** The video does not use that figure: it does not follow from the 0-2.5% and 8-10% ranges on their own, so only the two ranges are shown.
- **The interest flow, the six arrows, the stacking bars and the pair grid are drawings of ideas**, labelled on screen.
- **The voice is synthetic** (festival HTS) with punctuation-paced rests; a natural neural voice needs network access to huggingface.co.
- **Duration is 78.1 s**, inside the series' 60–90 s.

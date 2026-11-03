# Aurum Research 10: The Narrow Open — QA report

**ALL PASS.** Final: `final/AURUM_RESEARCH_10_NARROW_OPEN.mp4`, 2160x3840, 1994 frames, raw-frame digest `c00cf5dcd44ca0c0…`, series master profile (H.264 High 5.1, CRF 6, veryslow, BT.709).

| check | result | detail |
|---|---|---|
| 1. native Ultra HD 4K: 2160x3840, 9:16 | PASS | 2160x3840, H.264 level 51, 21,621 kb/s |
| 1b. drawn at 4K, not upscaled: matches the 1080 drawing when reduced, with detail an upscale cannot have | PASS | reduced-to-1080 mean abs diff 0.47-1.74/255; above-Nyquist detail 8.7-28.0x a Lanczos upscale (8 frames) |
| 2. frame rate 30 fps | PASS | 30/1 |
| 3. duration matches the narration timeline, within 50-90 s (the punch style is faster) | PASS | 66.47 s (timeline 66.47 s, 1994 frames) |
|    H.264 High yuv420p, AAC 48 kHz stereo | PASS | h264 High yuv420p; aac 48000 Hz 2 ch |
|    frame count | PASS | 1994 vs 1994 |
| 4. no black frames | PASS | [] |
| 5. no frozen stretch longer than 2.5 s (the end card's designed hold excepted) | PASS | longest stretch with no visible change 0.25 s (from 41.75 s); freezedetect, whole-frame: none |
| 6. no clipping: true peak at most -1.0 dBTP | PASS | -1.5 dBTP |
| 16. integrated loudness -16 LUFS (±1), episode 01's target | PASS | -16.0 LUFS |
| 9. narration aligned with captions (cross-correlation) | PASS | lag +0.00 s, r=0.37 |
| 10a. captions and narration contain no typed figures (every figure is a template) | PASS |  |
| 10b. each caption speaks the same figures it shows | PASS | 31 lines |
| 10c. each caption is on screen, word for word, while its line is spoken | PASS | 22 lines |
| 10d. captions never exceed one line per chunk | PASS |  |
| 7. all screen text inside the platform-safe area (world text moves with the picture) | PASS |  |
| 8. every number held on screen is an evidence claim (or an axis label) | PASS | 11 distinct figures checked |
| 13. no unsupported profitability claim on screen or in narration (negated only) | PASS |  |
| 14. Aurum branding: header on every frame, Aurum end card | PASS | header and end card present |
| 17-18. no creator watermark, handle, platform or promotion | PASS |  |
| 11. the drawn charts are labelled illustrations whenever they are on screen | PASS |  |
| 12. evidence.json reproduces from P804 and P805 at the pinned commit | PASS |  |
| 15a. same header geometry as episode 01 (AURUM at the identical position and size) | PASS | ep01 (52.0, 118.67, 95.6, 124.0) / ep02 (52.0, 118.67, 95.6, 124.0) |
| 15b. colours on screen are the stage palette (no more off-palette pixels than episode 01 has off its own) | PASS | 0.19% of 17,992,340 saturated pixels off the palette's blend lines; episode 01 4.05% |
| 15c. scenes are built from episode 01's modules (fonts, captions, chart, compositor, sound) | PASS |  |
| 15d. colours display as designed on a BT.709 player (solid palette pixels) | PASS | #26FCA1 median off by 2 (40 solid samples); #FA3259 median off by 1 (40 solid samples); #F5F7F8 median off by 2 (40 solid samples) |
|    every scene animates | PASS |  |
|    no blank scenes | PASS |  |

## Remaining limitations

- **The charts are drawings.** The narrow and wide days, the ruler, the launching trades and the 53 cards explain the rule and the count; they are not price data, and the screen says so whenever they show. The bars on the two boards are drawn from the claims.
- **'Only one thing did' simplifies P805.** 19 of 53 features survived, but 12 of them describe what happened after the entry (a target hit by definition) and six of the seven knowable at entry measure the same thing: a narrow opening range. P805 also says that this explains only 34.6% of the gap; the other 65.4% is the day running, which nothing measured forecasts. The video does not say a narrow open predicts a hit.
- **Not a profit claim.** P805's own point, kept in the video: more target hits is not more profit. The narrowest fifth earned less than the second-narrowest after costs. The fees board shows the median cost as a share of the risk, by box width, with no figures.
- **'Famous rule'.** The opening-range breakout as published by Zarattini & Aziz (2023), reconstructed by P804 with nine unstated decisions documented there.
- **'The world's smartest market research engine'** (the house intro, style bible 15) is the owner's brand line, not a measured or comparative claim; no evidence in this repository ranks Aurum against other research tools, and QA does not check it.
- **The style is copied from two reference shorts** (kept local, not committed): camera moves, rhythm, type and palette were measured from their frames (style bible, section 14). No asset, watermark or handle is used.
- **The voice is synthetic** (Kokoro-82M, voice bm_daniel, Apache-2.0, run locally; each line spoken on its own, punctuation-paced rests between lines). Caption words light by letter count, not measured word times. 
- **Duration is 66.5 s**, inside the 50-90 s the stage style allows.

# Aurum Research 05: Found an Edge? — QA report

**ALL PASS.** Final: `final/AURUM_RESEARCH_05_IS_IT_REAL.mp4`, 2160x3840, 2335 frames, raw-frame digest `75a99ba4f4d39bd6…`, series master profile (H.264 High 5.1, CRF 6, veryslow, BT.709).

| check | result | detail |
|---|---|---|
| 1. native Ultra HD 4K: 2160x3840, 9:16 | PASS | 2160x3840, H.264 level 51, 9,427 kb/s |
| 1b. drawn at 4K, not upscaled: matches the 1080 drawing when reduced, with detail an upscale cannot have | PASS | reduced-to-1080 mean abs diff 0.66-1.10/255; above-Nyquist detail 16.0-18.6x a Lanczos upscale (8 frames) |
| 2. frame rate 30 fps | PASS | 30/1 |
| 3. duration matches the narration timeline, within 60-90 s | PASS | 77.83 s (timeline 77.83 s, 2335 frames) |
|    H.264 High yuv420p, AAC 48 kHz stereo | PASS | h264 High yuv420p; aac 48000 Hz 2 ch |
|    frame count | PASS | 2335 vs 2335 |
| 4. no black frames | PASS | [] |
| 5. no frozen stretch longer than 2.5 s (the end card's designed hold excepted) | PASS | longest stretch with no visible change 2.00 s (from 55.00 s); freezedetect, whole-frame: [('58.2333', '2.86667')] |
| 6. no clipping: true peak at most -1.0 dBTP | PASS | -2.1 dBTP |
| 16. integrated loudness -16 LUFS (±1), episode 01's target | PASS | -16.0 LUFS |
| 9. narration aligned with captions (cross-correlation) | PASS | lag +0.00 s, r=0.38 |
| 10a. captions and narration contain no typed figures (every figure is a template) | PASS |  |
| 10b. each caption speaks the same figures it shows | PASS | 31 lines |
| 10c. each caption is on screen, word for word, while its line is spoken | PASS | 21 lines |
| 10d. captions never exceed two lines | PASS |  |
| 7. all text inside the platform-safe area | PASS |  |
| 8. every number held on screen is an evidence claim (or an axis label) | PASS | 22 distinct figures checked |
| 13. no unsupported profitability claim on screen or in narration (negated only) | PASS |  |
| 14. Aurum branding: header on every frame, Aurum end card | PASS | header and end card present |
| 17-18. no creator watermark, handle, platform or promotion | PASS |  |
| 11. the rule cards are labelled an illustration throughout | PASS |  |
| 12. evidence.json reproduces from episodes 02-04's sources and BARAR-ZENIN at the pinned commits | PASS |  |
| 15a. same header geometry as episode 01 (AURUM at the identical position and size) | PASS | ep01 (52.0, 118.67, 95.6, 124.0) / ep02 (52.0, 118.67, 95.6, 124.0) |
| 15b. colours on screen are the series palette (no more off-palette pixels than episode 01) | PASS | 4.39% of 67,774 saturated pixels off the palette's blend lines; episode 01 4.05% |
| 15c. scenes are built from episode 01's modules (fonts, captions, chart, compositor, sound) | PASS |  |
| 15d. colours display as designed on a BT.709 player (solid palette pixels) | PASS | #46E65B median off by 1 (40 solid samples); #E45858 median off by 2 (40 solid samples); #F5F7F8 median off by 2 (40 solid samples) |
|    every scene animates | PASS |  |
|    no blank scenes | PASS |  |

## Remaining limitations

- **A method, not a promise.** Passing all seven checks does not make an idea profitable; it makes it worth testing further. Aurum's closest idea passed some checks and failed others, and is still unproven.
- **Each check is illustrated by one result**, from different studies and markets (crypto, gold, US stock indexes). The video does not claim each lesson was learned on the same data.
- **The rule cards and the dot order are illustrations**; both say so on screen. The coin-flip count (8 of 1,000) and the best-1% result are recomputed from committed trades in episode 02's evidence.
- **'Eight bugs, no error messages'** is BARAR-ZENIN's table at its pinned commit; Aurum's own data defects (the forward-filled session, the bad print) are covered in episodes 02 and 04.
- **The voice is synthetic** (festival HTS) with punctuation-paced rests; a natural neural voice needs network access to huggingface.co.
- **Duration is 77.8 s**, inside the series' 60–90 s.

# Aurum Research 06: Beat the Prop Firms With Maths? — QA report

**ALL PASS.** Final: `final/AURUM_RESEARCH_06_PROP_FIRM_MATHS.mp4`, 2160x3840, 2584 frames, raw-frame digest `1adb5bfb57c93b6d…`, series master profile (H.264 High 5.1, CRF 6, veryslow, BT.709).

| check | result | detail |
|---|---|---|
| 1. native Ultra HD 4K: 2160x3840, 9:16 | PASS | 2160x3840, H.264 level 51, 9,311 kb/s |
| 1b. drawn at 4K, not upscaled: matches the 1080 drawing when reduced, with detail an upscale cannot have | PASS | reduced-to-1080 mean abs diff 0.69-0.93/255; above-Nyquist detail 15.5-21.4x a Lanczos upscale (8 frames) |
| 2. frame rate 30 fps | PASS | 30/1 |
| 3. duration matches the narration timeline, within 60-90 s | PASS | 86.13 s (timeline 86.15 s, 2584 frames) |
|    H.264 High yuv420p, AAC 48 kHz stereo | PASS | h264 High yuv420p; aac 48000 Hz 2 ch |
|    frame count | PASS | 2584 vs 2584 |
| 4. no black frames | PASS | [] |
| 5. no frozen stretch longer than 2.5 s (the end card's designed hold excepted) | PASS | longest stretch with no visible change 2.25 s (from 34.25 s); freezedetect, whole-frame: [('25.8667', '3.46667'), ('50', '2.56667')]; end-card hold ('81.5333', '3.66667') |
| 6. no clipping: true peak at most -1.0 dBTP | PASS | -2.4 dBTP |
| 16. integrated loudness -16 LUFS (±1), episode 01's target | PASS | -16.0 LUFS |
| 9. narration aligned with captions (cross-correlation) | PASS | lag +0.00 s, r=0.32 |
| 10a. captions and narration contain no typed figures (every figure is a template) | PASS |  |
| 10b. each caption speaks the same figures it shows | PASS | 31 lines |
| 10c. each caption is on screen, word for word, while its line is spoken | PASS | 21 lines |
| 10d. captions never exceed two lines | PASS |  |
| 7. all text inside the platform-safe area | PASS |  |
| 8. every number held on screen is an evidence claim (or an axis label) | PASS | 22 distinct figures checked |
| 13. no unsupported profitability claim on screen or in narration (negated only) | PASS |  |
| 14. Aurum branding: header on every frame, Aurum end card | PASS | header and end card present |
| 17-18. no creator watermark, handle, platform or promotion | PASS |  |
| 11. the payoff shape is labelled an illustration throughout | PASS |  |
| 12. evidence.json reproduces from P909 and P910 at the pinned commit | PASS |  |
| 15a. same header geometry as episode 01 (AURUM at the identical position and size) | PASS | ep01 (52.0, 118.67, 95.6, 124.0) / ep02 (52.0, 118.67, 95.6, 124.0) |
| 15b. colours on screen are the series palette (no more off-palette pixels than episode 01) | PASS | 4.73% of 383,881 saturated pixels off the palette's blend lines; episode 01 4.05% |
| 15c. scenes are built from episode 01's modules (fonts, captions, chart, compositor, sound) | PASS |  |
| 15d. colours display as designed on a BT.709 player (solid palette pixels) | PASS | #46E65B median off by 1 (40 solid samples); #E45858 median off by 2 (40 solid samples); #F5F7F8 median off by 2 (40 solid samples) |
|    every scene animates | PASS |  |
|    no blank scenes | PASS |  |

## Remaining limitations

- **A simulation, not a measurement of any firm.** P910 assumes trades are independent with a fixed win/loss shape; real markets have streaks, gaps and fat tails, which make breaches more likely. The video says so.
- **The payout-refusal rate is judgement** (1.5% per claim in P910); no one has measured it. The video says 'nobody measures how often'.
- **The positive average at zero skill is the payout option**, not skill: the loss is capped at the fee and payouts are not. Most simulated traders still lose the fee (74% at 1.4% risk), and the average rests on the independence assumption.
- **Industry figures are one vendor's dataset** (FPFX, 2024, as reported and cited in P909), not this firm's.
- **The payoff shape and the order of the trader dots are illustrations**, labelled on screen.
- **The voice is synthetic** (festival HTS) with punctuation-paced rests; a natural neural voice needs network access to huggingface.co.
- **Duration is 86.2 s**, inside the series' 60–90 s.

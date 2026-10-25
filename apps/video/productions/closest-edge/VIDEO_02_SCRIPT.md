# Video 02 — script and frame-accurate narration map

**Aurum Research 02: The Closest Edge.** The opening-drift strategy (P808 → P911 H1 → P912), told in episode 01's structure and pacing. Why this strategy: `VIDEO_02_STRATEGY_SELECTION.md`. Where every figure comes from: `VIDEO_02_EVIDENCE_MAP.md`.

**Duration** 74.99 s (2250 frames at 30 fps) · **31 lines**, 192 words, 60.9 s of speech (episode 01: 185 words, 56.3 s, 66.6 s).

## The story in one paragraph

Aurum's research log holds 27 strategy families and none is a proven, profitable edge, but one has not been ruled out: trade the direction of the first 5 minutes of the New York session, stop at 0.5 × D20, exit at 15:55. An earlier study saw the opening move persist (+5.3 bp by the close over 4,000 sessions). As a trade it made +0.069R before costs, +0.046R after assumed base costs, and +0.060R in the held-out years. Its direction beats 1,000 random-direction versions of itself (only 8 do as well), but without its best 1% of trades the average is −0.0025R, it misses the pre-registered significance bar, and confirming it would take about 15 years of data. The broker's real spread has never been measured. Close, but not proof: a hypothesis.

## Rules the script follows

- **No typed figures.** Every figure in a caption or a spoken line is a template (`{dv_base}` shows `+0.046R`; `{dv_base:speak}` says "zero point zero four six R"), filled from `project/evidence.json`. QA fails a line with a typed digit.
- **No profit language.** "Proven", "profitable", "edge" appear only negated or as a question (QA lint).
- **One phrase per caption**, episode 01's register and pace. The clock is the narration: each line starts a set pause after the previous one (0.12 s inside a sentence, 0.25–0.35 s between phrases, 0.45–0.65 s between sentences, 0.65–1.0 s at a beat change).

## Voice

Festival `cmu_us_slt_arctic_hts` at rate 1.2, the series' licensed local voice (EST-2003 / BSD-3 (CMU ARCTIC; permits use for any purpose)). To use the creative director's own voice or an authorised synthetic one, record each line to `assets/audio/narration/human/<line>.wav` (48 kHz, mono, 16-bit). The timeline, every keyframe and the captions re-time to the new lengths automatically; re-render with `scripts/render.py`.

## Scenes

| scene | in | out | frames | lines |
|---|---|---|---|---|
| 1 · The hook: Aurum's research log | 0:00.00 | 0:07.39 | 0–222 | c01–c03 |
| 2 · The trading opportunity: the rule | 0:07.29 | 0:22.06 | 219–662 | c04–c10 |
| 3 · Why it looked promising | 0:21.96 | 0:31.13 | 659–934 | c11–c13 |
| 4 · The realistic execution test | 0:31.13 | 0:40.41 | 934–1212 | c14–c16 |
| 5 · The results | 0:40.31 | 0:46.31 | 1209–1389 | c17–c18 |
| 6 · The critical question: real or luck? | 0:46.21 | 0:58.33 | 1386–1750 | c19–c24 |
| 7 · What Aurum learned | 0:58.23 | 1:04.13 | 1747–1924 | c25–c26 |
| 8 · The conclusion | 1:04.03 | 1:11.61 | 1921–2148 | c27–c30 |
| End card | 1:11.51 | 1:14.99 | 2145–2250 | c31–c31 |

## Narration and animation, line by line

Times are final seconds; frames at 30 fps. *Visual* is what the line shows; *keyframes* are every animation event tied to the line, exported from the scene code (`scripts/export_timeline.py`), with its frame and source line.

### 1 · The hook: Aurum's research log

**c01** · 0:00.33–0:02.96 · frames 10–89

- **Caption:** Aurum has logged **27** strategy families.
- **Spoken:** "Aurum has logged twenty-seven strategy families."  ·  *template:* `Aurum has logged **{log_families}** strategy families.`
- **Visual:** 27 tiles rise in, one per family of Aurum's research inventory, as the headline counts them; header and meta label fade in.
- **Keyframes (4):** f10 (+0.00 s) `scenes_a.py:157`; f10 (+0.00 s) `scenes_a.py:268`; f11 (+0.05 s) `scenes_a.py:149`; f19 (+0.30 s) `scenes_a.py:283`

**c02** · 0:03.31–0:05.49 · frames 99–165

- **Caption:** Not one is a proven, profitable edge.
- **Spoken:** "Not one is a proven, profitable edge."
- **Visual:** Each tile stamps its recorded status (REJECTED, DISPROVEN, UNTESTED...); second headline line rises in grey.
- **Keyframes (2):** f102 (+0.10 s) `scenes_a.py:273`; f104 (+0.15 s) `scenes_a.py:150`

**c03** · 0:05.83–0:07.19 · frames 175–216

- **Caption:** But one has not been ruled out.
- **Spoken:** "But one has not been ruled out."
- **Visual:** Every tile dims except S14 OPENING DRIFT: green frame, ring pop, STILL OPEN; camera pushes in toward it.
- **Keyframes (4):** f175 (+0.00 s) `scenes_a.py:151`; f189 (+0.45 s) `scenes_a.py:152`; f190 (+0.50 s) `scenes_a.py:156`; f211 (+1.20 s) `scenes_a.py:267`

### 2 · The trading opportunity: the rule

**c04** · 0:07.84–0:09.21 · frames 235–276

- **Caption:** It trades the New York open.
- **Spoken:** "It trades the New York open."
- **Visual:** Illustrative 1-minute session: pre-open bars dim, the 09:30 line and the open level wipe in.
- **Keyframes (8):** f208 (-0.90 s) `scenes_a.py:393`; f217 (-0.60 s) `scenes_a.py:376`; f229 (-0.20 s) `scenes_a.py:646`; f229 (-0.20 s) `scenes_a.py:648`; f234 (-0.05 s) `scenes_a.py:654`; f235 (+0.00 s) `scenes_a.py:631`; f238 (+0.10 s) `scenes_a.py:408`; f250 (+0.50 s) `scenes_a.py:421`

**c05** · 0:09.56–0:10.94 · frames 287–328

- **Caption:** Watch the first **5 minutes**.
- **Spoken:** "Watch the first five minutes."  ·  *template:* `Watch the first **{rule_window_min} minutes**.`
- **Visual:** The first five 1-minute candles develop one by one; FIRST 5 MINUTES bracket.
- **Keyframes (5):** f278 (-0.30 s) `scenes_a.py:655`; f285 (-0.05 s) `scenes_a.py:654`; f288 (+0.05 s) `scenes_a.py:425`; f317 (+1.00 s) `scenes_a.py:442`; f321 (+1.15 s) `scenes_a.py:425`

**c06** · 0:11.29–0:13.22 · frames 339–397

- **Caption:** Up? Buy at **9:35**.
- **Spoken:** "Up? Buy at nine thirty-five."  ·  *template:* `Up? Buy at **{rule_entry_12h}**.`
- **Visual:** Green line from the 09:30 open to the 09:34 close; legend CLOSED HIGHER: BUY; camera eases right; entry ring and BUY 09:35 level.
- **Keyframes (11):** f330 (-0.30 s) `scenes_a.py:655`; f337 (-0.05 s) `scenes_a.py:654`; f339 (+0.00 s) `scenes_a.py:462`; f343 (+0.15 s) `scenes_a.py:480`; f345 (+0.20 s) `scenes_a.py:377`; f366 (+0.90 s) `scenes_a.py:378`; f366 (+0.90 s) `scenes_a.py:426`; f366 (+0.90 s) `scenes_a.py:486`; f367 (+0.95 s) `scenes_a.py:488`; f369 (+1.00 s) `scenes_a.py:495`; f369 (+1.00 s) `scenes_a.py:501`

**c07** · 0:13.47–0:14.49 · frames 404–435

- **Caption:** Down? Sell.
- **Spoken:** "Down? Sell."
- **Visual:** Legend adds CLOSED LOWER: SELL in red.
- **Keyframes (3):** f395 (-0.30 s) `scenes_a.py:655`; f403 (-0.05 s) `scenes_a.py:654`; f409 (+0.15 s) `scenes_a.py:480`

**c08** · 0:14.84–0:17.08 · frames 445–512

- **Caption:** Stop: half the average daily range.
- **Spoken:** "Stop: half the average daily range."  ·  *template:* `Stop: {rule_stop_mult:speak} the average daily range.`
- **Visual:** Camera pulls back; the stop wipes in at 0.5 x D20 below the fill; D20 bracket with its red half; R scale 0R / -1R / +1R.
- **Keyframes (13):** f436 (-0.30 s) `scenes_a.py:655`; f444 (-0.05 s) `scenes_a.py:654`; f445 (+0.00 s) `scenes_a.py:379`; f445 (+0.00 s) `scenes_a.py:481`; f451 (+0.20 s) `scenes_a.py:442`; f457 (+0.40 s) `scenes_a.py:515`; f463 (+0.60 s) `scenes_a.py:532`; f472 (+0.90 s) `scenes_a.py:380`; f472 (+0.90 s) `scenes_a.py:517`; f475 (+1.00 s) `scenes_a.py:519`; f478 (+1.10 s) `scenes_a.py:540`; f481 (+1.20 s) `scenes_a.py:547`; f487 (+1.40 s) `scenes_a.py:572`

**c09** · 0:17.43–0:19.56 · frames 523–587

- **Caption:** No target. Out at **3:55**.
- **Spoken:** "No target. Out at three fifty-five."  ·  *template:* `No target. Out at **{rule_exit_12h}**.`
- **Visual:** Camera pulls back to the whole session; the day's candles stream to 15:55; time-exit line, OUT 15:55, NO TARGET, exit ring.
- **Keyframes (15):** f514 (-0.30 s) `scenes_a.py:655`; f521 (-0.05 s) `scenes_a.py:654`; f526 (+0.10 s) `scenes_a.py:381`; f526 (+0.10 s) `scenes_a.py:428`; f526 (+0.10 s) `scenes_a.py:502`; f526 (+0.10 s) `scenes_a.py:548`; f527 (+0.15 s) `scenes_a.py:427`; f529 (+0.20 s) `scenes_a.py:463`; f553 (+1.00 s) `scenes_a.py:578`; f553 (+1.00 s) `scenes_a.py:580`; f556 (+1.10 s) `scenes_a.py:582`; f559 (+1.20 s) `scenes_a.py:382`; f586 (+2.10 s) `scenes_a.py:427`; f586 (+2.10 s) `scenes_a.py:606`; f586 (+2.10 s) `scenes_a.py:608`

**c10** · 0:19.91–0:21.86 · frames 597–656

- **Caption:** The bet: the opening move keeps going.
- **Spoken:** "The bet: the opening move keeps going."
- **Visual:** Green line from entry to exit: THE OPENING DIRECTION, HELD TO THE CLOSE.
- **Keyframes (4):** f588 (-0.30 s) `scenes_a.py:655`; f596 (-0.05 s) `scenes_a.py:654`; f600 (+0.10 s) `scenes_a.py:611`; f615 (+0.60 s) `scenes_a.py:618`

### 3 · Why it looked promising

**c11** · 0:22.51–0:24.39 · frames 675–732

- **Caption:** Over **4,000** sessions, it did:
- **Spoken:** "Over four thousand sessions, it did."  ·  *template:* `Over **{p808_sessions}** sessions, it did:`
- **Visual:** P808's measured drift profile draws left to right with its 95% band; nodes green where they pass Bonferroni.
- **Keyframes (5):** f675 (+0.00 s) `scenes_a.py:875`; f680 (+0.15 s) `scenes_a.py:873`; f681 (+0.20 s) `scenes_a.py:890`; f681 (+0.20 s) `scenes_a.py:894`; f687 (+0.40 s) `scenes_a.py:877`

**c12** · 0:24.64–0:27.32 · frames 739–820

- **Caption:** **+5.3 basis points** by the close.
- **Spoken:** "plus five point three basis points, by the close."  ·  *template:* `**{p808_close_bp} basis points** by the close.`
- **Visual:** Ring at the close; +5.3 BP rises in the headroom with t and 12 OF 17 HORIZONS PASS BONFERRONI.
- **Keyframes (5):** f739 (+0.00 s) `scenes_a.py:907`; f741 (+0.05 s) `scenes_a.py:908`; f742 (+0.10 s) `scenes_a.py:909`; f748 (+0.30 s) `scenes_a.py:947`; f760 (+0.70 s) `scenes_a.py:923`

**c13** · 0:27.77–0:31.03 · frames 833–931

- **Caption:** As a trade: **+0.069R** before costs.
- **Spoken:** "As a trade, zero point zero six nine R, before costs."  ·  *template:* `As a trade: **{dv_gross}** before costs.`
- **Visual:** Chart shrinks to a thumbnail; AS A TRADE block; GROSS bar grows while +0.069R counts up.
- **Keyframes (7):** f824 (-0.30 s) `scenes_a.py:954`; f827 (-0.20 s) `scenes_a.py:874`; f830 (-0.10 s) `scenes_a.py:869`; f836 (+0.10 s) `scenes_a.py:783`; f836 (+0.10 s) `scenes_a.py:783`; f845 (+0.40 s) `scenes_a.py:809`; f845 (+0.40 s) `scenes_a.py:809`

### 4 · The realistic execution test

**c14** · 0:31.68–0:34.54 · frames 950–1036

- **Caption:** After base costs: **+0.046R**.
- **Spoken:** "After base costs: zero point zero four six R."  ·  *template:* `After base costs: **{dv_base}**.`
- **Visual:** OPTIMISTIC, then BASE (green) and CONSERVATIVE rows grow beside GROSS; red slices show what costs took.
- **Keyframes (6):** f950 (+0.00 s) `scenes_a.py:809`; f950 (+0.00 s) `scenes_a.py:809`; f964 (+0.45 s) `scenes_a.py:809`; f964 (+0.45 s) `scenes_a.py:809`; f995 (+1.50 s) `scenes_a.py:809`; f995 (+1.50 s) `scenes_a.py:809`

**c15** · 0:34.89–0:37.67 · frames 1047–1130

- **Caption:** Break-even: about **3.3 basis points**.
- **Spoken:** "Break-even: about three point three basis points."  ·  *template:* `Break-even: about **{breakeven_bp1} basis points**.`
- **Visual:** Round-trip cost axis: scenario ticks, green and red zones, BREAK-EVEN 3.29 BP line and ring.
- **Keyframes (10):** f1044 (-0.10 s) `scenes_a.py:972`; f1044 (-0.10 s) `scenes_a.py:973`; f1053 (+0.20 s) `scenes_a.py:988`; f1053 (+0.20 s) `scenes_a.py:996`; f1053 (+0.20 s) `scenes_a.py:1004`; f1059 (+0.40 s) `scenes_a.py:979`; f1062 (+0.50 s) `scenes_a.py:1010`; f1062 (+0.50 s) `scenes_a.py:1011`; f1071 (+0.80 s) `scenes_a.py:1014`; f1074 (+0.90 s) `scenes_a.py:1013`

**c16** · 0:38.02–0:40.21 · frames 1141–1206

- **Caption:** The broker's real spread? Never measured.
- **Spoken:** "The broker's real spread? Never measured."
- **Visual:** A '?' marker for the broker's real cost wobbles along the axis and never settles; NOT MEASURED, 0 SESSIONS.
- **Keyframes (4):** f1141 (+0.00 s) `scenes_a.py:1028`; f1141 (+0.00 s) `scenes_a.py:1029`; f1141 (+0.00 s) `scenes_a.py:1036`; f1159 (+0.60 s) `scenes_a.py:1039`

### 5 · The results

**c17** · 0:41.21–0:44.02 · frames 1236–1321

- **Caption:** In the held-out years: **+0.060R**.
- **Spoken:** "In the held-out years, zero point zero six zero R."  ·  *template:* `In the held-out years: **{ho_base}**.`
- **Visual:** Genuine cumulative-R curve, 2015-2022 in white, then the held-out years drawn in green inside the HELD OUT band; +0.060R counts up.
- **Keyframes (9):** f1236 (+0.00 s) `scenes_b.py:74`; f1236 (+0.00 s) `scenes_b.py:129`; f1242 (+0.20 s) `scenes_b.py:77`; f1251 (+0.50 s) `scenes_b.py:94`; f1251 (+0.50 s) `scenes_b.py:95`; f1251 (+0.50 s) `scenes_b.py:140`; f1251 (+0.50 s) `scenes_b.py:141`; f1251 (+0.50 s) `scenes_b.py:151`; f1278 (+1.40 s) `scenes_b.py:154`

**c18** · 0:44.37–0:46.26 · frames 1331–1388

- **Caption:** Positive in every period tested.
- **Spoken:** "Positive in every period tested."
- **Visual:** Under the axis, DISCOVERY, VALIDATION and HOLDOUT results rise in turn.
- **Keyframes (3):** f1333 (+0.05 s) `scenes_b.py:117`; f1343 (+0.40 s) `scenes_b.py:117`; f1354 (+0.75 s) `scenes_b.py:117`

### 6 · The critical question: real or luck?

**c19** · 0:46.76–0:47.52 · frames 1403–1425

- **Caption:** Real, or luck?
- **Spoken:** "Real, or luck?"
- **Visual:** Headline REAL, / OR LUCK? in episode 01's two-tone style.
- **Keyframes (3):** f1403 (+0.00 s) `scenes_b.py:180`; f1409 (+0.20 s) `scenes_b.py:187`; f1413 (+0.35 s) `scenes_b.py:182`

**c20** · 0:47.87–0:50.96 · frames 1436–1529

- **Caption:** Flip each trade's direction at random, **1,000** times:
- **Spoken:** "Flip each trade's direction at random, one thousand times."  ·  *template:* `Flip each trade's direction at random, **{rand_draws}** times:`
- **Visual:** 1,000 random-direction versions of the same trades fall into a histogram, in their recorded order.
- **Keyframes (2):** f1436 (+0.00 s) `scenes_b.py:214`; f1443 (+0.25 s) `scenes_b.py:210`

**c21** · 0:51.21–0:52.31 · frames 1536–1569

- **Caption:** only **8** do as well.
- **Spoken:** "Only eight do as well."  ·  *template:* `only **{rand_ge}** do as well.`
- **Visual:** The real directions' line rises at +0.046R; the eight draws as good light white; 8 OF 1,000, p 0.009.
- **Keyframes (6):** f1532 (-0.15 s) `scenes_b.py:248`; f1532 (-0.15 s) `scenes_b.py:250`; f1539 (+0.10 s) `scenes_b.py:228`; f1542 (+0.20 s) `scenes_b.py:255`; f1545 (+0.30 s) `scenes_b.py:254`; f1551 (+0.50 s) `scenes_b.py:268`

**c22** · 0:52.66–0:54.15 · frames 1580–1624

- **Caption:** The direction isn't a coin flip.
- **Spoken:** "The direction isn't a coin flip."
- **Visual:** NOT A COIN FLIP; THE OPENING DIRECTION CARRIES INFORMATION.
- **Keyframes (2):** f1580 (+0.00 s) `scenes_b.py:291`; f1595 (+0.50 s) `scenes_b.py:296`

**c23** · 0:54.60–0:56.53 · frames 1638–1696

- **Caption:** But drop the best **1%** of trades,
- **Spoken:** "But drop the best one percent of trades,"  ·  *template:* `But drop the best **{top1_pct}** of trades,`
- **Visual:** Every trade sorted by result draws; the best 1% (29 trades) light green at the right edge; the average gauge appears.
- **Keyframes (7):** f1627 (-0.35 s) `scenes_b.py:190`; f1632 (-0.20 s) `scenes_b.py:193`; f1632 (-0.20 s) `scenes_b.py:194`; f1635 (-0.10 s) `scenes_b.py:337`; f1647 (+0.30 s) `scenes_b.py:368`; f1659 (+0.70 s) `scenes_b.py:346`; f1662 (+0.80 s) `scenes_b.py:348`

**c24** · 0:56.65–0:58.13 · frames 1700–1744

- **Caption:** and the average turns negative.
- **Spoken:** "and the average turns negative."
- **Visual:** The 29 lift away; the average marker slides from +0.046R across zero to -0.0025R and turns red.
- **Keyframes (4):** f1698 (-0.05 s) `scenes_b.py:343`; f1706 (+0.20 s) `scenes_b.py:378`; f1707 (+0.25 s) `scenes_b.py:374`; f1726 (+0.90 s) `scenes_b.py:391`

### 7 · What Aurum learned

**c25** · 0:58.78–1:01.08 · frames 1763–1832

- **Caption:** It misses the pre-registered significance bar.
- **Spoken:** "It misses the pre-registered significance bar."
- **Visual:** Holm-adjusted p for discovery and validation slide along a log axis and stop short of the 0.05 pass zone; BAR NOT CLEARED.
- **Keyframes (5):** f1757 (-0.20 s) `scenes_b.py:417`; f1763 (+0.00 s) `scenes_b.py:435`; f1774 (+0.35 s) `scenes_b.py:458`; f1787 (+0.80 s) `scenes_b.py:458`; f1808 (+1.50 s) `scenes_b.py:476`

**c26** · 1:01.43–1:03.93 · frames 1843–1918

- **Caption:** Confirming it would take about **15 years** of data.
- **Spoken:** "Confirming it would take about fifteen years of data."  ·  *template:* `Confirming it would take about **{years_needed} years** of data.`
- **Visual:** TESTED vs NEEDED trading dates as bars; =15 YEARS rises.
- **Keyframes (4):** f1840 (-0.10 s) `scenes_b.py:480`; f1846 (+0.10 s) `scenes_b.py:500`; f1861 (+0.60 s) `scenes_b.py:506`; f1879 (+1.20 s) `scenes_b.py:516`

### 8 · The conclusion

**c27** · 1:04.58–1:05.61 · frames 1937–1968

- **Caption:** So: close.
- **Spoken:** "So: close."
- **Visual:** Verdict: +0.046R header, then CLOSE? YES.
- **Keyframes (3):** f1921 (-0.55 s) `scenes_b.py:550`; f1937 (+0.00 s) `scenes_b.py:585`; f1951 (+0.45 s) `scenes_b.py:587`

**c28** · 1:05.86–1:06.90 · frames 1976–2007

- **Caption:** But close isn't proof.
- **Spoken:** "But close isn't proof."
- **Visual:** PROVEN? NO. in red; impact.
- **Keyframes (2):** f1976 (+0.00 s) `scenes_b.py:589`; f1989 (+0.45 s) `scenes_b.py:591`

**c29** · 1:07.25–1:09.58 · frames 2018–2087

- **Caption:** Until costs are measured and new data agrees,
- **Spoken:** "Until costs are measured and new data agrees,"
- **Visual:** BROKER COST AT 09:35: NOT MEASURED; NEW, UNTOUCHED DATA: NOT YET.
- **Keyframes (3):** f2015 (-0.10 s) `scenes_b.py:593`; f2018 (+0.00 s) `scenes_b.py:600`; f2045 (+0.90 s) `scenes_b.py:602`

**c30** · 1:09.70–1:11.06 · frames 2091–2132

- **Caption:** it's still a hypothesis.
- **Spoken:** "it's still a hypothesis."
- **Visual:** POSITIVE BACKTEST / not-equal / PROVEN EDGE, in episode 01's grammar.
- **Keyframes (4):** f2073 (-0.60 s) `scenes_b.py:610`; f2077 (-0.45 s) `scenes_b.py:613`; f2089 (-0.05 s) `scenes_b.py:617`; f2100 (+0.30 s) `scenes_b.py:619`

### End card

**c31** · 1:12.06–1:13.99 · frames 2162–2220

- **Caption:** Aurum research: **inconclusive**.
- **Spoken:** "Aurum research: inconclusive."
- **Visual:** Aurum end card: green bar grows, AURUM, QUANTITATIVE RESEARCH, source and status lines.
- **Keyframes (1):** f2145 (-0.55 s) `scenes_b.py:628`

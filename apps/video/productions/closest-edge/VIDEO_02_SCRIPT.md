# Video 02 — script and frame-accurate narration map

**Aurum Research 02: The Closest Edge.** The opening-drift strategy (P808 → P911 H1 → P912), told in episode 01's structure and pacing. Why this strategy: `VIDEO_02_STRATEGY_SELECTION.md`. Where every figure comes from: `VIDEO_02_EVIDENCE_MAP.md`.

**Duration** 74.99 s (2250 frames at 30 fps) · **30 lines**, 220 words, 63.5 s of speech (episode 01: 185 words, 56.3 s, 66.6 s).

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
| 5 · The results | 0:40.31 | 0:46.31 | 1209–1389 | c17–c17 |
| 6 · The critical question: real or luck? | 0:46.21 | 0:58.33 | 1386–1750 | c19–c24 |
| 7 · What Aurum learned | 0:58.23 | 1:04.13 | 1747–1924 | c25–c26 |
| 8 · The conclusion | 1:04.03 | 1:11.61 | 1921–2148 | c27–c30 |
| End card | 1:11.51 | 1:14.99 | 2145–2250 | c31–c31 |

## Narration and animation, line by line

Times are final seconds; frames at 30 fps. *Visual* is what the line shows; *keyframes* are every animation event tied to the line, exported from the scene code (`scripts/export_timeline.py`), with its frame and source line.

### 1 · The hook: Aurum's research log

**c01** · 0:00.33–0:02.66 · frames 10–80

- **Caption:** Aurum has looked at **27** trading ideas.
- **Spoken:** "Aurum has looked at twenty-seven trading ideas."  ·  *template:* `Aurum has looked at **{log_families}** trading ideas.`
- **Visual:** 27 tiles rise in, one per idea in Aurum's research log, as the headline counts them: 27 TRADING IDEAS.
- **Keyframes (4):** f10 (+0.00 s) `scenes_a.py:157`; f10 (+0.00 s) `scenes_a.py:268`; f11 (+0.05 s) `scenes_a.py:149`; f19 (+0.30 s) `scenes_a.py:283`

**c02** · 0:02.96–0:04.41 · frames 89–132

- **Caption:** None is proven to make money.
- **Spoken:** "None is proven to make money."
- **Visual:** Each tile stamps its recorded status (REJECTED, DISPROVEN, UNTESTED...); NONE PROVEN. rises in grey.
- **Keyframes (2):** f102 (+0.10 s) `scenes_a.py:273`; f104 (+0.15 s) `scenes_a.py:150`

**c03** · 0:04.71–0:06.24 · frames 141–187

- **Caption:** But one hasn't been ruled out yet.
- **Spoken:** "But one hasn't been ruled out yet."
- **Visual:** Every tile dims except S14 OPENING DRIFT: green frame, ring pop, STILL OPEN; it grows as the rest recede.
- **Keyframes (4):** f175 (+0.00 s) `scenes_a.py:151`; f189 (+0.45 s) `scenes_a.py:152`; f190 (+0.50 s) `scenes_a.py:156`; f211 (+1.20 s) `scenes_a.py:267`

### 2 · The trading opportunity: the rule

**c04** · 0:06.74–0:09.05 · frames 202–271

- **Caption:** The US stock market opens at **9:30**.
- **Spoken:** "The US stock market opens at nine thirty."  ·  *template:* `The US stock market opens at **{rule_open_12h}**.`
- **Visual:** Example day, 1-minute candles: the early bars dim, the 9:30 line and the opening price wipe in. Headline 9:30 · THE MARKET OPENS.
- **Keyframes (8):** f208 (-0.90 s) `scenes_a.py:393`; f217 (-0.60 s) `scenes_a.py:376`; f229 (-0.20 s) `scenes_a.py:646`; f229 (-0.20 s) `scenes_a.py:648`; f234 (-0.05 s) `scenes_a.py:654`; f235 (+0.00 s) `scenes_a.py:631`; f238 (+0.10 s) `scenes_a.py:408`; f250 (+0.50 s) `scenes_a.py:421`

**c05** · 0:09.35–0:10.72 · frames 280–322

- **Caption:** Watch the first **5 minutes**.
- **Spoken:** "Watch the first five minutes."  ·  *template:* `Watch the first **{rule_window_min} minutes**.`
- **Visual:** The first five 1-minute candles develop one by one; FIRST 5 MINUTES bracket.
- **Keyframes (5):** f278 (-0.30 s) `scenes_a.py:655`; f285 (-0.05 s) `scenes_a.py:654`; f288 (+0.05 s) `scenes_a.py:425`; f317 (+1.00 s) `scenes_a.py:442`; f321 (+1.15 s) `scenes_a.py:425`

**c06** · 0:11.02–0:12.44 · frames 331–373

- **Caption:** Price went up? Buy.
- **Spoken:** "Price went up? Buy."
- **Visual:** Green line from the 9:30 open to the 9:34 close; WENT UP: BUY; camera eases right; entry ring and BUY 9:35.
- **Keyframes (11):** f330 (-0.30 s) `scenes_a.py:655`; f337 (-0.05 s) `scenes_a.py:654`; f339 (+0.00 s) `scenes_a.py:462`; f343 (+0.15 s) `scenes_a.py:480`; f345 (+0.20 s) `scenes_a.py:377`; f366 (+0.90 s) `scenes_a.py:378`; f366 (+0.90 s) `scenes_a.py:426`; f366 (+0.90 s) `scenes_a.py:486`; f367 (+0.95 s) `scenes_a.py:488`; f369 (+1.00 s) `scenes_a.py:495`; f369 (+1.00 s) `scenes_a.py:501`

**c07** · 0:12.69–0:14.38 · frames 381–431

- **Caption:** Went down? Bet on it falling.
- **Spoken:** "Went down? Bet on it falling."
- **Visual:** Legend adds WENT DOWN: BET ON A FALL in red.
- **Keyframes (3):** f395 (-0.30 s) `scenes_a.py:655`; f403 (-0.05 s) `scenes_a.py:654`; f409 (+0.15 s) `scenes_a.py:480`

**c08** · 0:14.63–0:17.60 · frames 439–528

- **Caption:** A safety exit limits the loss to about **$1,000**.
- **Spoken:** "A safety exit limits the loss to about a thousand dollars."  ·  *template:* `A safety exit limits the loss to about **{stake_usd}**.`
- **Visual:** Camera pulls back; the SAFETY EXIT line wipes in below the entry at half a normal day's move (bracket: A NORMAL DAY'S MOVE, red half); dollar scale: $0 at the entry, −$1,000 at the exit.
- **Keyframes (13):** f436 (-0.30 s) `scenes_a.py:655`; f444 (-0.05 s) `scenes_a.py:654`; f445 (+0.00 s) `scenes_a.py:379`; f445 (+0.00 s) `scenes_a.py:481`; f451 (+0.20 s) `scenes_a.py:442`; f457 (+0.40 s) `scenes_a.py:515`; f463 (+0.60 s) `scenes_a.py:532`; f472 (+0.90 s) `scenes_a.py:380`; f472 (+0.90 s) `scenes_a.py:517`; f475 (+1.00 s) `scenes_a.py:519`; f478 (+1.10 s) `scenes_a.py:540`; f481 (+1.20 s) `scenes_a.py:547`; f487 (+1.40 s) `scenes_a.py:572`

**c09** · 0:17.90–0:20.36 · frames 537–611

- **Caption:** Otherwise, out at **3:55**, near the close.
- **Spoken:** "Otherwise, out at three fifty-five, near the close."  ·  *template:* `Otherwise, out at **{rule_exit_12h}**, near the close.`
- **Visual:** Camera pulls back to the whole day; candles stream to 3:55; OUT AT 3:55, JUST BEFORE THE CLOSE, exit ring.
- **Keyframes (15):** f514 (-0.30 s) `scenes_a.py:655`; f521 (-0.05 s) `scenes_a.py:654`; f526 (+0.10 s) `scenes_a.py:381`; f526 (+0.10 s) `scenes_a.py:428`; f526 (+0.10 s) `scenes_a.py:502`; f526 (+0.10 s) `scenes_a.py:548`; f527 (+0.15 s) `scenes_a.py:427`; f529 (+0.20 s) `scenes_a.py:463`; f553 (+1.00 s) `scenes_a.py:578`; f553 (+1.00 s) `scenes_a.py:580`; f556 (+1.10 s) `scenes_a.py:582`; f559 (+1.20 s) `scenes_a.py:382`; f586 (+2.10 s) `scenes_a.py:427`; f586 (+2.10 s) `scenes_a.py:606`; f586 (+2.10 s) `scenes_a.py:608`

**c10** · 0:20.61–0:22.48 · frames 618–674

- **Caption:** The bet: the first move keeps going.
- **Spoken:** "The bet: the first move keeps going."
- **Visual:** Green line from entry to exit: THE FIRST MOVE, HELD ALL DAY.
- **Keyframes (4):** f588 (-0.30 s) `scenes_a.py:655`; f596 (-0.05 s) `scenes_a.py:654`; f600 (+0.10 s) `scenes_a.py:611`; f615 (+0.60 s) `scenes_a.py:618`

### 3 · Why it looked promising

**c11** · 0:22.98–0:25.62 · frames 689–768

- **Caption:** Over **4,000** past days, on average, it did.
- **Spoken:** "Over four thousand past days, on average, it did."  ·  *template:* `Over **{p808_sessions}** past days, on average, it did.`
- **Visual:** P808's measured average move in the first direction draws left to right with its range of uncertainty.
- **Keyframes (5):** f675 (+0.00 s) `scenes_a.py:882`; f680 (+0.15 s) `scenes_a.py:880`; f681 (+0.20 s) `scenes_a.py:897`; f681 (+0.20 s) `scenes_a.py:901`; f687 (+0.40 s) `scenes_a.py:884`

**c12** · 0:25.87–0:28.40 · frames 776–852

- **Caption:** Only by about **5¢** per hundred dollars.
- **Spoken:** "Only by about five cents per hundred dollars."  ·  *template:* `Only by about **{drift_cents}** per hundred dollars.`
- **Visual:** Ring at the close; ABOUT 5¢ / PER $100 BY THE CLOSE rises beside it.
- **Keyframes (5):** f739 (+0.00 s) `scenes_a.py:914`; f741 (+0.05 s) `scenes_a.py:915`; f742 (+0.10 s) `scenes_a.py:916`; f748 (+0.30 s) `scenes_a.py:954`; f760 (+0.70 s) `scenes_a.py:930`

**c13** · 0:28.80–0:31.91 · frames 864–957

- **Caption:** Tested: about **$69** a trade, before costs.
- **Spoken:** "Tested, about sixty-nine dollars a trade, before costs."  ·  *template:* `Tested: about **{usd_gross}** a trade, before costs.`
- **Visual:** Chart shrinks to a thumbnail; AVERAGE RESULT PER TRADE, RISKING $1,000; the BEFORE COSTS bar grows while $69 counts up.
- **Keyframes (7):** f824 (-0.30 s) `scenes_a.py:961`; f827 (-0.20 s) `scenes_a.py:881`; f830 (-0.10 s) `scenes_a.py:876`; f836 (+0.10 s) `scenes_a.py:783`; f836 (+0.10 s) `scenes_a.py:783`; f845 (+0.40 s) `scenes_a.py:809`; f845 (+0.40 s) `scenes_a.py:809`

### 4 · The realistic execution test

**c14** · 0:32.41–0:35.20 · frames 972–1056

- **Caption:** After normal trading costs: **$46**.
- **Spoken:** "After normal trading costs, forty-six dollars."  ·  *template:* `After normal trading costs: **{usd_base}**.`
- **Visual:** LOW COSTS, then NORMAL COSTS (green) and HIGH COSTS rows grow beside BEFORE COSTS; red shows what costs took.
- **Keyframes (6):** f950 (+0.00 s) `scenes_a.py:809`; f950 (+0.00 s) `scenes_a.py:809`; f964 (+0.45 s) `scenes_a.py:809`; f964 (+0.45 s) `scenes_a.py:809`; f995 (+1.50 s) `scenes_a.py:809`; f995 (+1.50 s) `scenes_a.py:809`

**c15** · 0:35.50–0:38.76 · frames 1065–1163

- **Caption:** Costs over **3.3¢** per hundred dollars wipe it out.
- **Spoken:** "Costs over three point three cents per hundred dollars wipe it out."  ·  *template:* `Costs over **{be_cents}** per hundred dollars wipe it out.`
- **Visual:** A cost ruler in cents per $100 traded: the three cost levels, a green zone and a red zone, BREAK-EVEN 3.3¢ line and ring.
- **Keyframes (10):** f1044 (-0.10 s) `scenes_a.py:979`; f1044 (-0.10 s) `scenes_a.py:980`; f1053 (+0.20 s) `scenes_a.py:995`; f1053 (+0.20 s) `scenes_a.py:1003`; f1053 (+0.20 s) `scenes_a.py:1011`; f1059 (+0.40 s) `scenes_a.py:986`; f1062 (+0.50 s) `scenes_a.py:1017`; f1062 (+0.50 s) `scenes_a.py:1018`; f1071 (+0.80 s) `scenes_a.py:1021`; f1074 (+0.90 s) `scenes_a.py:1020`

**c16** · 0:39.01–0:41.24 · frames 1170–1237

- **Caption:** Our broker's real costs? Not measured yet.
- **Spoken:** "Our broker's real costs? Not measured yet."
- **Visual:** A '?' for the broker's real cost wobbles along the ruler and never settles; OUR BROKER'S REAL COST: NOT MEASURED.
- **Keyframes (4):** f1141 (+0.00 s) `scenes_a.py:1035`; f1141 (+0.00 s) `scenes_a.py:1036`; f1141 (+0.00 s) `scenes_a.py:1043`; f1159 (+0.60 s) `scenes_a.py:1046`

### 5 · The results

**c17** · 0:41.94–0:44.78 · frames 1258–1343

- **Caption:** In years saved for a final check: **$60** a trade.
- **Spoken:** "In years saved for a final check, sixty dollars a trade."  ·  *template:* `In years saved for a final check: **{usd_ho}** a trade.`
- **Visual:** The real running total of every test trade: 2015-2022 in white, then the final-check years in green inside the FINAL CHECK band; $60 counts up; under the chart FIRST LOOK, SECOND LOOK and FINAL CHECK results rise in turn, all above zero.
- **Keyframes (9):** f1236 (+0.00 s) `scenes_b.py:74`; f1236 (+0.00 s) `scenes_b.py:129`; f1242 (+0.20 s) `scenes_b.py:77`; f1251 (+0.50 s) `scenes_b.py:94`; f1251 (+0.50 s) `scenes_b.py:95`; f1251 (+0.50 s) `scenes_b.py:140`; f1251 (+0.50 s) `scenes_b.py:141`; f1251 (+0.50 s) `scenes_b.py:151`; f1278 (+1.40 s) `scenes_b.py:154`

### 6 · The critical question: real or luck?

**c19** · 0:45.23–0:46.24 · frames 1357–1387

- **Caption:** Real, or just luck?
- **Spoken:** "Real, or just luck?"
- **Visual:** Headline REAL, / OR LUCK? in episode 01's two-tone style.
- **Keyframes (3):** f1403 (+0.00 s) `scenes_b.py:180`; f1409 (+0.20 s) `scenes_b.py:187`; f1413 (+0.35 s) `scenes_b.py:182`

**c20** · 0:46.54–0:49.49 · frames 1396–1485

- **Caption:** We let coin flips pick the direction, **1,000** times.
- **Spoken:** "We let coin flips pick the direction, one thousand times."  ·  *template:* `We let coin flips pick the direction, **{rand_draws}** times.`
- **Visual:** 1,000 coin-flip versions of the same trades fall into a histogram, in their recorded order.
- **Keyframes (2):** f1436 (+0.00 s) `scenes_b.py:214`; f1443 (+0.25 s) `scenes_b.py:210`

**c21** · 0:49.74–0:51.15 · frames 1492–1535

- **Caption:** Only **8** of those did as well.
- **Spoken:** "Only eight of those did as well."  ·  *template:* `Only **{rand_ge}** of those did as well.`
- **Visual:** The real rule's line rises at $46; the eight versions as good light white; 8 OF 1,000 DID AS WELL.
- **Keyframes (6):** f1532 (-0.15 s) `scenes_b.py:248`; f1532 (-0.15 s) `scenes_b.py:250`; f1539 (+0.10 s) `scenes_b.py:228`; f1542 (+0.20 s) `scenes_b.py:255`; f1545 (+0.30 s) `scenes_b.py:254`; f1551 (+0.50 s) `scenes_b.py:268`

**c22** · 0:51.45–0:53.15 · frames 1544–1594

- **Caption:** So the first move means something.
- **Spoken:** "So the first move means something."
- **Visual:** NOT A COIN FLIP; THE FIRST MOVE REALLY TELLS US SOMETHING.
- **Keyframes (2):** f1580 (+0.00 s) `scenes_b.py:291`; f1595 (+0.50 s) `scenes_b.py:296`

**c23** · 0:53.59–0:56.54 · frames 1608–1696

- **Caption:** But remove its best **29** trades, just **1%**,
- **Spoken:** "But remove its best twenty-nine trades, just one percent,"  ·  *template:* `But remove its best **{top1_n}** trades, just **{top1_pct}**,`
- **Visual:** All 2,973 trades, worst to best; the best 1% (29 trades) light green at the right edge; the average gauge appears.
- **Keyframes (7):** f1627 (-0.35 s) `scenes_b.py:190`; f1632 (-0.20 s) `scenes_b.py:193`; f1632 (-0.20 s) `scenes_b.py:194`; f1635 (-0.10 s) `scenes_b.py:337`; f1647 (+0.30 s) `scenes_b.py:368`; f1659 (+0.70 s) `scenes_b.py:346`; f1662 (+0.80 s) `scenes_b.py:348`

**c24** · 0:56.66–0:58.55 · frames 1700–1756

- **Caption:** and the rest lose a little, on average.
- **Spoken:** "and the rest lose a little, on average."
- **Visual:** The 29 lift away; the average marker slides from $46 across zero to −$2.50 and turns red.
- **Keyframes (4):** f1698 (-0.05 s) `scenes_b.py:343`; f1706 (+0.20 s) `scenes_b.py:378`; f1707 (+0.25 s) `scenes_b.py:374`; f1726 (+0.90 s) `scenes_b.py:391`

### 7 · What Aurum learned

**c25** · 0:59.05–1:01.49 · frames 1771–1845

- **Caption:** It also missed the pass mark we set in advance.
- **Spoken:** "It also missed the pass mark we set in advance."
- **Visual:** Two evidence bars, one per test period, grow toward a green PASS MARK line and stop short; DIDN'T PASS.
- **Keyframes (5):** f1757 (-0.20 s) `scenes_b.py:417`; f1763 (+0.00 s) `scenes_b.py:435`; f1774 (+0.35 s) `scenes_b.py:458`; f1787 (+0.80 s) `scenes_b.py:458`; f1808 (+1.50 s) `scenes_b.py:476`

**c26** · 1:01.74–1:04.20 · frames 1852–1926

- **Caption:** To be sure, we'd need about **15 years** of data.
- **Spoken:** "To be sure, we'd need about fifteen years of data."  ·  *template:* `To be sure, we'd need about **{years_needed} years** of data.`
- **Visual:** WE TESTED vs NEEDED trading days as bars; ABOUT 15 YEARS rises.
- **Keyframes (4):** f1840 (-0.10 s) `scenes_b.py:480`; f1846 (+0.10 s) `scenes_b.py:500`; f1861 (+0.60 s) `scenes_b.py:506`; f1879 (+1.20 s) `scenes_b.py:516`

### 8 · The conclusion

**c27** · 1:04.70–1:05.73 · frames 1941–1972

- **Caption:** So: close.
- **Spoken:** "So: close."
- **Visual:** Verdict: $46 header, then CLOSE? YES.
- **Keyframes (3):** f1921 (-0.55 s) `scenes_b.py:550`; f1937 (+0.00 s) `scenes_b.py:585`; f1951 (+0.45 s) `scenes_b.py:587`

**c28** · 1:05.98–1:07.02 · frames 1979–2011

- **Caption:** But close isn't proof.
- **Spoken:** "But close isn't proof."
- **Visual:** PROVEN? NO. in red; impact.
- **Keyframes (2):** f1976 (+0.00 s) `scenes_b.py:589`; f1989 (+0.45 s) `scenes_b.py:591`

**c29** · 1:07.32–1:09.68 · frames 2020–2090

- **Caption:** Until real costs are known and new data agrees,
- **Spoken:** "Until real costs are known and new data agrees,"
- **Visual:** OUR BROKER'S REAL COSTS: NOT MEASURED; NEW DATA AGREES: NOT YET.
- **Keyframes (3):** f2015 (-0.10 s) `scenes_b.py:593`; f2018 (+0.00 s) `scenes_b.py:600`; f2045 (+0.90 s) `scenes_b.py:602`

**c30** · 1:09.80–1:11.07 · frames 2094–2132

- **Caption:** it's still just an idea.
- **Spoken:** "it's still just an idea."
- **Visual:** GOOD PAST RESULTS / not-equal / PROOF, in episode 01's grammar.
- **Keyframes (4):** f2073 (-0.60 s) `scenes_b.py:610`; f2077 (-0.45 s) `scenes_b.py:613`; f2089 (-0.05 s) `scenes_b.py:617`; f2100 (+0.30 s) `scenes_b.py:619`

### End card

**c31** · 1:11.77–1:13.93 · frames 2153–2218

- **Caption:** Verdict: **not proven**, not ruled out.
- **Spoken:** "Verdict: not proven, not ruled out."
- **Visual:** Aurum end card: green bar grows, AURUM, QUANTITATIVE RESEARCH, source and status lines.
- **Keyframes (1):** f2145 (-0.55 s) `scenes_b.py:628`

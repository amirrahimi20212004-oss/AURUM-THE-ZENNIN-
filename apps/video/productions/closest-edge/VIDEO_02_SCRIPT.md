# Video 02 — script and frame-accurate narration map

**Aurum Research 02: The Closest Edge.** The opening-drift strategy (P808 → P911 H1 → P912), told in episode 01's structure and pacing. Why this strategy: `VIDEO_02_STRATEGY_SELECTION.md`. Where every figure comes from: `VIDEO_02_EVIDENCE_MAP.md`.

**Duration** 88.56 s (2657 frames at 30 fps) · **30 lines**, 236 words, 72.6 s of speech (episode 01: 185 words, 56.3 s, 66.6 s).

## The story in one paragraph

Aurum's research log holds 27 strategy families and none is a proven, profitable edge, but one has not been ruled out: trade the direction of the first 5 minutes of the New York session, stop at 0.5 × D20, exit at 15:55. An earlier study saw the opening move persist (+5.3 bp by the close over 4,000 sessions). As a trade it made +0.069R before costs, +0.046R after assumed base costs, and +0.060R in the held-out years. Its direction beats 1,000 random-direction versions of itself (only 8 do as well), but without its best 1% of trades the average is −0.0025R, it misses the pre-registered significance bar, and confirming it would take about 15 years of data. The broker's real spread has never been measured. Close, but not proof: a hypothesis.

## Rules the script follows

- **No typed figures.** Every figure in a caption or a spoken line is a template (`{dv_base}` shows `+0.046R`; `{dv_base:speak}` says "zero point zero four six R"), filled from `project/evidence.json`. QA fails a line with a typed digit.
- **No profit language.** "Proven", "profitable", "edge" appear only negated or as a question (QA lint).
- **One phrase per caption; the punctuation sets the pauses.** Each sentence is spoken in one pass and rests at every mark: comma 0.22 s, colon or dash 0.32 s, full stop 0.45 s, question or ellipsis 0.50 s, plus 0.25 s when a new scene begins (`scripts/ce/voice.py`). Those rests are the timeline's pauses.

## Voice

Festival `cmu_us_slt_arctic_hts` at rate 1.2, the series' licensed local voice (EST-2003 / BSD-3 (CMU ARCTIC; permits use for any purpose)). To use the creative director's own voice or an authorised synthetic one, record each line to `assets/audio/narration/human/<line>.wav` (48 kHz, mono, 16-bit). The timeline, every keyframe and the captions re-time to the new lengths automatically; re-render with `scripts/render.py`.

## Scenes

| scene | in | out | frames | lines |
|---|---|---|---|---|
| 1 · The hook: Aurum's research log | 0:00.00 | 0:07.61 | 0–228 | c01–c03 |
| 2 · The trading opportunity: the rule | 0:07.50 | 0:26.70 | 225–801 | c04–c10 |
| 3 · Why it looked promising | 0:26.61 | 0:37.65 | 798–1130 | c11–c13 |
| 4 · The realistic execution test | 0:37.65 | 0:48.48 | 1130–1455 | c14–c16 |
| 5 · The results | 0:48.38 | 0:52.62 | 1452–1579 | c17–c17 |
| 6 · The critical question: real or luck? | 0:52.52 | 1:09.79 | 1576–2094 | c19–c24 |
| 7 · What Aurum learned | 1:09.69 | 1:16.25 | 2091–2287 | c25–c26 |
| 8 · The conclusion | 1:16.14 | 1:24.08 | 2284–2522 | c27–c30 |
| End card | 1:23.98 | 1:28.56 | 2519–2657 | c31–c31 |

## Narration and animation, line by line

Times are final seconds; frames at 30 fps. *Visual* is what the line shows; *keyframes* are every animation event tied to the line, exported from the scene code (`scripts/export_timeline.py`), with its frame and source line.

### 1 · The hook: Aurum's research log

**c01** · 0:00.33–0:02.65 · frames 10–79

- **Caption:** Aurum has looked at **27** trading ideas.
- **Spoken:** "Aurum has looked at twenty-seven trading ideas."  ·  *template:* `Aurum has looked at **{log_families}** trading ideas.`
- **Visual:** 27 tiles rise in, one per idea in Aurum's research log, as the headline counts them: 27 TRADING IDEAS.
- **Keyframes (4):** f10 (+0.00 s) `scenes_a.py:157`; f10 (+0.00 s) `scenes_a.py:268`; f11 (+0.05 s) `scenes_a.py:149`; f19 (+0.30 s) `scenes_a.py:283`

**c02** · 0:03.10–0:04.98 · frames 93–149

- **Caption:** None of them is proven to make money.
- **Spoken:** "None of them is proven to make money."
- **Visual:** Each tile stamps its recorded status (REJECTED, DISPROVEN, UNTESTED...); NONE PROVEN. rises in grey.
- **Keyframes (2):** f96 (+0.10 s) `scenes_a.py:273`; f97 (+0.15 s) `scenes_a.py:150`

**c03** · 0:05.43–0:07.36 · frames 163–221

- **Caption:** But one hasn't been ruled out — yet.
- **Spoken:** "But one hasn't been ruled out — yet."
- **Visual:** Every tile dims except S14 OPENING DRIFT: green frame, ring pop, STILL OPEN; it grows as the rest recede.
- **Keyframes (4):** f163 (+0.00 s) `scenes_a.py:151`; f176 (+0.45 s) `scenes_a.py:152`; f178 (+0.50 s) `scenes_a.py:156`; f199 (+1.20 s) `scenes_a.py:267`

### 2 · The trading opportunity: the rule

**c04** · 0:08.05–0:10.37 · frames 242–311

- **Caption:** The US stock market opens at **9:30**.
- **Spoken:** "The US stock market opens at nine thirty."  ·  *template:* `The US stock market opens at **{rule_open_12h}**.`
- **Visual:** Example day, 1-minute candles: the early bars dim, the 9:30 line and the opening price wipe in. Headline 9:30 · THE MARKET OPENS.
- **Keyframes (8):** f215 (-0.90 s) `scenes_a.py:392`; f224 (-0.60 s) `scenes_a.py:376`; f236 (-0.20 s) `scenes_a.py:652`; f236 (-0.20 s) `scenes_a.py:654`; f240 (-0.05 s) `scenes_a.py:660`; f242 (+0.00 s) `scenes_a.py:637`; f245 (+0.10 s) `scenes_a.py:407`; f257 (+0.50 s) `scenes_a.py:420`

**c05** · 0:10.81–0:12.18 · frames 324–365

- **Caption:** Watch the first **5 minutes**.
- **Spoken:** "Watch the first five minutes."  ·  *template:* `Watch the first **{rule_window_min} minutes**.`
- **Visual:** The first five 1-minute candles develop one by one; FIRST 5 MINUTES bracket.
- **Keyframes (5):** f315 (-0.30 s) `scenes_a.py:661`; f323 (-0.05 s) `scenes_a.py:660`; f326 (+0.05 s) `scenes_a.py:424`; f354 (+1.00 s) `scenes_a.py:441`; f359 (+1.15 s) `scenes_a.py:424`

**c06** · 0:12.62–0:14.38 · frames 379–432

- **Caption:** Price went up? Then buy.
- **Spoken:** "Price went up? Then buy."
- **Visual:** Green line from the 9:30 open to the 9:34 close; WENT UP: BUY; camera eases right; entry ring and BUY 9:35.
- **Keyframes (11):** f370 (-0.30 s) `scenes_a.py:661`; f377 (-0.05 s) `scenes_a.py:660`; f379 (+0.00 s) `scenes_a.py:461`; f383 (+0.15 s) `scenes_a.py:479`; f385 (+0.20 s) `scenes_a.py:377`; f406 (+0.90 s) `scenes_a.py:378`; f406 (+0.90 s) `scenes_a.py:425`; f406 (+0.90 s) `scenes_a.py:485`; f407 (+0.95 s) `scenes_a.py:487`; f409 (+1.00 s) `scenes_a.py:494`; f409 (+1.00 s) `scenes_a.py:500`

**c07** · 0:14.84–0:16.77 · frames 445–503

- **Caption:** Went down? Bet on it falling.
- **Spoken:** "Went down? Bet on it falling."
- **Visual:** Legend adds WENT DOWN: BET ON A FALL in red.
- **Keyframes (3):** f436 (-0.30 s) `scenes_a.py:661`; f444 (-0.05 s) `scenes_a.py:660`; f450 (+0.15 s) `scenes_a.py:479`

**c08** · 0:17.23–0:20.53 · frames 517–616

- **Caption:** A safety exit limits any loss, to about **$1,000**.
- **Spoken:** "A safety exit limits any loss, to about a thousand dollars."  ·  *template:* `A safety exit limits any loss, to about **{stake_usd}**.`
- **Visual:** Camera pulls back; the SAFETY EXIT line wipes in below the entry at half a normal day's move (bracket: A NORMAL DAY'S MOVE, red half); dollar scale: $0 at the entry, −$1,000 at the exit.
- **Keyframes (13):** f508 (-0.30 s) `scenes_a.py:661`; f515 (-0.05 s) `scenes_a.py:660`; f517 (+0.00 s) `scenes_a.py:379`; f517 (+0.00 s) `scenes_a.py:480`; f523 (+0.20 s) `scenes_a.py:441`; f529 (+0.40 s) `scenes_a.py:514`; f535 (+0.60 s) `scenes_a.py:531`; f544 (+0.90 s) `scenes_a.py:380`; f544 (+0.90 s) `scenes_a.py:516`; f547 (+1.00 s) `scenes_a.py:518`; f550 (+1.10 s) `scenes_a.py:539`; f553 (+1.20 s) `scenes_a.py:546`; f556 (+1.30 s) `scenes_a.py:570`

**c09** · 0:20.98–0:24.01 · frames 629–720

- **Caption:** Otherwise, get out at **3:55**, near the close.
- **Spoken:** "Otherwise, get out at three fifty-five, near the close."  ·  *template:* `Otherwise, get out at **{rule_exit_12h}**, near the close.`
- **Visual:** Camera pulls back to the whole day; candles stream to 3:55; OUT AT 3:55, JUST BEFORE THE CLOSE, exit ring.
- **Keyframes (16):** f620 (-0.30 s) `scenes_a.py:661`; f628 (-0.05 s) `scenes_a.py:660`; f632 (+0.10 s) `scenes_a.py:381`; f632 (+0.10 s) `scenes_a.py:427`; f632 (+0.10 s) `scenes_a.py:501`; f632 (+0.10 s) `scenes_a.py:547`; f632 (+0.10 s) `scenes_a.py:570`; f634 (+0.15 s) `scenes_a.py:426`; f635 (+0.20 s) `scenes_a.py:462`; f659 (+1.00 s) `scenes_a.py:584`; f659 (+1.00 s) `scenes_a.py:586`; f662 (+1.10 s) `scenes_a.py:588`; f665 (+1.20 s) `scenes_a.py:382`; f692 (+2.10 s) `scenes_a.py:426`; f692 (+2.10 s) `scenes_a.py:612`; f692 (+2.10 s) `scenes_a.py:614`

**c10** · 0:24.46–0:26.45 · frames 734–794

- **Caption:** The bet: the first move keeps going.
- **Spoken:** "The bet: the first move keeps going."
- **Visual:** Green line from entry to exit: THE FIRST MOVE, HELD ALL DAY.
- **Keyframes (4):** f725 (-0.30 s) `scenes_a.py:661`; f732 (-0.05 s) `scenes_a.py:660`; f737 (+0.10 s) `scenes_a.py:617`; f752 (+0.60 s) `scenes_a.py:624`

### 3 · Why it looked promising

**c11** · 0:27.16–0:30.12 · frames 815–904

- **Caption:** Over **4,000** past days, on average, it did.
- **Spoken:** "Over four thousand past days, on average, it did."  ·  *template:* `Over **{p808_sessions}** past days, on average, it did.`
- **Visual:** P808's measured average move in the first direction draws left to right with its range of uncertainty.
- **Keyframes (5):** f815 (+0.00 s) `scenes_a.py:891`; f819 (+0.15 s) `scenes_a.py:889`; f821 (+0.20 s) `scenes_a.py:906`; f821 (+0.20 s) `scenes_a.py:910`; f827 (+0.40 s) `scenes_a.py:893`

**c12** · 0:30.57–0:33.59 · frames 917–1008

- **Caption:** Only a little: about **5¢** per hundred dollars.
- **Spoken:** "Only a little: about five cents per hundred dollars."  ·  *template:* `Only a little: about **{drift_cents}** per hundred dollars.`
- **Visual:** Ring at the close; ABOUT 5¢ / PER $100 BY THE CLOSE rises beside it.
- **Keyframes (5):** f917 (+0.00 s) `scenes_a.py:923`; f919 (+0.05 s) `scenes_a.py:924`; f920 (+0.10 s) `scenes_a.py:925`; f926 (+0.30 s) `scenes_a.py:963`; f938 (+0.70 s) `scenes_a.py:939`

**c13** · 0:34.05–0:37.50 · frames 1021–1125

- **Caption:** As a trade: about **$69** each, before costs.
- **Spoken:** "As a trade: about sixty-nine dollars each, before costs."  ·  *template:* `As a trade: about **{usd_gross}** each, before costs.`
- **Visual:** Chart shrinks to a thumbnail; AVERAGE RESULT PER TRADE, RISKING $1,000; the BEFORE COSTS bar grows while $69 counts up.
- **Keyframes (7):** f1012 (-0.30 s) `scenes_a.py:970`; f1015 (-0.20 s) `scenes_a.py:890`; f1018 (-0.10 s) `scenes_a.py:885`; f1024 (+0.10 s) `scenes_a.py:790`; f1024 (+0.10 s) `scenes_a.py:790`; f1033 (+0.40 s) `scenes_a.py:816`; f1033 (+0.40 s) `scenes_a.py:816`

### 4 · The realistic execution test

**c14** · 0:38.20–0:41.34 · frames 1146–1240

- **Caption:** After normal trading costs, it's **$46**.
- **Spoken:** "After normal trading costs, it's forty-six dollars."  ·  *template:* `After normal trading costs, it's **{usd_base}**.`
- **Visual:** LOW COSTS, then NORMAL COSTS (green) and HIGH COSTS rows grow beside BEFORE COSTS; red shows what costs took.
- **Keyframes (6):** f1146 (+0.00 s) `scenes_a.py:816`; f1146 (+0.00 s) `scenes_a.py:816`; f1160 (+0.45 s) `scenes_a.py:816`; f1160 (+0.45 s) `scenes_a.py:816`; f1191 (+1.50 s) `scenes_a.py:816`; f1191 (+1.50 s) `scenes_a.py:816`

**c15** · 0:41.78–0:45.52 · frames 1254–1366

- **Caption:** Above **3.3¢** per hundred dollars, costs wipe it out.
- **Spoken:** "Above three point three cents per hundred dollars, costs wipe it out."  ·  *template:* `Above **{be_cents}** per hundred dollars, costs wipe it out.`
- **Visual:** A cost ruler in cents per $100 traded: the three cost levels, a green zone and a red zone, BREAK-EVEN 3.3¢ line and ring.
- **Keyframes (12):** f1251 (-0.10 s) `scenes_a.py:988`; f1251 (-0.10 s) `scenes_a.py:989`; f1260 (+0.20 s) `scenes_a.py:1012`; f1260 (+0.20 s) `scenes_a.py:1020`; f1260 (+0.20 s) `scenes_a.py:1028`; f1266 (+0.40 s) `scenes_a.py:995`; f1269 (+0.50 s) `scenes_a.py:1034`; f1269 (+0.50 s) `scenes_a.py:1035`; f1278 (+0.80 s) `scenes_a.py:1038`; f1281 (+0.90 s) `scenes_a.py:1037`; f1305 (+1.70 s) `scenes_a.py:997`; f1312 (+1.95 s) `scenes_a.py:1001`

**c16** · 0:45.98–0:48.59 · frames 1379–1458

- **Caption:** Our broker's real costs? Not measured yet.
- **Spoken:** "Our broker's real costs? Not measured yet."
- **Visual:** A '?' for the broker's real cost wobbles along the ruler and never settles; OUR BROKER'S REAL COST: NOT MEASURED.
- **Keyframes (4):** f1379 (+0.00 s) `scenes_a.py:1052`; f1379 (+0.00 s) `scenes_a.py:1053`; f1379 (+0.00 s) `scenes_a.py:1060`; f1397 (+0.60 s) `scenes_a.py:1063`

### 5 · The results

**c17** · 0:49.28–0:52.38 · frames 1479–1571

- **Caption:** In years saved for a final check: **$60** a trade.
- **Spoken:** "In years saved for a final check: sixty dollars a trade."  ·  *template:* `In years saved for a final check: **{usd_ho}** a trade.`
- **Visual:** The real running total of every test trade: 2015-2022 in white, then the final-check years in green inside the FINAL CHECK band; $60 counts up; under the chart FIRST LOOK, SECOND LOOK and FINAL CHECK results rise in turn, all above zero.
- **Keyframes (12):** f1479 (+0.00 s) `scenes_b.py:76`; f1479 (+0.00 s) `scenes_b.py:131`; f1485 (+0.20 s) `scenes_b.py:79`; f1494 (+0.50 s) `scenes_b.py:96`; f1494 (+0.50 s) `scenes_b.py:97`; f1494 (+0.50 s) `scenes_b.py:142`; f1494 (+0.50 s) `scenes_b.py:143`; f1494 (+0.50 s) `scenes_b.py:153`; f1515 (+1.20 s) `scenes_b.py:119`; f1521 (+1.40 s) `scenes_b.py:156`; f1524 (+1.50 s) `scenes_b.py:119`; f1533 (+1.80 s) `scenes_b.py:119`

### 6 · The critical question: real or luck?

**c19** · 0:53.08–0:55.42 · frames 1592–1663

- **Caption:** So, is it real… or just luck?
- **Spoken:** "So, is it real… or just luck?"
- **Visual:** Headline REAL, / OR LUCK? in episode 01's two-tone style.
- **Keyframes (3):** f1592 (+0.00 s) `scenes_b.py:182`; f1598 (+0.20 s) `scenes_b.py:189`; f1603 (+0.35 s) `scenes_b.py:184`

**c20** · 0:55.92–0:58.95 · frames 1678–1769

- **Caption:** We let a coin pick each direction, **1,000** times.
- **Spoken:** "We let a coin pick each direction, one thousand times."  ·  *template:* `We let a coin pick each direction, **{rand_draws}** times.`
- **Visual:** 1,000 coin-flip versions of the same trades fall into a histogram, in their recorded order.
- **Keyframes (2):** f1678 (+0.00 s) `scenes_b.py:216`; f1685 (+0.25 s) `scenes_b.py:212`

**c21** · 0:59.41–1:00.95 · frames 1782–1828

- **Caption:** Only **8** of them did as well.
- **Spoken:** "Only eight of them did as well."  ·  *template:* `Only **{rand_ge}** of them did as well.`
- **Visual:** The real rule's line rises at $46; the eight versions as good light white; 8 OF 1,000 DID AS WELL.
- **Keyframes (6):** f1778 (-0.15 s) `scenes_b.py:250`; f1778 (-0.15 s) `scenes_b.py:252`; f1785 (+0.10 s) `scenes_b.py:230`; f1788 (+0.20 s) `scenes_b.py:257`; f1791 (+0.30 s) `scenes_b.py:256`; f1797 (+0.50 s) `scenes_b.py:270`

**c22** · 1:01.40–1:03.63 · frames 1842–1909

- **Caption:** So, the first move does mean something.
- **Spoken:** "So, the first move does mean something."
- **Visual:** NOT A COIN FLIP; THE FIRST MOVE REALLY TELLS US SOMETHING.
- **Keyframes (2):** f1842 (+0.00 s) `scenes_b.py:283`; f1857 (+0.50 s) `scenes_b.py:288`

**c23** · 1:04.08–1:07.29 · frames 1923–2019

- **Caption:** But remove its best **29** trades, just **1%**,
- **Spoken:** "But remove its best twenty-nine trades, just one percent,"  ·  *template:* `But remove its best **{top1_n}** trades, just **{top1_pct}**,`
- **Visual:** All 2,973 trades, worst to best; the best 1% (29 trades) light green at the right edge; the average gauge appears.
- **Keyframes (7):** f1912 (-0.35 s) `scenes_b.py:192`; f1917 (-0.20 s) `scenes_b.py:195`; f1917 (-0.20 s) `scenes_b.py:196`; f1920 (-0.10 s) `scenes_b.py:329`; f1932 (+0.30 s) `scenes_b.py:360`; f1944 (+0.70 s) `scenes_b.py:338`; f1947 (+0.80 s) `scenes_b.py:340`

**c24** · 1:07.51–1:09.54 · frames 2025–2086

- **Caption:** and the rest lose a little, on average.
- **Spoken:** "and the rest lose a little, on average."
- **Visual:** The 29 lift away; the average marker slides from $46 across zero to −$2.50 and turns red.
- **Keyframes (4):** f2024 (-0.05 s) `scenes_b.py:335`; f2031 (+0.20 s) `scenes_b.py:370`; f2033 (+0.25 s) `scenes_b.py:366`; f2052 (+0.90 s) `scenes_b.py:383`

### 7 · What Aurum learned

**c25** · 1:10.24–1:12.85 · frames 2107–2186

- **Caption:** It also missed the pass mark we set before testing.
- **Spoken:** "It also missed the pass mark we set before testing."
- **Visual:** Two evidence bars, one per test period, grow toward a green PASS MARK line and stop short; DIDN'T PASS.
- **Keyframes (5):** f2101 (-0.20 s) `scenes_b.py:409`; f2107 (+0.00 s) `scenes_b.py:428`; f2118 (+0.35 s) `scenes_b.py:451`; f2131 (+0.80 s) `scenes_b.py:451`; f2152 (+1.50 s) `scenes_b.py:469`

**c26** · 1:13.30–1:16.00 · frames 2199–2280

- **Caption:** To be sure, we'd need about **15 years** of data.
- **Spoken:** "To be sure, we'd need about fifteen years of data."  ·  *template:* `To be sure, we'd need about **{years_needed} years** of data.`
- **Visual:** WE TESTED vs NEEDED trading days as bars; ABOUT 15 YEARS rises.
- **Keyframes (4):** f2196 (-0.10 s) `scenes_b.py:473`; f2202 (+0.10 s) `scenes_b.py:493`; f2217 (+0.60 s) `scenes_b.py:499`; f2235 (+1.20 s) `scenes_b.py:509`

### 8 · The conclusion

**c27** · 1:16.69–1:17.75 · frames 2301–2333

- **Caption:** So, it's close.
- **Spoken:** "So, it's close."
- **Visual:** Verdict: $46 header, then CLOSE? YES.
- **Keyframes (3):** f2284 (-0.55 s) `scenes_b.py:543`; f2301 (+0.00 s) `scenes_b.py:578`; f2314 (+0.45 s) `scenes_b.py:580`

**c28** · 1:18.20–1:19.25 · frames 2346–2378

- **Caption:** But close isn't proof.
- **Spoken:** "But close isn't proof."
- **Visual:** PROVEN? NO. in red; impact.
- **Keyframes (2):** f2346 (+0.00 s) `scenes_b.py:582`; f2360 (+0.45 s) `scenes_b.py:584`

**c29** · 1:19.70–1:22.35 · frames 2391–2470

- **Caption:** Until we know the real costs, and new data agrees,
- **Spoken:** "Until we know the real costs, and new data agrees,"
- **Visual:** OUR BROKER'S REAL COSTS: NOT MEASURED; NEW DATA AGREES: NOT YET.
- **Keyframes (3):** f2388 (-0.10 s) `scenes_b.py:586`; f2391 (+0.00 s) `scenes_b.py:590`; f2418 (+0.90 s) `scenes_b.py:591`

**c30** · 1:22.57–1:23.83 · frames 2477–2515

- **Caption:** it's still just an idea.
- **Spoken:** "it's still just an idea."
- **Visual:** GOOD PAST RESULTS / not-equal / PROOF, in episode 01's grammar.
- **Keyframes (4):** f2459 (-0.60 s) `scenes_b.py:599`; f2464 (-0.45 s) `scenes_b.py:602`; f2476 (-0.05 s) `scenes_b.py:606`; f2486 (+0.30 s) `scenes_b.py:608`

### End card

**c31** · 1:24.53–1:27.56 · frames 2536–2627

- **Caption:** The verdict: **not proven**… but not ruled out.
- **Spoken:** "The verdict: not proven… but not ruled out."
- **Visual:** Aurum end card: green bar grows, AURUM, QUANTITATIVE RESEARCH, source and status lines.
- **Keyframes (1):** f2519 (-0.55 s) `scenes_b.py:617`

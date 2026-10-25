# Video 02 — Strategy selection

**Question.** Which strategy in Aurum's research history came closest to a
real, net-of-cost edge, so that video 02 can tell its story honestly?

**Answer.** **No strategy in Aurum's history has a statistically
established net edge.** Every inventory, audit and gate says so in its own
words. Examples:
- AREE inventory: "No row is an independently validated net-profitable strategy".
- P911 audit: "Nothing in P800–P910 is an independently validated net-profitable strategy".
- P912 gate: "no independently validated positive expectancy".

The closest credible candidate is **OPEN_DRIFT**: the opening-direction
intraday drift on US index CFDs. Its chain runs P808 → P911 H1 → P912
(repaired) → AREE S01. The video is about that strategy, and it ends where
the evidence ends: **inconclusive**.

The starting candidate, **P833's afternoon stop-exit result (+0.00946R,
t +1.31, p 0.189)**, was recovered and its figures **verify exactly**.
But it is an opening-range-breakout (ORB) panel, and P834 then
re-examined the whole ORB family at scale and closed it. P833 is a
weaker candidate on every criterion below.

All evidence is read at pinned commits:
- **eager**: `claude/eager-tesla-90orqs` @ `db00d8cc47cb192cf2f742b93d3718bfaebe4394` (P800–P912);
- **aree**: `claude/aurum-research-engine-yn3nnr` @ `06ab549899f6432fb4a6a5fa012f9ef6913f9455` (AREE);
- **volta**: `claude/determined-volta-rjn9xh` @ `ad46579207920b7e93885f78c1b73c0ba849748d` (prop-firm work);
- **BARAR-ZENIN** `claude/aurum-research-video-engine-ue4o7p` @ `e6dded9` (a separate project, read only).

Figures in this document are quoted from those files. The figures that
appear in the video are extracted mechanically by `scripts/evidence.py`
into `project/evidence.json` (see `VIDEO_02_EVIDENCE_MAP.md`).

---

## 1. What was searched

| place | what was read |
|---|---|
| eager `docs/evidence/` | P808, P810–P834 (the ORB programme), P900–P912 |
| eager `apps/core/scripts/research/p911`, `p912` | the frozen OPEN_DRIFT rule (`rules.py`), execution and cost model (`sim.py`), statistics (`stats.py`), random-direction control (`run.py`) |
| aree `docs/evidence/aree/` | `inventory.json`, a 27-row inventory of every strategy family with a committed evidence trail, verified at pinned commits; pilot S01 (OPEN_DRIFT on ETFs); S03; C3; N1 |
| volta `docs/evidence/` | prop-firm capital acquisition; the MNQ protocol; the US100 proxy screen |
| BARAR-ZENIN `research-notes/findings.md` | four daily signals on crypto and FX |

**Not searched:** the PEI-Q1 workstream (AUR-S27, LONDON_FIX). The AREE
inventory marks it protected and excluded, and it stays so here.

## 2. The six questions, for the two leading candidates

| | **OPEN_DRIFT (P911 H1, P912 repaired)** | **P833 ORB panel** |
|---|---|---|
| **1. Gross profitability** | Yes. Pre-holdout (2015–22) **+0.069R per trade, t 2.68**; holdout (2023–26) +0.082R, t 2.35 | Yes. P831 gross +0.02298R, t +3.19 (36,862 trades) |
| **2. Net after costs** | Positive under every **assumed** scenario. Base +0.046R (t 1.78), conservative +0.021R (t 0.82); holdout base +0.060R (t 1.71). **No cost was measured at the venue** (FTMO cost ledger: 0 sessions) | +0.00946R with **measured** spreads, CME commission and the measured stop exit |
| **3. Statistically significant** | **No.** The preregistered test (date-clustered one-sided t, Holm over three hypotheses, both periods < 0.05) fails: Holm p 0.11 (discovery), 0.72 (validation) | **No.** t +1.31, p 0.189; the minimum detectable effect at 80% power (+0.01763R, P830) is larger than the edge |
| **4. Out of sample** | Positive in all three periods (+0.063 / +0.027 / +0.060R base). But the holdout was already read in P911 before P912's repair, and P808 studied the same calendar on another feed. P912: "no untouched data remain". AREE S01 on SPY/QQQ (LSE feed): +0.028R (t 1.37) and +0.013R (t 0.51) | ORB_EXCL's sequence P826 +0.018R (t 2.56) → P830 +0.0078 → P833 +0.0095 → P834 +0.0014 "shrank as the sample widened" (P911 category D) |
| **5. Economically meaningful** | Point estimate above P911's +0.02R minimum, but the minimum detectable effect is 0.058R, and at the repaired estimate about **15 years** (≈3,800 dates) are needed for 80% power. Break-even **3.29 bp** round trip | +0.009R is half of P907's +0.02R minimum useful edge |
| **6. Later invalidated?** | P911's committed version was partly invalid: forward-filled minutes were used as executable prices (P912 §06). Repaired under a rule frozen before it ran, the effect is **larger** and still **INCONCLUSIVE**. Remaining weaknesses: 2018 carries 55% of the summed R; without the top 1% of trades the mean is **−0.0025R** | **Superseded.** P834's evidence-grade ORB grid (365,987 trades, 193 cells): **+0.00140R, t +0.36, verdict A**. P911 and AREE mark the family exhausted / not monetisable |

## 3. Comparison of every candidate considered

Ranked on the brief's criteria: verified net expectancy, strength of
evidence, out-of-sample durability, realistic execution, reproducibility,
sample, economic significance, cost robustness and later contradiction.

| rank | candidate | where | market, timeframe | sample | net expectancy (as verified) | evidence | later tests | decision |
|---|---|---|---|---|---|---|---|---|
| **1** | **OPEN_DRIFT** (H1: trade the first 5 minutes' direction, stop 0.5×D20, exit 15:55) | eager `docs/evidence/p912/repair_results.json`, `06-tail-risk-investigation.md`, `07-evidence-gate-and-next-step.md`; `p911/03…08`; `p808/path-mechanism.json`; aree `05-pilot-s01-results.md` | US500 + US100 index CFDs, 1-minute | 4,527 repaired trades, 2015–2026 | **+0.046R** base (2015–22), **+0.060R** holdout; assumed costs | t 1.78 / 1.71; Holm fails; random-direction p 0.009; reproduced exactly by P912 | not contradicted; repair strengthened it; ETF replication weaker | **SELECTED**: the closest credible candidate, status INCONCLUSIVE |
| 2 | P833 ORB panel (30-minute ORB, resting stop, measured stop exits) | eager `p833/p833_atlas.json` `/06_bands_and_verdict/scenarios/most_likely` | 16 futures and CFDs, 5-minute | 36,862 trades, 2,654 sessions | +0.00946R (measured costs) | t 1.31, p 0.189 | the family was closed by P834 (+0.0014R); P834's 30-minute resolution control is −0.0021R | rejected: superseded, smaller, weaker |
| 3 | P832 resting-stop execution | eager `p832/00-execution.md` | as P833 | as P833 | +0.00442R (t 0.61) | corrected P831's double count | superseded by P833's measured stop exit | rejected |
| 4 | P826 ORB, no FX, no FOMC days | eager `p826/00-localisation.md` | 28-instrument panel, 5-minute | 11,885 trades (double holdout) | +0.01804R (t 2.56) | the first t > 2 out of sample | shrank to +0.0014R as the sample widened (P830–P834) | rejected |
| 5 | P834 SOXL / 30–60-minute ORB cells | eager `p834/00-orb-localisation.md` | SOXL, a 3× leveraged US equity ETF | about 2,400–2,550 trades | +0.040R net | SOXL/60 clears the family-wise null (t 3.811) but fails transfer (holdout −0.003); SOXL/30 transfers but misses the null by 0.02 t | not tradeable at any target firm; front-loaded on two thin years | rejected: a standalone stock-ETF cell, and each cell fails half the test |
| 6 | MONTH_END_REBAL (AUR-S20) and S03 (month-end last hour, ES/NQ) | eager `p904/00-forced-flow-validation.md`; aree `22-s03-v1-1-results.md`, `26-…erratum.md` | SPY–TLT daily; ES/NQ last hour | 79 month-ends (S03) | not a trade expectancy | registered FAIL; S03 claim A NOT SUPPORTED (Holm p 0.249) | — | rejected |
| 7 | P812 10R ORB | eager `p812/atlas.json` | 28 instruments | 58,459 trades | gross only; −0.143R at P810's 3 bp round trip | discovery only | — | rejected |
| 8 | Diversified trend (P907 / P908 / P910) | eager `p907/families.json`, `p908/verdict.json`, `p910/05-net-strategy-replay.md` | FTMO CFDs, daily | **never backtested** | P908 model: median net Sharpe 0.05 (≈ +0.003R) | judgement model, not a test | terminated on measured financing (P910) | rejected: no backtest exists to show |
| 9 | P911 H2 extreme reversion, H3 prior-extreme rejection | eager `p911/04-experiment-results.md` | US500, US100 | 873 / 1,022 trades | −0.103R / −0.035R | preregistered | — | rejected |
| 10 | Prop-firm US100 proxy screen; MNQ protocol | volta `docs/evidence/mnq-edge-research/`, AREE rows S23, S24 | NQ / NAS100 | — | −4,744 points on 5,918 trades; MNQ not run | — | — | rejected |
| 11 | BARAR-ZENIN null / EWMA / momentum / carry | BARAR-ZENIN `research-notes/findings.md` | crypto and FX, daily | 2,785 / 2,974 bars | best edge over the null +0.046 Sharpe; buy-and-hold beat all | — | — | rejected: not Aurum's intraday markets, no edge |

## 4. Why OPEN_DRIFT and not P833

1. **Larger verified net expectancy.** It is +0.046R before the holdout and
   +0.060R in it, against +0.009R. This holds even at conservative costs
   (+0.021R).
2. **Stronger evidence.** t 1.78 and 1.71 against 1.31. Its
   random-direction control reproduces exactly from the committed trades:
   only 8 of 1,000 random-direction draws do as well.
3. **Not contradicted later.** OPEN_DRIFT's later test (P912) found a data
   defect, repaired it under a pre-frozen rule, and the effect got larger.
   P833's family was re-tested at scale (P834: 365,987 trades) and came out
   at +0.0014R.
4. **Reproducible from what is committed.** All 4,527 repaired trades are
   in `repair_results.json`. The equity curve, the trade distribution and
   the random-direction null in the video are computed from them. P833's
   trades and tapes are not committed.
5. **Aurum's intended market.** US500 and US100 index CFDs at the New York
   open: the instruments and venue the P905–P912 capital work targets.
6. **The register itself names it.** AREE `inventory.json` row AUR-S14:
   "**YES: the only open intraday lead**".

**Where P833 is stronger, said plainly.** Its costs are *measured*:
- spreads on the one-second tape for all instruments;
- 347 afternoon stop exits.

OPEN_DRIFT's costs are *assumed* scenarios that sit between two other
feeds' measurements, and its decisive cost, FTMO's spread at 09:35 ET,
has never been observed (`p912/cost_results.json`: 0 sessions recorded,
INSUFFICIENT DATA). The video says this out loud, on screen and in
narration.

## 5. A discrepancy found while checking P833's status

P907's `families.json` summarises the ORB row as "P833 panel +0.009 R
t 1.31 before P834's **+0.027–0.034 R look-ahead**". Those two figures are
P834's look-ahead for the **1- and 5-minute** opening ranges. P833's panel
is the **30-minute** range (P830: "the 30-minute range, the 1.5× stop, the
1R target, the close exit, the no-FX and no-FOMC rules"). For that range
P834's resolution control measured **−0.0021R**
(`p834_atlas.json` `/03_resolution_control/control/30/gap_r`).

So P907's anchor overstates the correction that applies to P833. It does
not rescue P833: P834's population result (+0.0014R, t +0.36) and its
30-minute ladder (+0.0026R) stand independently. P833's panel was simply
never re-run on the finer tape. Recorded here, not reconciled.

## 6. What the video can and cannot say

**Can say, with evidence:**
- the rule;
- the motivating drift (P808, +5.3 bp, t 2.99, QQQ 2008–2026);
- the gross and net results under each assumed cost scenario;
- the holdout;
- the random-direction control;
- the dependence on the top 1% of trades;
- the failed Holm test;
- the 15-year power requirement;
- the forward-fill defect;
- the unmeasured broker spread.

**Cannot say:**
- that it is profitable, an edge, validated, or deployable;
- any money figure, return or win amount;
- any real-time trade, because none exists (P912's demo ledger is header-only).

**Charts of the rule are illustrative.** No price bars of any committed
trade are in the repository, except the six-row trace of the 2015-08-24
defect quoted in P912 §06, which the video uses as genuine prices. The
equity curve and distributions are genuine backtest outputs in R.

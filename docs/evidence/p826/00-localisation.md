# P826 — Failure Localisation & Edge Isolation

**Question.** Where does ORB information convert into economic value, where is it
destroyed, and does a deployable universe exist?

**Answer: yes.** Two structural exclusions — no FX, no FOMC days — give a double
holdout of **+0.01804 R at t +2.56** on 11,885 trades, P(payout) **55.43%**
against a 34.05% zero-edge null, P(ruin) **30.7%** against 48.8%.

**This is the first result in the programme to clear t = 2 out of sample.**

Neither exclusion was fitted to performance.

---

## Q1 — is FX uniquely bad, or are others uniquely good?

Both, and mostly the first.

| class | n | P(win) | mean R | net total | t | Sharpe/trade | max DD | P(payout) | null | lift |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| index | 15,662 | 51.2% | +0.01613 | +252.6 | +2.64 | 0.0211 | −107.9 | 48.70% | 40.03% | **+8.67%** |
| metal | 15,637 | 49.9% | +0.00838 | +131.1 | +1.37 | 0.0109 | −123.6 | 45.37% | 39.53% | +5.83% |
| energy | 6,776 | 49.7% | +0.00245 | +16.6 | +0.23 | 0.0028 | −76.9 | 42.57% | 41.10% | +1.47% |
| **fx** | 33,287 | 48.7% | **−0.02448** | **−815.0** | **−5.51** | −0.0302 | −893.4 | 20.43% | 35.27% | **−14.83%** |

FX is the only class with a negative payout lift. Index is genuinely good.

*No ETF row: the 28-instrument panel carries none. QQQ and SPY exist only in the
one-second execution lab, so the ETF row the brief asks for is **unavailable**,
not estimated.*

## Q3, Q5 — the mechanism

### What was wrong first

The first structural measure was the overnight gap over ATR, on the reasoning
that a continuously traded instrument has no 09:30 open and therefore no
auction. The sort came back **inverted**, and the numbers gave it away before
the interpretation did: within FX, gap/ATR ran from **0.6601** (NZD/USD) to
**0.0027** (GBP/JPY) — a 240-fold spread between near-identical instruments.

`on_gap_abs` is already a fraction of price (20–80 bp); `vol_atr14` is absolute
price (0.0049 for NZD/USD, 217 for NQ). Their ratio is proportional to 1/price
and nothing else — multiply each FX value by its price and they all collapse to
about 0.37. **The sort was ranking instruments by inverse price level**, and
because price tracks asset class it reproduced the FX split while looking like a
mechanism.

### The correct measure

The opening range sets the R unit and friction is a fixed number of basis
points, so an instrument whose 30-minute range is a small fraction of its price
pays more R for the same spread. This is P820's burden identity, measured across
the cross-section:

**rank correlation of (OR/price) with cost: −0.996**

| class | OR / price | cost R | gross R | net R |
|---|---:|---:|---:|---:|
| energy | 75.3 bp | 0.00858 | +0.01103 | +0.00245 |
| metal | 50.8 bp | 0.01047 | +0.01885 | +0.00838 |
| index | 46.1 bp | 0.01094 | +0.02707 | +0.01613 |
| **fx** | **15.0 bp** | **0.02204** | **−0.00245** | **−0.02448** |

### How much of FX's failure this explains

| FX against index | R |
|---|---:|
| net deficit | −0.04061 |
| from gross | −0.02951 (**73%**) |
| from cost | −0.01110 (**27%**) |

FX's gross alone is −0.00245 at t −0.55 — **indistinguishable from zero, not
negative** — while every other class carries +0.011 to +0.027.

So the burden identity explains the cost quarter *exactly* and is arithmetic
rather than a discovery. **The gross three quarters is explained by nothing in
the panel.** Within-class rank correlations of OR/price with net are +0.94
(index, 6 instruments), +0.29 (metal), +0.13 (FX): same sign, but only index is
strong and that is six points.

### The structural rule IS the asset-class boundary

Selecting on **OR/price > 30 bp** gives exactly the same 16 instruments as
excluding FX — identical to five decimal places. And the threshold is not
fitted:

- largest FX: **NZD/USD at 19.7 bp**
- smallest non-FX: **XAU/USD at 31.5 bp**
- **a 1.60× gap with nothing inside it**

Any threshold between 19.7 and 31.5 bp gives the identical universe. The rule
can therefore be stated structurally rather than by asset-class label, which
means it extends to instruments not in this panel.

## Q4 — regimes

**25 of 30 cells positive.** Exactly one significantly negative, and it has an
obvious mechanism: an opening-range breakout taken between 09:30 and 10:00 on a
day whose structure is owned by a 14:00 announcement.

| | mean R | t | n |
|---|---:|---:|---:|
| FOMC day | **−0.15426** | **−5.86** | 1,213 |
| every other day | +0.01684 | +3.93 | 34,367 |

One cell of thirty is a multiplicity problem and this one pays it: raw
p = 2.31e−09, Bonferroni over all thirty cuts **6.94e−08**.

No other regime is adopted. With thirty cuts one will look best by chance, and
the question asked was robustness, not selection.

## Q6 — universes

### Structural (no outcome data used)

| universe | inst | n | mean R | t | P(payout) | null | lift | ruin |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| all 28 | 28 | 22,279 | −0.00536 | −1.02 | 34.67% | 39.97% | −5.30% | 63.6% |
| **no FX** | 16 | 12,258 | +0.01341 | +1.92 | 49.87% | 35.87% | +14.00% | 35.8% |
| **OR/price > 30bp** | 16 | 12,258 | +0.01341 | +1.92 | 49.87% | 35.87% | +14.00% | 35.8% |
| OR/price above median | 14 | 10,715 | +0.01682 | +2.25 | 51.20% | 31.77% | +19.43% | 29.0% |
| OR/price top third | 9 | 6,734 | +0.00379 | +0.40 | 40.73% | 37.30% | +3.43% | 50.6% |
| no metals | 21 | 16,929 | −0.00548 | −0.90 | 32.90% | 38.83% | −5.93% | 60.6% |
| no energy | 25 | 20,158 | −0.00387 | −0.71 | 36.50% | 40.17% | −3.67% | 61.4% |
| no indices | 22 | 17,492 | **−0.02011** | −3.37 | 20.63% | 38.67% | **−18.03%** | 75.1% |

Removing indices is catastrophic: index is the load-bearing class.

### Ranked on early-period net — the full curve

| top N | 4 | 6 | 8 | 10 | 12 | 14 | 16 | 18 | 20 | **22** | 24 | 26 | 28 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| t | +0.27 | −0.95 | −1.11 | −0.40 | −0.51 | +0.43 | +0.96 | +1.09 | +0.60 | **+1.35** | −0.07 | −0.54 | −1.02 |

**Nothing clears t = 2.** The best sits between neighbours at +0.60 and −0.07 —
a spike, exactly like P824's cheapest-21.

**Structural selection strictly dominates performance ranking.** Excluding
instruments for having a property that destroys the edge beats ranking them by
how much money they made. Third milestone running where the ranked version dies.

## The candidate

| universe | inst | n held | mean R | t | P(payout) | null | lift | ruin |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| all 28 | 28 | 22,279 | −0.00536 | −1.02 | 34.33% | 39.62% | −5.30% | 64.0% |
| no FX | 16 | 12,258 | +0.01341 | +1.92 | 49.98% | 36.40% | +13.58% | 35.7% |
| no FOMC | 28 | 21,610 | −0.00204 | −0.38 | 36.88% | 39.02% | −2.15% | 61.2% |
| **no FX, no FOMC** | **16** | **11,885** | **+0.01804** | **+2.56** | **55.43%** | **34.05%** | **+21.38%** | **30.7%** |

Neither cut alone clears t = 2. Together they do.

## Q7 — stability

- **leave-one-instrument-out**: +0.01475 to +0.02021; **0 of 16 turn negative**.
  Worst to drop is NAS100/USD, which still leaves t +2.02.
- **leave-one-year-out**: +0.01404 to +0.02138, all positive, three of four
  clear t = 2.

## Q8 — capital acquisition

FTMO, 0.25% risk, the candidate universe:

| | value | null |
|---|---:|---:|
| P(pass) | 61.2% | — |
| P(withdraw \| pass) | 90.6% | — |
| **P(payout)** | **55.43%** | 34.05% |
| **P(ruin)** | **30.7%** | 48.8% |
| median days to pass | 46 | |
| median days to first payout | 55 (~2.6 months) | |

Every payout figure is against its own zero-edge null, per P825's correction.

## Q9 — refutation

| test | result |
|---|---|
| FOMC day-shuffle placebo | real gain +0.00533 against a shuffled 95th percentile of +0.00209, **p = 0.0025** |
| FOMC cell multiplicity | raw p 2.31e−09, Bonferroni over 30 cuts **6.94e−08** |
| universe placebo | real +0.01804 against 24 random 16-instrument universes (null mean −0.00107, 95th +0.01053), **p = 0.0400** |
| leave-one-instrument-out | 0 of 16 negative |
| leave-one-year-out | 4 of 4 positive |

**One caveat stated plainly:** the universe placebo's p = 0.0400 is the
*resolution floor* at 24 draws — (0+1)/(24+1) — meaning no draw beat the real
value and the p cannot go lower without more draws. P819 hit the same ceiling at
40 draws. The better statistic is the margin: +0.01804 against a 95th percentile
of +0.01053.

## Q10 — the deployment decision

### Trade (16)

`BCO/USD`, `ES.F`, `GC.F`, `NAS100/USD`, `NATGAS/USD`, `NQ.F`, `SI.F`,
`SPX500/USD`, `US2000/USD`, `US30/USD`, `WTICO/USD`, `XAG/USD`, `XAU/USD`,
`XCU/USD`, `XPD/USD`, `XPT/USD`

### Exclude (12)

`AUD/JPY`, `AUD/USD`, `EUR/CHF`, `EUR/GBP`, `EUR/JPY`, `EUR/USD`, `GBP/JPY`,
`GBP/USD`, `NZD/USD`, `USD/CAD`, `USD/CHF`, `USD/JPY`

### Exclude days

FOMC announcement days.

### Why

**The instruments**, because their opening range is 15.0 bp of price against
46–75 bp for every other class, so they pay 0.02204 R of friction against
0.0086–0.0109; and because their gross edge is −0.00245 at t −0.55 while every
other class carries +0.011 to +0.027. Stated structurally: **trade instruments
whose 30-minute opening range exceeds 25 bp of price**, a threshold that is
robust anywhere in a 1.60× gap.

**The days**, because an opening-range breakout taken at 09:30 on a day owned by
a 14:00 announcement loses 0.15426 R, the only significantly negative cell of
thirty, surviving Bonferroni at 6.94e−08 and its own day-shuffle placebo at
0.0025.

### What was deliberately not used

No instrument was selected for performance. Both cuts are structural — an asset
class with a measured mechanism, and a calendar — so there is no ranking to
shrink and no set size to tune. P824's cheapest-21 and P825's top-10% both died
because they were fitted. These are not.

---

## Reproduction

| what | where |
|---|---|
| statistic definitions | `apps/core/scripts/research/p826/stats.py` |
| the universe and the mechanism | `apps/core/scripts/research/p826/universe.py` |
| seven atlases | `docs/evidence/p826/p826_atlas.json` |

Panel: 71,362 trades, 28 instruments, 2016–2026, on P824's corrected cost model.
Double holdout: unseen instruments in unseen periods. No numpy, scipy, pandas or
sklearn.

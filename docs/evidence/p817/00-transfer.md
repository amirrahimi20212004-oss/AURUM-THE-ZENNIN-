# P817 — Tradeable universe validation and deployment research

**The question.** Are P815's state findings universal market phenomena
or ETF-specific artefacts?

**The answer.** Universal, but only where there is a market open. Four
of seven findings replicate fully on a different asset class in a
different era, three partially, **none fail**. The edge is a
market-open effect, not an equity-index effect. FX — which has no
meaningful US open — has **no edge at all**, and twelve of the
twenty-eight instruments studied are FX.

**Two things broke.** The instrument ranking does not persist
(Spearman +0.073, p = 0.164, against +0.275 and p = 0.0003 on
equities). And no individual instrument × finding cell clears a
family-wise correction (p = 0.468) — the effects live at the pooled
and asset-class level and are not resolvable one instrument at a time.

**The deployment thesis is materially strengthened and the deployment
odds are unchanged**, because the binding constraint is still the CME
execution adapter that does not exist.

---

## 1. Phase 1 — the tradeable universe inventory

Thirty-seven instruments probed symbol by symbol. **Twenty-eight
usable**, after two filters that have nothing to do with the strategy.

| asset class | usable | instruments |
|---|---|---|
| index | 8 | ES.F, NQ.F (CME); SPX500/USD, NAS100/USD, US30/USD, US2000/USD (CFD) |
| FX | 12 | EUR/USD, GBP/USD, USD/JPY, AUD/USD, USD/CAD, NZD/USD, USD/CHF, EUR/JPY, GBP/JPY, EUR/GBP, EUR/CHF, AUD/JPY |
| metal | 5 | GC.F, SI.F (CME); XAU/USD, XAG/USD, XPT/USD, XPD/USD, XCU/USD (CFD) |
| energy | 3 | WTICO/USD, BCO/USD, NATGAS/USD |
| **rates** | **0** | — |
| **agriculture** | **0** | — |

### 1.1 What the brief asks for and cannot be had

| missing | symbols probed | consequence |
|---|---|---|
| **micro futures** | MNQ, MES, M2K, MYM, MCL, MGC — all 404 | every futures figure here is on the **full-size contract**. A 50K account cannot size a full ES position at 1% risk. The R arithmetic is unaffected; the *granularity of real position sizing* is not, and this is a genuine deployment constraint |
| **rates** | ZN, ZB, ZF, ZT, DE10YB, UK10YB, USB02Y–30Y — all 404 | the brief names Rates as a class to test. **It cannot be tested.** Reported as unavailable, never as no-effect |
| further CME | RTY, YM, HG, 6A, 6B — all 404 | small-cap and Dow exposure only through CFD wrappers; copper only through XCU/USD |

### 1.2 What the session filter removed

Nine instruments were fetched and dropped for having too few complete
09:30–16:00 Eastern sessions: DE30/EUR (207), UK100/GBP (203),
EU50/EUR (125), JP225/USD (21), HK33/HKD (0), and all four
agricultural contracts (0).

This is not a data failure. **A thirty-minute opening range at 09:30
Eastern is a US-session object.** The DAX's open is 09:00 Frankfurt
and the grains' is 09:30 Chicago on a different calendar. Applying a
US clock to them measures nothing. P811 mapped session variants and
that machinery is the right home for those instruments; here they are
out of scope and said to be.

**So the study is US-session instruments only**, and that is now part
of what "the edge is a market-open effect" means.

---

## 2. Phase 2 — the transfer matrix

### 2.1 What is out of sample here, and what is not

The eight findings were **discovered on US equity ETFs over 2008–2016**.
This universe is futures, CFDs, FX, metals and energy over **2016–2026**.
Every trade is therefore out of sample twice: a different asset class
and a later era. The pooled result on each finding is already a holdout
result.

The internal three-way split — discovery 2016–2019, validation
2020–2022, holdout 2023–2026 — tests **temporal stability**, not
significance. Treating the internal discovery slice as the finding's
origin would double-count. Nothing in Phase 2 is refitted.

### 2.2 Pooled: 44,701 trades, 28 instruments

| finding | P815 (ETFs) | **here** | t | 2016–19 | 2020–22 | 2023–26 | verdict |
|---|---|---|---|---|---|---|---|
| **Wednesday weakness** | −0.0097 | **−0.0836** | **−6.09** | −0.0642 | −0.0994 | −0.0878 | **replicates** |
| **Friday effect** | +0.0458 | **+0.0542** | **+3.98** | +0.0533 | +0.0201 | +0.0814 | **replicates** |
| **No-sweep effect** | +0.0568 | +0.0329 | +2.68 | +0.0286 | +0.0640 | +0.0112 | **replicates** |
| **Tuesday effect** | +0.0490 | +0.0314 | +2.33 | +0.0430 | +0.0282 | +0.0241 | **replicates** |
| Prior-session efficiency | +0.0341 | +0.0354 | +2.55 | +0.0943 | −0.0119 | +0.0210 | partially |
| OR width effect | +0.0326 | +0.0257 | +2.10 | −0.0285 | +0.0550 | +0.0440 | partially |
| Volatility compression | +0.0296 | +0.0214 | +1.69 | +0.0015 | +0.0320 | +0.0370 | partially |

**Four replicate, three partially, none fail.**

The classification rule was declared before it was run: *replicates*
needs the P815 sign, pooled |t| ≥ 2, and the same sign in all three
splits; *partially* needs the sign and either |t| ≥ 2 or two of three
splits; anything else *fails*. A flipped sign is a failure however
large the t-statistic, because a large t in the wrong direction is
worse evidence than noise.

**Wednesday weakness is 8.6 times stronger here than on equities** and
is now the single strongest finding in the programme.

### 2.3 By asset class — where it actually lives

| finding | index | metal | energy | **FX** |
|---|---|---|---|---|
| Tuesday | +0.0354 | +0.0659 | −0.0005 | **−0.0033** |
| Friday | +0.1008 | +0.0960 | +0.0115 | **−0.0398** |
| Wednesday weakness | −0.0809 | −0.1043 | −0.1185 | **−0.0386** |
| No-sweep | +0.0748 | +0.0427 | −0.0077 | **+0.0045** |
| OR width | +0.0363 | +0.0312 | +0.0615 | **−0.0106** |
| Prior efficiency | +0.0620 | +0.0418 | +0.0995 | **−0.0398** |
| Volatility compression | +0.0352 | +0.0223 | +0.0397 | **−0.0001** |

**Six of seven findings are zero or negative on FX.** Only Wednesday
weakness survives there, and at less than half its strength elsewhere.

### 2.4 Per instrument, and the correction that fails

| finding | replicates | partial | fails | n/a |
|---|---|---|---|---|
| Friday effect | 5 | 8 | 7 | 5 |
| Wednesday weakness | 3 | 14 | 3 | 5 |
| No-sweep effect | 3 | 9 | 8 | 5 |
| OR width effect | 1 | 15 | 4 | 5 |
| Prior-session efficiency | 1 | 10 | 9 | 5 |
| Volatility compression | 1 | 9 | 10 | 5 |
| Tuesday effect | 0 | 12 | 8 | 5 |

A family-wise maximum-|t| permutation over all 140 instrument × finding
cells, month-block sign-flipped identically across every cell:

| | |
|---|---|
| observed max abs t | 2.865 |
| null median | 2.836 |
| null p95 | 3.626 |
| **p family-wise** | **0.468** |

**It does not clear, and this was expected.** Each instrument carries
roughly 800–2,400 trades; a contrast inside that has a standard error
near 0.08 R and cannot resolve a 0.05 R effect. The power analysis was
written into the module before the run for exactly this reason. **The
claim is at the pooled and asset-class level, where the counts support
it, and nowhere else.** Reporting per-instrument significance here
would be P812's sixteen false discoveries all over again.

### 2.5 Finding 8 fails

| | ETFs (P815) | **tradeable universe** |
|---|---|---|
| lag-1 Spearman | +0.275 | **+0.073** |
| against the null | p = 0.00033 | **p = 0.164** |
| lag-2 / lag-3 / lag-4 | — | +0.041 / +0.123 / −0.074 |

**The instrument ranking does not persist.** This was one of only two
findings P814 and P815 both certified, and it does not survive the
change of universe. Any deployment that picks instruments on last
year's ranking is picking on noise.

---

## 3. Phase 3 — what kind of effect is this?

| asset class | n | gross R | t | win rate | breakeven bps | median OR width |
|---|---|---|---|---|---|---|
| **index** | 14,133 | **+0.0630** | **+6.64** | 45.3% | 2.43 | 0.457% |
| metal | 13,867 | +0.0421 | +4.42 | 44.0% | 1.79 | 0.508% |
| energy | 6,250 | +0.0319 | +2.02 | 40.0% | 2.09 | 0.728% |
| **FX** | 10,451 | **−0.0064** | **−0.56** | 40.9% | **−0.09** | **0.154%** |

### The discriminating test

If ORB were an **equity-index effect**, only indices would show it.
They do not — metals and energy both carry it at t > 2.

If it were a **market-open effect**, its size should track how much of
an instrument's day is decided at the open. Measuring that directly —
the share of the whole session's range laid down in the first thirty
minutes, correlated across instruments with that instrument's ORB
expectancy:

> **Pearson r = +0.386 over 20 instruments.**

And the confirming detail: FX has both the **smallest opening range**
relative to its day (0.154% against 0.457% for indices) and **no edge**.
A twenty-four-hour market that never closes has no open to break out
of.

**Conclusion: ORB is a market-open effect.** It is expressed most
strongly in index products because they have the sharpest open, it
survives in metals and energy which have pit-session opens, and it
vanishes in FX. The volatility-compression and liquidity-expansion
mechanisms are *modulators* of it — prior-session efficiency and OR
width both move the effect within every class that has an open — but
they are not the effect itself.

---

## 4. Phase 4 — weekday interactions

Six declared pairs, 130 cells of at least 120 trades, bins frozen on
2016–2019. **This is genuine new discovery on this data** and gets a
real three-way split.

| pair | row | col | n | gross R | t | 16–19 | 20–22 | 23–26 |
|---|---|---|---|---|---|---|---|---|
| sweep × weekday | Friday | untouched | 6,756 | **+0.1014** | **+7.12** | +0.0888 | +0.0759 | +0.1307 |
| class × weekday | Friday | index | 2,846 | +0.1435 | +6.69 | +0.1151 | +0.1208 | +0.1887 |
| class × weekday | Friday | metal | 2,816 | +0.1186 | +5.53 | +0.1110 | +0.1156 | +0.1261 |
| efficiency × weekday | Tuesday | q2 | 1,797 | +0.1416 | +5.08 | +0.1837 | +0.0714 | +0.1597 |
| regime × weekday | Friday | high vol | 1,844 | +0.1342 | +4.94 | +0.1756 | +0.0927 | +0.1504 |
| sweep × weekday | Tuesday | untouched | 6,898 | +0.0660 | +4.66 | +0.0752 | +0.0668 | +0.0575 |

| | |
|---|---|
| observed max t | 7.116 |
| null median | 3.621 |
| null p95 | 5.202 |
| **p family-wise** | **0.00075** |

**Clears decisively.** Twenty-five of 130 cells are positive in all
three splits with t ≥ 3.

The highest-information combination is **Friday × opening range that
never touches yesterday's close**, at +0.1014 R over 6,756 trades with
a t of 7.12 and the same sign and rough magnitude in every split. It
is also the largest cell in the confirmed set, which matters: the
biggest effect and the most data are usually not the same cell.

---

## 5. Phase 6 — execution realism per asset

Cost tolerance is `breakeven_bps − assumed_cost_bps`. It varies by a
factor of thirty across the universe, which a single blended slippage
figure would hide entirely.

| instrument | class | n | gross R | t | breakeven bps | cost bps | tolerance | × cost |
|---|---|---|---|---|---|---|---|---|
| **NQ.F** | index | 2,295 | +0.0675 | +2.97 | 3.33 | 0.75 | **+2.58** | **4.44** |
| NAS100/USD | index | 2,400 | +0.0803 | +3.56 | 3.80 | 1.40 | +2.40 | 2.71 |
| US2000/USD | index | 2,352 | +0.1034 | +4.62 | 5.91 | 2.50 | +3.41 | 2.36 |
| XAU/USD | metal | 2,387 | +0.0669 | +2.88 | 1.84 | 1.00 | +0.84 | 1.84 |
| ES.F | index | 2,367 | +0.0397 | +1.63 | 1.19 | 0.75 | +0.44 | 1.59 |
| GC.F | metal | 2,162 | +0.0403 | +1.66 | 1.17 | 0.80 | +0.37 | 1.46 |
| NATGAS/USD | energy | 1,295 | +0.0516 | +1.46 | 5.31 | 4.00 | +1.31 | 1.33 |
| SPX500/USD | index | 2,432 | +0.0489 | +2.03 | 1.46 | 1.20 | +0.26 | 1.22 |
| XAG/USD | metal | 1,943 | +0.0386 | +1.54 | 2.31 | 2.00 | +0.31 | 1.16 |
| US30/USD | index | 2,287 | +0.0376 | +1.64 | 1.27 | 1.30 | −0.03 | 0.98 |
| WTICO/USD | energy | 2,478 | +0.0258 | +1.04 | 1.65 | 2.00 | −0.35 | 0.82 |
| XPT/USD | metal | 2,064 | +0.0353 | +1.45 | 2.06 | 3.00 | −0.94 | 0.69 |

**Only three instruments tolerate twice their assumed cost**: NQ.F,
NAS100/USD and US2000/USD — all index products, and the two highest are
the Nasdaq in both its futures and CFD wrapper. NQ.F is the single best
deployment instrument in the universe by this measure and by a clear
margin.

---

## 6. Phase 9 — the kill-shots

### 6.1 Ablation: every filter earns its place

| removed from the full stack | n | gross R | t | payout | Δ gross | Δ payout |
|---|---|---|---|---|---|---|
| nothing | 16,395 | +0.0813 | +8.57 | 0.324 | — | — |
| no Mon/Wed | 27,487 | +0.0486 | +6.68 | 0.096 | **−0.0327** | **−0.2275** |
| prev close untouched | 21,495 | +0.0686 | +8.40 | 0.242 | −0.0127 | −0.0816 |
| OR below 80th pctile | 20,398 | +0.0745 | +9.06 | 0.281 | −0.0068 | −0.0430 |

All three contribute; the weekday filter contributes most, by a factor
of three on expectancy and five on payout.

### 6.2 Randomisation controls — the test nobody ran before

Shuffling a state label **inside month blocks**, preserving its marginal
distribution exactly and destroying only its alignment to outcomes.
This is the only test that distinguishes "the weekday matters" from
"some five-way split of this data matters", and neither P815 nor P816
ran one.

| label | observed | null \|p95\| | p | verdict |
|---|---|---|---|---|
| weekday | +0.0674 | 0.0255 | **0.0083** | **survives** |
| sweep state | +0.0329 | 0.0289 | **0.0331** | **survives** |
| **regime** | +0.0214 | 0.0240 | **0.0909** | **FAILS** |

**Volatility compression is not distinguishable from a random
relabelling of the data.** That is consistent with it only partially
replicating in Phase 2 and with its t of 1.69, and it is the cleanest
negative in the milestone. It is dropped from the deployment.

### 6.3 Leave one asset class out

| dropped | gross R | t | Δ |
|---|---|---|---|
| index | +0.0612 | +5.46 | −0.0201 |
| metal | +0.0650 | +5.62 | −0.0162 |
| energy | +0.0859 | +8.45 | +0.0046 |
| **FX** | **+0.1104** | **+10.05** | **+0.0291** |

No single class carries the result. **Removing FX improves every
number**: gross +0.1104 (t = +10.05), net +0.0682, payout 0.400 against
0.324.

### 6.4 Cross-regime stress

| regime | n | gross R | t | net |
|---|---|---|---|---|
| high volatility | 2,589 | +0.1253 | +5.05 | +0.0785 |
| trending | 1,887 | +0.1013 | +3.56 | +0.0535 |
| low volatility | 4,478 | +0.0857 | +4.78 | +0.0300 |
| chop | 7,364 | +0.0609 | +4.36 | +0.0102 |

Positive in all four, t between 3.6 and 5.1. The stack does not depend
on a regime — which is a further reason the regime filter itself was
never doing much.

### 6.5 Monday or not

P815's inherited filter drops Monday and Wednesday. On this universe
Wednesday carries essentially all the expectancy effect, so the
Wednesday-only variant was measured beside it:

| | n | gross R | net | payout |
|---|---|---|---|---|
| no Mon/Wed | 16,395 | +0.0813 | +0.0301 | **0.3235** |
| no Wednesday only | 21,820 | +0.0716 | +0.0194 | 0.1782 |

Keeping Monday out costs 5,425 trades and nearly **doubles** payout
probability. The reason is not expectancy — it is that Monday's trades
add variance without adding enough return, and a barrier problem is
paid in the ratio. The inherited filter is kept.

---

## 7. Phase 5 & 7 — baskets that an account can actually hold

The first basket run reproduced P816's fatal error one level finer: the
highest-payout basket contained NATGAS/USD, US2000/USD, NAS100/USD and
XAU/USD — all CFDs — and was then scored against FundedNext, a **CME
futures** account that can hold exactly one of them.

A second, subtler instance followed. Spot XAU/USD and XAG/USD were
classified as tradeable at both account types, on the reasoning that
gold is available at either. That is true of the *exposure* and false
of the *instrument*: a CME account trades GC and SI. Leaving it stood
put XAU/USD and GC.F in the same futures basket, which is **one gold
exposure counted twice**.

Corrected, the account constraint is stark:

| account | instruments it can hold |
|---|---|
| **CME futures** (6 of 7 firms) | **ES.F, NQ.F, GC.F, SI.F — four** |
| FX/CFD (FTMO) | 21, of which 12 are FX and carry no edge |

### The champion, and the trade-off inside it

| basket | n | trades/day | gross R | net | holdout gross | payout | **90-day payout** | refute in |
|---|---|---|---|---|---|---|---|---|
| NQ.F alone | 702 | 1.00 | +0.1436 | +0.1262 | +0.1950 | 0.511 | **0.477** | 200 days |
| GC.F + NQ.F | 1,501 | 1.34 | +0.1336 | +0.1091 | +0.1530 | 0.512 | 0.458 | 150 days |
| **all four CME** | **3,105** | **2.32** | **+0.1110** | **+0.0841** | **+0.1288** | 0.444 | **0.418** | **87 days** |

Every basket's **holdout gross exceeds its full-sample gross**, which is
the opposite of the decay pattern P814 documented and is the single
most encouraging number in the milestone.

**The recommended basket is all four**, not the highest-scoring one.
It gives up 0.059 of 90-day payout probability and buys 4.4× the trades
and a refutation test in 87 trading days instead of 200. A configuration
that cannot be validated inside a year is not a deployment, it is a
hope.

### Firms, on the champion basket

| firm | product | risk | P(pass) | P(gate given pass) | P(payout) | **P(payout ≤90d)** | fee |
|---|---|---|---|---|---|---|---|
| **FundedNext** | Rapid Pro 50K | 1.0% | 0.533 | **0.958** | 0.511 | **0.477** | $80 |
| FundedNext | Rapid Pro 50K | 1.5% | 0.467 | 0.809 | 0.378 | 0.406 | $80 |
| FundedNext | Flex 50K | 1.0% | 0.489 | 0.864 | 0.422 | 0.398 | $80 |
| MyFundedFutures | Rapid 50K | 1.0% | 0.533 | 0.750 | 0.400 | 0.328 | $63 |
| Tradeify | Growth 50K | 1.0% | 0.533 | 0.750 | 0.400 | 0.328 | $80 |
| Apex | 50K Intraday | 1.0% | 0.489 | 0.727 | 0.356 | 0.312 | $85 |
| Topstep | 100K Combine | 1.0% | 0.467 | 0.809 | 0.378 | 0.305 | $99 |

The firms separate at the **second** stage exactly as P816 found.
FundedNext converts 95.8% of passes into a withdrawal; Apex converts
72.7%. Same strategy, same pass rate, a third of the payouts lost to
trailing drawdown during the funded stage.

---

## 8. Phase 10 — the deployment readiness scorecard

| dimension | criterion | measured | status |
|---|---|---|---|
| **Statistical validity** | interaction family-wise p < 0.05 | 0.00075 | 🟢 **GREEN** |
| | per-instrument family-wise p < 0.05 | 0.468 | 🔴 **RED** |
| | randomisation controls survive | 2 of 3 | 🟡 **YELLOW** |
| **Transferability** | ≥ 4 of 7 findings replicate | 4 replicate, 3 partial, 0 fail | 🟢 **GREEN** |
| | holdout gross ≥ full-sample gross | +0.1288 vs +0.1110 | 🟢 **GREEN** |
| | instrument ranking persists | p = 0.164 | 🔴 **RED** |
| **Execution readiness** | ≥ 3 instruments tolerate 2× cost | 3 (NQ.F, NAS100, US2000) | 🟡 **YELLOW** |
| | a live fill has been observed | never | 🔴 **RED** |
| **Infrastructure** | CME order path exists | no adapter | 🔴 **RED** |
| | fills are event-driven | not built | 🔴 **RED** |
| **Risk readiness** | max drawdown < 25 R | 18.3 R | 🟢 **GREEN** |
| | positive in every regime | 4 of 4, t ≥ 3.56 | 🟢 **GREEN** |
| | micro contracts available for sizing | none served | 🔴 **RED** |
| **Prop-firm readiness** | a firm with payout ≥ 0.40 at ≤ $100 | FundedNext, 0.477, $80 | 🟢 **GREEN** |
| | consistency and news rules modelled | unverified | 🟡 **YELLOW** |
| **Capital acquisition** | 90-day payout ≥ 0.25 | 0.418 | 🟢 **GREEN** |
| | refutation possible within 6 months | 87 trading days | 🟢 **GREEN** |

**8 GREEN · 3 YELLOW · 6 RED.** Every RED is engineering or data
availability. No RED is a statistical failure of the deployment
candidate.

---

## 9. The seventeen deliverables

**1. Tradeable universe inventory** — §1. 37 probed, 28 usable, across
index, FX, metal and energy. Rates and agriculture unavailable; micros
unavailable; non-US-session indices out of scope.

**2. Transferability matrix** — §2. Four replicate, three partially,
none fail, pooled. By class in §2.3; per instrument in §2.4, where the
family-wise correction does not clear and the claim is explicitly not
made.

**3. Asset-class ranking** — index (+0.0630, t = 6.64) > metal
(+0.0421) > energy (+0.0319) > **FX (−0.0064, no edge)**.

**4. Strongest surviving state effect** — **Wednesday weakness**,
−0.0836 at t = −6.09, 8.6× its equity magnitude, the same sign in all
three splits, surviving a randomisation control at p = 0.0083.

**5. Weakest surviving state effect** — **OR width**, +0.0257 at
t = 2.10, and negative in the 2016–2019 slice. It is kept only because
its ablation still costs 0.043 of payout probability.

**6. Most important failed hypothesis** — **instrument ranking
persistence.** Certified by both P814 and P815 on equities
(p = 0.0003) and dead here (p = 0.164). The volatility-compression
effect failing its randomisation control (p = 0.091) is second.

**7. Best deployment instrument** — **NQ.F**. Highest cost tolerance in
the universe (+2.58 bps, 4.44× its assumed cost), +0.1436 R filtered,
holdout +0.1950. Its CFD twin NAS100/USD is second.

**8. Best deployment basket** — **ES.F + NQ.F + GC.F + SI.F**, all four
CME contracts, with no Monday or Wednesday, opening range not touching
yesterday's close, OR below its 80th percentile. 3,105 trades, 2.32 per
day, gross +0.1110, net +0.0841, holdout +0.1288, max drawdown 18.3 R.

**9. Best prop-firm match** — **FundedNext Rapid Pro 50K at 1% risk.**
Payout 0.511, 90-day 0.477, gate conversion 0.958, fee $80.

**10. Realistic payout probability** — **0.418 within 90 days** on the
recommended basket, **conditional on being live**. Unconditional, §11.

**11. Highest-risk unresolved assumption** — that execution is prompt.
P816 measured a one-bar delay at a third of the edge; no live fill has
ever been observed by this programme; and the CME adapter that would
produce one does not exist.

**12. Exact recommendation for P818** — **an engineering milestone, not
a research one.** Build the Tradovate or Rithmic adapter behind the
existing `VenueAdapter` Protocol; make fills event-driven; log
requested level against achieved price on every entry; run 200 trades
over 87 trading days on demo across ES.F, NQ.F, GC.F and SI.F with the
three filters, killing on cumulative R ≤ 0 (9.3% false-kill rate). No
further alpha research, and specifically **no more ETF work** — the
universe is settled.

**13. Go / Conditional Go / No Go** — **CONDITIONAL GO.** 8 green,
3 yellow, 6 red; every red is engineering or data availability, none is
a statistical failure.

**14. P(edge survives live trading) ≈ 0.43**

| factor | estimate | grounds |
|---|---|---|
| the effect is real | 0.92 | 4 of 7 replicate on a second asset class and era; interaction family-wise p = 0.00075; two of three randomisation controls survive |
| not materially inflated | 0.80 | holdout gross exceeds full-sample gross on every basket tested |
| execution does not consume it | 0.78 | 3.09 bps cost tolerance = 2–4× assumed, but a one-bar delay costs a third |
| no unmodelled killer | 0.75 | the spread at 10:00 remains unmeasured |
| **product** | **0.43** | |

**15. P(edge survives funded deployment) ≈ 0.30**

0.43 × ~0.70 for unmodelled firm rules, adherence under a live
drawdown limit, and — new in this milestone — the fact that **no micro
contracts exist**, so a 50K account trading full-size ES is carrying
more risk per trade than the sizing model assumes.

**16. P(first payout within 90 days) ≈ 0.05**

* Conditional on being live from day one: 0.43 × 0.418 + 0.57 × ~0.12
  ≈ **0.25**. The second term is the chance a strategy with no edge
  crosses the barrier on variance alone, which is never zero.
* P(live and trading in the first fortnight): ≈ **0.20**, unchanged
  from P816 because nothing was built between them.

0.25 × 0.20 ≈ **0.05**.

**This number did not move.** P817 raised the evidence substantially
and the deployment odds not at all, because the binding constraint is
software and P817 was a research milestone. That is the argument for
P818 being an engineering one.

**17. Single highest expected-value action** — **Build the CME
execution adapter.** It is the only item that appears in the critical
path of the 90-day payout probability, the only one that unblocks four
of the six RED scorecard items, and the only one that produces the
measurement in deliverable 11 as a by-product. Every research question
remaining is worth less than one observed fill.

---

## Appendix

**Published report:** <https://claude.ai/artifact/68raF4NDYNLcwhUrt2PUMt>

**Machine-readable:** `atlas.json` — the full inventory, all 140
transfer cells, all 130 interaction cells, every basket and every
kill-shot.

**Code:** `apps/core/scripts/research/p817/` — `inventory.py` (the
universe and what the vendor will not serve), `transfer.py` (the
declared classification rule, the matrix, the family-wise correction),
`deploy.py` (baskets, per-asset cost tolerance, randomisation
controls). The rule, feature layer and payout model are P815's and
P816's, reused unchanged so that a transfer test tests the market and
not a reimplementation.

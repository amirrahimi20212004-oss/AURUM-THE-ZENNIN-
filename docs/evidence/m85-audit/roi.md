# M85 PHASE 6 — RESEARCH RETURN ON INVESTMENT

## What was spent

| quantity | count | note |
|---|---|---|
| **States analysed** | **921,119** | 677,429 on contamination-free labels, plus EDC-01's 243,690 superseded contaminated pass |
| — XAU/USD 5m | 243,676 | the primary corpus |
| — EUR/USD 5m | 262,950 | independent replication |
| — NAS100 5m | 67,056 | the out-of-sample failure |
| — XAU/USD 15m / 1h / 4h | 81,258 / 19,319 / 3,170 | the timescale audit |
| **State × horizon labelled outcomes** | **4,064,574** | six horizons per clean state |
| **Trades analysed** | **290** | M76 discovery 130, M77 validation 160; 193 losses |
| **Features tested** | **13** | 11 screened × 6 horizons = 66 cells in EDC-01 |
| **Conditions tested** | **~1,280** | ~1,020 EDC-02 + 130 M81 + ~100 M83 + 31 M84 |
| **Hypotheses pre-registered and adjudicated** | **8** | Bonferroni α = 0.00625 |
| — passed | **2** | H-M76-3, H-M76-6 — **both about execution, neither about signal** |
| **Milestones** | **9** | M76, M77, EDC-01, EDC-02, M80, M81, M82, M83, M84 |
| **Research commits** | **3** | and none before M83 |
| **Evidence documents produced** | **49** | 41 of them ephemeral |
| **Errors found and recorded** | **15** | all by the programme itself |

**Research hours.** Not recorded anywhere and not reconstructable. That is
itself an audit finding: a programme that tracked 921,119 states to five
significant figures never tracked its own cost. What can be stated is the
*shape* of the spend — nine milestones, of which four (M80, M81, M83, M84)
existed only to attack the work of the other five.

## What knowledge was purchased?

Not profit — none was sought and none was found. The programme bought six
things, and they are worth separating by who they are useful to.

### Knowledge about measurement — the part that transfers

**1. A labelling convention can manufacture predictive structure indistinguishable
from discovery.** Anchoring a forward label on C_t while features are
rearrangements of C_t produced an IC of −0.032 that cleared a permutation null
by 6–8×, held its sign across 14 consecutive quarters, and survived block
permutation and leave-one-year-out. It was subtraction. **78%** of it vanished
when the anchor moved one bar.

**2. The standard statistical defences do not detect it.** Permutation nulls,
block permutation, negative controls A–D, Bonferroni correction, out-of-time
partitioning — the finding passed every one, because none of them asks whether
the feature and the label share a price.

**3. It is detectable from source code alone, before any data is consulted.**
M80 predicted the sign of all ten feature ICs from the formulas, with no market
data, and was right ten times out of ten. That is the cheapest and most
reliable contamination test the programme found, and it required no statistics
at all.

### Knowledge about this market — the part that does not transfer

**4. What remains after contamination is removed is a property of quoting, not
of gold.** An IC of roughly −0.0136 at 15 minutes, replicated to three decimal
places on two independent dealer-quoted instruments across four years and every
market regime — and reversed on the one exchange-traded instrument, non-monotone
in its own deciles, tracking the Roll bid–ask bounce.

**5. The gap is not close.** Break-even needs 18×–357× more explained variance
than exists. More data widens the gap in standard errors. The horizons where
friction becomes affordable need 20–244 years of history.

### Knowledge about Aurum itself

**6. The platform measures itself reliably and the market unreliably.** Every
finding scoring 4–5 on the trust scoreboard is about Aurum's own execution
model; every finding scoring 0 is about the market. Stops overshoot ~46% of the
time by ≥0.15R, consuming 41–96% of net loss; realised payoff is 1.750 : 1.193,
not the designed 2:1.

## The honest accounting

**The programme's single most valuable act cost almost nothing.** M81 changed
one label anchor, ran for 114 seconds, required no new data, no new vendor and
no new features — and destroyed 78% of the platform's headline finding while
moving its baseline by less than 0.3%.

Set against that: **~1,280 conditions tested, 0 of which beat their
pre-registered bar.** The expensive half of the programme — the searching —
returned nothing. The cheap half — the auditing — returned everything.

**What a buyer of this research actually received:** a well-evidenced negative
result about one instrument on one timescale, and a transferable method for
catching a class of error that is invisible to conventional validation. The
second is worth more than the first, and neither is a trading edge.

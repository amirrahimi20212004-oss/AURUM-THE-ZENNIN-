# Phase 2 — Domain Evaluation

Ranked by **expected information gain**, not expected profitability.

A study has high information gain when three things hold at once: the prior is
genuinely uncertain (not already near 0 or 1), the design is powerful enough to
be decisive **either way**, and the answer changes what Aurum does next. A study
that can only confirm what is already believed has an information gain of zero
regardless of how interesting the subject is.

By that standard M76–M92 has a clear lesson: the highest-information studies in
the programme were the ones that **killed** things. M80's contamination test,
M91's artifact detection, M92's horizon sweep. None found an edge; all three
changed everything downstream.

---

## Scoring summary

| Domain | EIG | Data | Cost | Difficulty | P(durable edge) | Priority |
|---|---|---|---|---|---|---|
| **E · Execution Intelligence** | **8/10** | **Held** | **Very low** | Low–Med | <5% edge / **>80% durable cost result** | **1** |
| **B · Order Book Intelligence** | **9/10** | Plan upgrade | Med–High | **High** | **25–35%** | **2** |
| **D · Volatility Intelligence** | **7/10** | Held (realized) / 0.2y (implied) | Low–Med | Medium | 20–30% | **3** |
| **A · Participant Intelligence** | 4/10 | Mostly closed | Low, but forward-only | Medium | 10–15% | 4 |
| **C · Cross-Asset Intelligence** | **3/10** | Shallow legs | Low | Medium | 5–10% | **5** |

B scores highest on information gain and is not first, because information gain
is per-study and priority is per-unit-cost-and-time. E delivers most of B's
prerequisite knowledge for a fraction of the effort, and B's data access is not
yet priced.

---

## E · Execution Intelligence — **Priority 1**

**Expected Information Gain: 8/10.**

| | |
|---|---|
| **Data requirements** | FX tick quotes: **62 pairs, 17 years, 36.5B ticks — held, survivorship-free, artifact-free.** Slippage/impact additionally require **fills**, which Aurum does not have (≈290 trades total). |
| **Cost of research** | **Very low.** No new data, no new vendor, no plan change. Export budget and compute. |
| **Difficulty** | **Low to medium.** The methodology exists and is validated — M90 and M91 are a working pipeline; this applies it to 62× the instruments and 120× the history. |
| **P(durable directional edge)** | **<5%.** Execution intelligence does not produce directional alpha and should not be sold as if it might. |
| **P(durable cost result)** | **>80%.** M90/M91 already produced two on 52 days of one instrument. |

**Why it ranks first despite the lowest edge probability.** The brief asks for
information gain, and E has the highest available per unit of cost by a wide
margin, for three reasons:

1. **It tests the only surviving finding.** F-10 rests on 52 days of XAU/USD.
   Seventeen years of EUR/USD either generalises it into a structural property
   of dealer-quoted markets or kills it as instrument-specific. Both outcomes
   are decisive and the test costs almost nothing.
2. **It makes every other domain's economics computable.** No domain can be
   evaluated for profitability without a measured cost surface, and Aurum's
   current one covers one instrument for 52 days. B, D and A all inherit it.
3. **It closes B-03**, which has blocked `CostModel` since DOC-11 was written.

**Sub-question split, because they are not equally feasible:**

| Sub-question | Feasible now? |
|---|---|
| Spread dynamics | **Yes** — 17 years × 62 pairs |
| Impact estimation | **No** — needs fills or MBO |
| Fill probability | **No** — needs queue position (MBO) or live orders |
| Slippage forecasting | **No** — needs fills; 290 trades is not a sample |

Half of Domain E is immediately available and half is blocked on the same data
that gates Domain B. That is an argument for pricing the MBO upgrade early.

---

## B · Order Book Intelligence — **Priority 2**

**Expected Information Gain: 9/10 — the highest of any domain.**

| | |
|---|---|
| **Data requirements** | LSE MBO — **exists, gated to a higher plan** (D-3). Coinbase L2 snapshots (recorder built) and `level3`/`full` WebSocket for event-level book. |
| **Cost of research** | **Medium to high**, and **currently unpriced**. The vendor relationship, adapter, credential and rate-limit behaviour are already built. |
| **Difficulty** | **High.** Order book research has failure modes Aurum has never encountered — queue position inference, message-rate handling, book reconstruction from events, exchange-specific matching rules. |
| **P(durable edge)** | **25–35%**, the highest of any domain, and the widest error bar. |

**Why the information gain is highest.** It is the only class never tested, and
the failure pattern of M76–M92 points directly at it. The programme established
that information derived from one instrument's price path is at or below its own
noise floor at every horizon and every price definition. **The information that
is not in the price path is in the book** — in who is queued, what cancels, what
replenishes, and what gets absorbed.

Either outcome is decisive. If book structure carries predictive information at
a scale above measured friction, that is the first such finding the programme
would have. If it does not, that closes the last open structural class and the
correct conclusion is that Aurum should not be in prediction at all.

**Why it is not Priority 1.** Two reasons, both practical. The upgrade is
unpriced, so the cost input to the ranking is missing. And Domain E delivers
much of B's prerequisite — a measured cost surface, a validated tick pipeline
at scale, and the execution-state framework — for a fraction of the effort.

**Action before Phase 2 is finalised: price the MBO upgrade.** If it is
affordable, B moves to Priority 1 and the milestone order changes.

---

## D · Volatility Intelligence — **Priority 3**

**Expected Information Gain: 7/10.**

| | |
|---|---|
| **Data requirements** | Realized vol: **held** — any deep tick series (FX 17y, crypto 9.1y). Implied: **VIX 0.2 years**, options 12.3 years of contract ticks, CBOE open interest **forward-only**. |
| **Cost of research** | **Low** for realized; **medium** for implied, and the variance risk premium is **not computable from held data**. |
| **Difficulty** | **Medium.** |
| **P(durable edge)** | **20–30%.** |

**Why it ranks third, and why it is the most under-rated item on this list.**

**F-06 is the only large effect the programme has ever measured.** Volume
percentile against |raw forward return| reads **IC +0.318** at h=3 — roughly
**25× larger than any directional effect nine milestones of searching
produced** (best: −0.0136). It was recovered cleanly as a *positive control*,
proving the pipeline measures real relationships correctly when the label does
not fight them.

It was then set aside, on the reasoning that it is non-directional and therefore
untradeable by a directional position. **That reasoning is about instrument
access, not about the effect.** Volatility is directly tradeable through
options; "non-directional" means "needs a different instrument", not "worthless".

This is the one domain where the starting point is a **measured large effect**
rather than a hoped-for small one. Every other domain begins at zero.

**The binding constraint is implied-vol history, not the effect.** VIX tick data
is 0.2 years and LSE's option chain carries no open interest. The variance risk
premium — the most-studied durable anomaly in this space — is not computable
from held data. That gap, not the science, is what caps D at 7.

---

## A · Market Participant Intelligence — **Priority 4**

**Expected Information Gain: 4/10.**

| | |
|---|---|
| **Data requirements** | Aggressor flow: **LSE crypto `side` is empty (DC-7)**; LSE FX/commodity ticks are quotes, not trades. **Coinbase maker-side works and is verified.** Dealer positioning: COT **rejected on power (DC-5)**; CBOE open interest **forward-only**. |
| **Cost of research** | **Low in money, high in calendar time** — the only open channel accumulates at one day per day. |
| **Difficulty** | Medium. |
| **P(durable edge)** | **10–15%.** |

**Why it scores low despite being intellectually central.** Almost every channel
is closed by data rather than by difficulty:

- Aggressive vs passive flow → needs aggressor labels. Available on **Coinbase
  crypto only**, forward-only.
- Inventory pressure → needs MBO or aggressor flow. Same gate as Domain B.
- Dealer positioning → COT is disproven on power; option open interest starts
  accumulating from the day the recorder runs.

**The information does not arrive fast enough to rank higher.** A study that
cannot begin for twelve months has low information gain *this year*, whatever
its eventual value. M91 Section 4a established this concretely: participant
linkage needs ~50 COT releases, which is ~12 months of accumulation.

**This is an accumulation domain, not a research domain, for now.** The correct
action is to run the recorders and revisit in 12 months — which is why the
recorders were built in M92 and why deploying them is on the critical path.

---

## C · Cross-Asset Intelligence — **Priority 5**

**Expected Information Gain: 3/10 — the lowest, and the only domain with a prior
already updated downward by measurement.**

| | |
|---|---|
| **Data requirements** | Rates **0.2y**; VIX **0.2y**; index 3.6y; futures **1.3y, European only**; sovereign yields 16.7y but low-frequency; equities **survivorship-biased (DC-8)**. |
| **Cost of research** | Low — the data is held. The constraint is that it is thin. |
| **Difficulty** | Medium. |
| **P(durable edge)** | **5–10%.** |

**Why it ranks last.** Two independent reasons, and either alone would be
sufficient:

1. **It has been partially answered, negatively.** M91 ran the cleanest possible
   version of a cross-asset question — does execution state propagate between
   XAU/USD, EUR/USD and NAS100 — with 16,489 and 12,409 shared minutes, and
   found Cramér's V of 0.063 and 0.141 with a **flat lag curve**. That is a real
   prior update, not an absence of evidence.
2. **Every link the brief names has a shallow leg.** Rates→equities has 0.2
   years of rates. FX→commodities has 0.4 years of commodities. Futures lead-lag
   has 1.3 years and the wrong continent — no ES, NQ, CL or GC. The only
   well-matched pair of deep legs is FX↔FX, which is Domain E's territory.

**The honest version:** cross-asset intelligence is not a bad idea, it is an
idea Aurum currently lacks the data to test. Ranking it above better-supported
work would repeat the M76–M92 pattern of researching the corner where the data
is thinnest.

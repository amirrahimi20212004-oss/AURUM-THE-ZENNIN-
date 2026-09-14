# M94 — Programme Reconstruction and the Next Milestone

**Date:** 2026-09-14
**Method:** First-principles reconstruction. Every load-bearing figure recomputed
directly from `docs/evidence/m93zero/m93zero-result.json`, not carried forward
from prior milestone summaries.
**Published artifact:** https://claude.ai/code/artifact/dd85dfa2-64c2-46e0-8911-126691cf458e
**Reproducible basis:** `maker_audit.py` and `frontier.py` in this directory (stdlib only)

**Verdict: the next milestone is one hour long and costs nothing.** The programme's
own cancellation audit specified gate G1 — "a written fee schedule for its own
account, not a published tier table" — and terminated Phase 3 without satisfying it.
The single surviving positive economic measurement in seventeen milestones
(DOGE-USD passive margin, +0.93 bps per fill) is alive only for maker fees below
0.93 bps. Nobody has read the fee schedule.

---

Seventeen milestones, 163 evidence files, one surviving positive economic result — and that result dies at any maker fee above 0.93 basis points. Nobody has obtained the fee schedule. Everything else is downstream of an hour's work that has never been done.

Reconstructed by reading the repository's evidence base directly and recomputing every load-bearing number from the raw result files, not from prior summaries. Where this document disagrees with an existing milestone, the disagreement is shown with the arithmetic.

## Verdict

**Do not run M93. Do not run Phase 3. Do not run a 24-hour recording yet.** The programme's own cancellation audit set a gate — `G1`, "a written fee schedule for its own account, not a published tier table" — and then terminated Phase 3 without satisfying it.

Establish the maker and taker fees Aurum can actually obtain, in writing, at its current volume and at a volume it could plausibly reach. **The single surviving positive measurement in the entire programme — DOGE-USD passive margin of +0.93 bps per fill — is alive only for maker fees below 0.93 bps.** Above that, the frontier is empty by arithmetic and no further market measurement is needed. Below it, a 24-hour zero-cost cross-section becomes the highest-value thing the programme can do.

**[OPINION]** Seventeen milestones have measured the market. The binding constraint has been the fee schedule since at least M90, and it is the one input nobody has read.

## Evidence catalogue

Every load-bearing claim, classified. Recomputed from `m93zero-result.json` and the milestone record rather than carried forward.

### Proven — survives independent recomputation

| ID | Claim | Class | Basis |
| --- | --- | --- | --- |
| P-1 | **Shared-price contamination.** Anchoring an outcome at `C_t` puts the same price in feature and label; all ten measured IC signs were predicted from the formulas alone. 78% of the programme's headline finding was this artifact | FACT | M80, fixed by `label_start_offset=1` |
| P-2 | **ATR-normalisation artifact.** Dividing by ATR at the state couples label scale to any volatility-correlated feature; four of four tested cells invert sign. Scope limit correctly established — cannot flip a signed return | FACT | M86 |
| P-3 | **Volatility clustering is 25× any directional effect.** Volume percentile vs `\|raw forward return\|` = +0.318 at h=3. Functions as a positive control: the pipeline measures real relationships when the label does not fight them | FACT | M86 |
| P-4 | **Trade flow carries overwhelming information.** Aggressor markout 7σ–23σ from zero on all three instruments at all eight horizons, from a free public tape | FACT | Recomputed here from the raw JSON |
| P-5 | **Fees, not spread, are the execution cost on crypto venues.** BTC-USD median spread is 0.0013 bps against an assumed 10 bps round trip — a ratio near 8,000× | FACT | M93-Zero; spread figure verified as internally consistent with a one-cent tick |
| P-6 | **Passive economics are negative on liquid crypto at a zero maker fee.** BTC −0.07 bps, ETH −0.21 bps per fill at their best horizon. Adverse selection exceeds the half-spread by 5×–25× | FACT | Recomputed: t = −7 to −23 |
| P-7 | **Vendor data facts.** LSE `volume` is a tick count; LSE crypto `side` is null in 100% of 2.5M ticks; Coinbase `side` is the maker's; LSE options chain has no open interest; a dataset-wide encoding change on 2026-07-22 | FACT | M86–M92, each independently checkable |
| P-8 | **Execution state has long memory.** STRESSED persistence at k=30 is 0.5102 against a first-order Markov prediction of 0.0920. Held out-of-sample on 5.5M unseen ticks, 9/9 cells same sign within 5% | FACT | M91 — but see U-5 on its value |

### Disproven — and the disproof holds

- **Every Class A directional edge.** `distance_from_prev_low`, `distance_from_prev_high`, `candle_return` and `session = new_york` are all archived. F-01 fires three independent kill rules; the three "separate" features are one degenerate relationship.
- **The Roll bid-ask-bounce mechanism** for F-01. BID/MID/ASK give the same IC; re-established on live-spread data after the original evidence was found to be mechanical.
- **COT data as a feature source.** Rejected on power — weekly releases against a 243,676-state corpus, and 2–3 observations against the live-spread window. A naive join leaks 60.84% of rows.
- **Long horizons as an escape.** The permutation ceiling rises with horizon (+0.18) while the effect falls (−0.23). No horizon is both measurable and affordable — *within the range tested.*
- **Cross-instrument propagation of execution state.** H5 falsified; Cramér's V 0.06–0.14, flat lag curve.

### Unknown — and this is the shorter, more important list

| ID | Unknown | Why it is still open |
| --- | --- | --- |
| U-1 | **What fees can Aurum actually obtain?** | Assumed throughout at "10 bps best published". Never verified against an account. Every headline ratio in the programme scales linearly with it |
| U-2 | **Does any instrument have positive passive margin *and* capacity?** | Measured on three instruments for 43 minutes. One was positive. Its capacity was computed and closed. The other two were not, and no cross-section exists |
| U-3 | **Where does perfect foresight actually cross cost?** | Nothing beyond 300 seconds was ever measured. The "22–39 minute" figure is extrapolated from a power law whose exponent is not constant |
| U-4 | **Does the 43-minute window generalise?** | One session, one day, one regime. Rated MEDIUM by the cancellation audit. Every number in this document inherits it |
| U-5 | **What is the surviving finding worth?** | F-10 predicts execution state 10 minutes ahead, worth 0.074 price units ≈ 12% of median spread. Its value is conditional on having orders to time. With no edge there are no orders |
| U-6 | **Does crypto microstructure transfer to the target asset class?** | Flagged by the cancellation audit as the entire basis of a proposed data purchase, and untested |

## Programme audit

Milestone verdicts. The record is unusually honest — most of the errors below were found by the programme itself, which is the finding that matters most.

| Milestone | Verdict | Reasoning |
| --- | --- | --- |
| M76–M82 | **[Invalid]** | **Contaminated by construction.** 78% of the headline finding was shared-price leakage. The programme retracted this itself, which is the correct outcome and does not make the milestones valid |
| M83 | **[Partially valid]** | Stress-testing methodology sound; the mechanism it attributed (Roll) was later falsified. The cost constant it used (0.25) was described as "measured on gold fills" and was **configured** — retracted at M92 |
| M84–M85 | **[Valid]** | The self-audit and reset. M84 correctly identified that the largest term in its own stopping criterion was assumed rather than measured — and the programme then took eight more milestones to measure it |
| M86 | **[Valid]** | ATR artifact, volume semantics, volatility-clustering positive control. Scope limits stated correctly. The most productive single milestone in the record |
| M87–M89 | **[Partially valid]** | Catalogue and planning work. Sound, but this is three milestones of *specification* against zero milestones of economic measurement — the ordering error the programme later names explicitly |
| M90 | **[Partially valid]** | First real cost measurement, and it found the configured constant was 2.4× optimistic. Three of its claims were then retracted by M91 as artifacts of a contaminated pool. **The unit on the headline "0.60" is still not stated in the finding inventory** |
| M91 | **[Valid]** | Found two vendor artifacts, retracted three of its predecessor's claims, held its own result out-of-sample on 5.5M unseen ticks with frozen thresholds, and falsified its own H5 |
| M92 | **[Valid]** | The invariance audit. Correctly separated claims about the market from claims about the apparatus. Caught and reported its own mis-specified re-check of F-13 rather than quietly fixing it |
| M93 (specified) | **[Invalid]** | Would have spent 30 days and 51 GB testing whether order-book information exists — a question already answered at 18–22σ from a free tape. Gated on information content, not economics |
| M93-Zero | **[Partially valid]** | **Excellent execution, over-extended conclusion.** See below |

### Three findings against M93-Zero

It deserves credit first: it replaced a 30-day, 51 GB programme with 44 minutes and $0, it reported the one result that cut against its own verdict prominently rather than burying it, and it listed its own load-bearing assumptions. That is better practice than most of what it audited.

#### 1 · The power-law fit is misspecified, and the bias runs against the programme

The minimum-viable-horizon figures come from fitting `E|Δmid| = a·hb` across 0.5–300 s. **The local exponent is not constant — it rises with horizon in all three instruments** (BTC 0.52 → 0.68, ETH 0.31 → 0.55, DOGE 0.12 → 0.73). A single global exponent therefore understates the bound at long horizons.

| Instrument | Published | Refit from the top of range |
| --- | --- | --- |
| BTC-USD | 30.2 min | 20.4 min |
| ETH-USD | 38.7 min | 18.5 min |
| DOGE-USD | 22.3 min | 7.7 min |

**[INFERENCE]** Both sets of numbers are extrapolation — **nothing beyond 300 seconds was measured at all.** Criterion C2's claimed "10³–10⁵×" gap rests entirely on a fit, and the fit's error direction favours the programme.

#### 2 · It terminates order-book research; it does not terminate the programme

C2 compares a 22–39 minute viable horizon against a signal horizon of "milliseconds to seconds". That is the correct comparison *for order-book signals*, and it closes Phase 3.

**But M76–M92 operated on five-minute bars at h = 3–72 bars — that is 15 minutes to 6 hours, which sits at or above the crossing point on every instrument.** The measurement says the viable region begins roughly where the rest of the programme was already working. It is evidence against microstructure, not against the programme, and it has been read as both.

#### 3 · Capacity closure generalises from a single instrument

Criterion C5 reads "capacity on *any* positive-economics instrument is below operating cost". One positive-economics instrument was found, out of three tested, in 43 minutes. The capacity arithmetic for it is correct and decisive. **The generalisation to "any" is not supported by n = 1**, and testing it costs nothing.

## Information value

Every remaining unknown, ranked by expected value of information. Impact is scaled to the decision at stake: roughly £50,000 of further engineering time and data spend, which is the operator's number to set, not mine.

| # | Question | Cost | Time | P(change) | EVI |
| --- | --- | --- | --- | --- | --- |
| 1 | **What maker/taker fee can Aurum actually obtain, in writing?** The one surviving positive result dies above 0.93 bps | £0 | 1 hour | 60% | £30,000 |
| 2 | **Does any instrument hold positive passive margin *and* enough flow?** Cross-section of ~100 products, 24 h, free feed | £0 | 24 hours | 25% | £12,500 |
| 3 | **Where does perfect foresight actually cross cost?** Measure h out to 2 hours instead of extrapolating from 300 s | £0 | same run | 20% | £10,000 |
| 4 | **Does the 43-minute result hold across regimes?** Answered as a by-product of a 24-hour window | £0 | same run | 15% | £7,500 |
| 5 | **What is F-10 worth, conditional on having orders to time?** Currently carried as a survivor with no stated value | £0 | 2 hours | 10% | £5,000 |
| 6 | **Does crypto microstructure transfer to FX?** The stated basis of a proposed data purchase | £0–£2k | 1 week | 15% | £7,500 |
| 7 | What does the M90 "0.60" spread figure mean in units? | £0 | 20 min | 5% | £2,500 |
| 8 | Whether the BTC spread "states" are measuring tick-size lock rather than market condition | £0 | 1 hour | 5% | £2,500 |

**[OPINION]** Every question worth asking costs nothing and takes under a week. **That is itself the strongest possible argument against any milestone requiring data purchase, persistent infrastructure or a 30-day window.** Questions 2, 3 and 4 are answered by a single 24-hour recording, which makes them one milestone, not three.

## The next milestone

Applying the programme's own rule — if a one-hour test can replace a one-day test, the one-day test is forbidden — recursively.

**[figure: passive margin vs daily notional, with the £100/day viability threshold — see artifact]* The one remaining economic question, drawn to scale. Margin comes from wide spreads, which means illiquidity. Capacity comes from flow, which means liquidity. Whether any instrument holds both has been tested on three instruments for 43 minutes. The threshold curve is `margin × notional × 0.05 = £100/day`.*

### M94-A · Fee schedule verification

- **Milestone ID** — **M94-A**
- **Question** — What maker and taker fee can Aurum obtain today, and at the highest volume tier it could plausibly reach within twelve months?
- **Hypothesis** — H₁ — an achievable maker fee below **0.93 bps** exists on at least one venue Aurum can access
- **Null hypothesis** — H₀ — the lowest achievable maker fee is ≥ 0.93 bps, in which case the only measured positive margin in the programme is negative net of fees, at every capture rate and every capacity
- **Success** — A written fee schedule tied to an account or a documented tier, with the volume required for each tier stated
- **Failure** — No venue offers a maker fee below 0.93 bps at a volume Aurum could reach
- **Kill criteria** — **If H₀ holds, execution-microstructure research terminates permanently** — not paused, not deferred. The arithmetic closes without further measurement
- **Decision gates** — `D3` · fee ≥ 0.93 bps → terminate
- **Required inputs** — Published fee schedules; an account statement if one exists; the 30-day volume thresholds for each tier
- **Required data** — None
- **Required engineering** — None
- **Cost** — **£0**
- **Duration** — **1 hour**
- **P(success)** — ~35% — the fee tiers that reach 0 bps maker generally require volumes far above anything demonstrated here
- **P(terminates programme)** — **~55%**
- **P(opens new direction)** — ~15% — a venue with a rebate structure would reframe the entire question as a flow-acquisition problem

### M94-B · The margin–capacity frontier

- **Milestone ID** — **M94-B**
- **Question** — Does any instrument on an accessible venue hold a positive passive margin *and* enough daily flow to clear a pre-registered gross floor?
- **Hypothesis** — H₁ — at least one instrument satisfies `(half-spread − adverse selection − maker fee) × notional × capture ≥ floor`
- **Null hypothesis** — H₀ — the frontier is empty: every instrument with positive margin lacks capacity, and every instrument with capacity has negative margin
- **Success** — ≥ 1 instrument clears the floor, with the margin significant at t > 3 and stable across at least three of four six-hour sub-windows
- **Failure** — Frontier empty across the full cross-section
- **Kill criteria** — Frontier empty → **execution alpha is closed by measurement across the universe rather than by extrapolation from three instruments.** That is a materially stronger closure than the programme currently has
- **Decision gates** — `D3` · empty → terminate, publish
- **Required inputs** — Pre-registered floor (the operator sets it), capture assumption, instrument list
- **Required data** — Coinbase public WebSocket, `matches` + `ticker`, ~100 products, 24 hours. Free, unauthenticated. Est. 10–40M messages, 5–20 GB raw, reducible on the fly
- **Required engineering** — Batch the subscription across multiple sockets; stream-reduce rather than store raw; add notional accumulation, which the existing analyser does not compute; extend horizons to 7,200 s
- **Cost** — **£0** plus one machine for a day
- **Duration** — **24 hours recording, 1 day analysis**
- **P(success)** — ~25%
- **P(terminates programme)** — **~60%**
- **P(opens new direction)** — ~25%

## Hostile review of this milestone

#### Attacks that land

- **The fee tier is circular** — the 0 bps maker tier requires volume that requires the 0 bps tier. If M94-A returns "available, at $400M/month", that is D2, and the correct answer is termination, not optimism. *This is why A gates B.*
- **Quoted spread is not an achievable fill.** Half-spread assumes you are at the touch and get filled. Queue position, and the fact that you are filled precisely when you are adversely selected, means realised margin is strictly below measured margin. **Every positive number in the frontier is an upper bound.**
- **Capture rate is invented.** 5% of a venue's flow is an assumption with no basis. At 1%, DOGE's $24/day becomes $5.
- **Wide spreads on illiquid pairs may be uncrossable.** A 2.37 bps spread on a pair with 0.17 trades/s may reflect inventory risk nobody wants, not an unclaimed margin.

- ****[INFERENCE]** M94-B also answers unknowns 3 and 4 as by-products: a 24-hour window measures the perfect-foresight bound directly out to two hours, removing the extrapolation that C2 depends on, and covers four distinct six-hour regimes, removing the single-session limitation the cancellation audit rated MEDIUM. **Three of the top four information gaps, one recording, zero pounds.**** —

#### Why it survives anyway

- **Every attack lowers the measured margin, and the frontier is already nearly empty.** An upper bound that fails is a stronger closure than a point estimate that fails.
- **M94-A costs an hour and can terminate outright.** No version of this argument makes an hour too expensive.
- **The alternative is worse.** The current closure rests on 43 minutes, three instruments, and an extrapolated power law with a non-constant exponent. A 24-hour cross-section replaces all three weaknesses at zero cost.
- **A negative result is publishable and cheap.** "We measured the passive margin–capacity frontier across ~100 crypto instruments and it is empty" is a real contribution and the programme's best remaining asset.

#### The strongest attack: this is still the wrong question

- ****The honest framing: M94 is a termination instrument, not a discovery instrument.** It is worth running because it closes the question at zero cost and with better evidence than currently exists, not because anyone should expect it to find an opportunity. Estimating P(success) at 25% is already generous.** —

## Capital allocator view

| Role | Approve? | Reasoning, and what is still missing |
| --- | --- | --- |
| **Quant fund partner** | **[Yes]** | "An hour to check the fee schedule is not a funding decision, it is basic hygiene that should have preceded M90. I would approve M94-A and ask why it took seventeen milestones. **Missing:** any evidence the team can obtain competitive fees at all, which is the real barrier and is not a research question" |
| **Venture capitalist** | **[No]** | "You are asking me to fund the measurement of whether a market you cannot access has a margin you cannot capture. **Missing:** a customer. The measurement capability here — deterministic replay, honest retraction, pre-registered kill gates — is the asset, and it is pointed at the wrong market" |
| **CTO** | **[Yes]** | "A day of one machine on a free feed, reusing an existing recorder. The engineering risk is subscription batching and disk. **Missing:** stream-reduction rather than raw storage, or 24 hours × 100 products will fill a disk before it finishes" |
| **Research director** | **[Yes, with a condition]** | "Approve, on the condition that the floor and the capture rate are written down *before* the recording starts. The programme's recurring failure is measuring first and setting the threshold afterwards. **Missing:** a pre-registration document, which every prior milestone had and this one does not yet" |

## Final output

### Kill conditions, consolidated

- **M94-A returns a minimum achievable maker fee ≥ 0.93 bps** → execution research terminates permanently. No further measurement required.
- **M94-A returns a sub-0.93 bps fee requiring unreachable volume** → same outcome, recorded as a circularity rather than an arithmetic failure.
- **M94-B frontier empty** → execution alpha closed by cross-sectional measurement. Publish and stop.
- **M94-B frontier non-empty but unstable across six-hour sub-windows** → regime-dependent, treat as unproven, do not proceed to capital.
- **Any milestone proposed that costs more than £0 before M94-A completes** → reject on ordering grounds alone.

### Highest-EV action

#### Do this, and nothing else, first

- ****[OPINION]** Three of four approve, and the dissent is the most important one: the VC is not disputing the measurement, they are disputing the market. **Nothing in M94 addresses that objection, and nothing in the programme's remaining plan does either.**** — It costs nothing, it requires no code and no data, it can terminate seventeen milestones of work with arithmetic, and it is the gate the programme's own cancellation audit specified and then skipped.

### Probabilities

| Question | Probability | Reasoning |
| --- | --- | --- |
| **The entire programme should stop** | 75% | Defined as: no directional or execution edge survives to a funded strategy. Seventeen milestones, one surviving Class A finding which is a cost result rather than an edge, and the one positive economic measurement closed by capacity. The 25% remainder is almost entirely the untested cross-section |
| **The roadmap direction is wrong** | 65% | Not because the questions are bad but because the ordering is. The programme has repeatedly tested the strong assumption while assuming the weak one — M84 identified this, M93-Zero named it, and the fee schedule is still unread |
| **At least one major assumption remains unmeasured** | 95% | Four are identifiable right now: the fee schedule, the achievability of quoted-spread fills, the capture rate, and whether crypto microstructure transfers to the target asset class. The base rate for finding a fifth on the next audit is high |
| **M94-A alone terminates the programme** | 55% | The sub-1 bps maker fees that the only positive result requires are, on published tier structures generally, reserved for very high volume. One hour decides it |

### Executive summary in one paragraph

- **The programme has produced a durable and genuinely valuable body of measurement results — how to label without contaminating, how not to normalise, what vendor data actually contains, and that execution conditions cluster in time — and no tradeable edge. Its own cancellation audit correctly terminated Phase 3 in 44 minutes for zero pounds, and in doing so found one positive economic result and closed it on capacity from a sample of one instrument. **Three weaknesses remain in that closure: an extrapolated power law with a non-constant exponent, a single 43-minute regime, and a fee assumption that was flagged as load-bearing and never checked.** All three are fixable for nothing. The fee assumption is fixable in an hour, and it gates the other two, because the only positive margin ever measured in this programme survives no maker fee above 0.93 basis points. **[OPINION]** Read the fee schedule. Then, and only if it passes, record a day of the free tape across a hundred instruments and draw the frontier. If it is empty — which is the likely outcome — the programme closes on measurement rather than on inference, which is the best ending available to it.** — **Limits.** Every figure derived from M93-Zero inherits its sample: three instruments, 43 minutes, one session, one day. The maker-margin calculation assumes fills at the quoted touch with no queue cost, which makes every positive number an upper bound. The 0.93 bps threshold is the best margin observed in that sample and would move with a larger one. **[OPINION]** This is not an independent review — it was produced by the same system that wrote several of the documents it audits, and the correct response to a self-audit that keeps finding errors is an outside reader, not another pass.
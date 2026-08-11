# Owner Decision Memo — OD-1 (Entry Mechanism) and OD-2 (Trigger Definition)

| Field | Value |
|---|---|
| Document | Decision memo for `docs/14` §15 OD-1 and OD-2 |
| Status | **OWNER-DECIDED 2026-08-11** — a §15 decision record. **Not** a §16 sign-off; DOC-14 remains PROPOSED — UNAPPROVED and B-07 remains OPEN |
| Prepared | 2026-08-11 |
| Evidence base | `docs/evidence/m72b-rsk08-conformance.md`, commit `2dd050a` |
| Measurement tool | `apps/core/scripts/rsk08_conformance_report.py` |
| Population | 583 candidates, XAU/USD, 2025-10-12 22:05Z → 2025-11-27 19:30Z |

Every number in this memo was produced by executing the named
interpretation against the real verified population and reading the
result. Nothing is estimated. All mutations were reverted; production
diff is zero.

---

## 1. OD-1 — Entry mechanism (E-01)

### The question in plain English

When the strategy decides a pullback has resolved and it wants to buy,
**at what price does it commit?** Three mechanisms are on the table:

- **A — stop-entry at buffer (proposed, and what the code does today).**
  Place a resting stop order slightly *above* the level price just broke,
  offset by `entry_buffer_atr × atr`. It fills only if price keeps going.
- **B — market-on-next-open.** Buy at the market as soon as the trigger
  candle closes. Certain fill, no confirmation.
- **C — limit at retest.** Rest a limit order *at* the broken level and
  wait for price to come back to it. Better price, uncertain fill.

### Every implementation currently implied

| Source | Implies |
|---|---|
| `docs/14` §9 E-01 | Stop-entry at `trigger_close_high + entry_buffer_atr × atr` |
| `docs/14` §15 OD-1 | All three listed as open |
| `strategy.py:266-271` | Stop-entry at `reference_level ± entry_buffer_atr × atr` |
| `docs/11` §5 | Fill semantics deferred — spread/slippage magnitudes unset (B-03) |

The spec and the code agree on the *mechanism* (stop-entry at a buffer)
and disagree on the *reference level*. That disagreement is OD-2's
subject, not OD-1's, and is treated in §2 below.

### Measured impact

| Interpretation | Candidates | Long/Short | Min (bp) | Median | Max | RSK-08 | RSK-09 |
|---|---|---|---|---|---|---|---|
| **A — stop-entry at buffer** *(current)* | 583 | 363/220 | **5.924** | 0.00284202 | 0.02861345 | 0 | 0 |
| B — market-on-next-open | 583 | 363/220 | 5.912 | 0.00313236 | 0.03146283 | 0 | 0 |
| C — limit at retest | 583 | 363/220 | **5.290** | 0.00270464 | 0.02809775 | 0 | 0 |

Relative to A:

| | Min | Median | Max | RSK-08 headroom |
|---|---|---|---|---|
| A | — | — | — | **+18.5%** |
| B | −0.2% | **+10.2%** | +10.0% | +18.2% |
| C | −10.7% | −4.8% | −1.8% | **+5.8%** |

**Entry and stop.** All three leave `stop` untouched — S-01 derives the
stop from the deepest pullback candle and never references entry. Only
`entry` moves, and because `distance_fraction = |entry − stop| / entry`,
entry sits in both numerator and denominator, so every candidate reprices.

**Candidate count is invariant at 583 under all three.** This is the
single most important measured result in this memo: OD-1 does not change
*which* instants produce candidates, only *at what price*. The C-07
degenerate-geometry guard never fires under any interpretation.

### Recommendation — **Option A, stop-entry at buffer**

1. **It is the only option that preserves the §20 evidence.** A is what
   was measured. B and C each produce a different fraction digest and
   would require re-baselining `EXPECTED_FRACTION_DIGEST` and re-issuing
   the evidence record.
2. **It has the largest margin on the binding constraint.** RSK-08 is the
   constraint that nearly failed under earlier bound-only analysis. A
   holds 18.5% headroom; C holds **5.8%** — 0.29 bp of absolute room
   above a 5.0 bp floor. C moves the strategy materially closer to a
   rule that rejects trades outright.
3. **B makes execution assumptions load-bearing while B-03 is open.**
   Market-on-next-open has no confirmation and its realised cost is
   dominated by spread, for which no magnitude exists and none can be
   derived (no bid/ask series exists at any layer). A stop-entry at a
   buffer is the conservative choice precisely because it does not
   require trusting an unmeasured fill assumption.
4. **C's measured numbers flatter it in a misleading way.** Its narrower
   distances assume the limit *fills*. A resting limit at the broken
   level only fills if price returns to it, so the 583-candidate
   population overstates realisable trades under C in a way the other two
   do not. The measurement cannot correct for this, and that asymmetry is
   itself a reason to prefer A.

### Final specification wording

> **E-01 Entry logic [RESOLVED — OD-1, 2026-XX-XX].** Entry is a
> **stop-entry order** at `reference_level + entry_buffer_atr ×
> atr(atr_period)` for a long and `reference_level − entry_buffer_atr ×
> atr(atr_period)` for a short, evaluated at the C-04 trigger candle's
> close. `reference_level` is defined in C-04. Order validity:
> `trigger_expiry` closed 5m candles. Fill semantics per DOC-11 §5.
>
> Market-on-next-open and limit-at-retest were each measured against the
> verified XAU/USD population and rejected **on that measured evidence**
> (`docs/evidence/od1-od2-decision-memo.md`). Unlike OD-2's EMA-reclaim
> and momentum-threshold options, both were fully specified and therefore
> testable; their rejection reflects results, not absence of results.
> Market-on-next-open widens median stop distance 10.2% and makes
> unmeasured execution cost load-bearing while B-03 is open.
> Limit-at-retest reduces RSK-08 headroom from 18.5% to 5.8% and its
> measured population assumes fills that a resting limit may never
> receive.
>
> **Any future change to E-01 voids the §20 measurement** — entry enters
> both the numerator and denominator of `distance_fraction` — and
> requires re-running `scripts/rsk08_conformance_report.py` and
> re-baselining `EXPECTED_FRACTION_DIGEST` with a recorded reason.

---

## 2. OD-2 — Trigger definition (C-04)

### The question in plain English

**What event counts as "the pullback is over, the trend is resuming"?**
Three candidates:

- **A — structural close-above (proposed, and what the code does).** A
  5m candle closes above both the deepest pullback candle's high and the
  previous candle's high.
- **B — EMA-reclaim.** Price closes back above a moving average.
- **C — momentum threshold.** Some momentum measure exceeds a value.

### A finding that narrows the decision

**Two of the three options are not evaluable as written — and that is a
statement about the specification, not about their merit.**

EMA-reclaim names no EMA. Momentum-threshold names neither a measure nor
a value. Neither is a specification; each is a category label. Measuring
either would require first inventing the parameter under test, which
`docs/16` §0's epistemic tiers and this project's standing constraints
forbid.

**This is absence of evidence, not evidence against.** Nothing in this
memo shows that an EMA-reclaim or a momentum trigger would perform worse
than the structural close-above. No such comparison exists, and none can
exist until the missing specification is written. B and C are therefore
recorded as **deferred pending specification — not rejected**.

The consequence for the owner is direct, and has two halves. B and C
**cannot be chosen on measured grounds today**. Equally, adopting A is a
decision made on the evidence that exists — it is **not** a demonstration
that A is superior to two alternatives that were never tested. Choosing B
or C later means writing the specification first, then measuring it, as a
new spec version.

### The live divergence within option A

There is a real, measurable fork *inside* the proposed option, and it is
the decision actually facing the owner:

| Source | Entry reference level |
|---|---|
| `docs/14` §9 E-01, literal wording | `trigger_close_high` = **the trigger candle's own high** |
| `strategy.py:244` | `reference_level = max(H_pb, H_prev)` — **the level the close had to exceed** |

Both are "structural close-above". They differ in what entry is anchored
to. This divergence is recorded in
`test_b4_entry_tracks_the_c04_reference_level` and was surfaced by the
M72a retrofit.

### Measured impact

| Interpretation | Candidates | Long/Short | Min (bp) | Median | Max | RSK-08 | RSK-09 |
|---|---|---|---|---|---|---|---|
| **A — structural reference level** *(current)* | 583 | 363/220 | 5.924 | 0.00284202 | 0.02861345 | 0 | 0 |
| A′ — spec-literal trigger-candle high | 583 | 363/220 | 7.586 | 0.00354695 | 0.03295200 | 0 | 0 |

Relative to A: min **+28.0%**, median **+24.8%**, max **+15.2%**.

Candidate count and long/short split are again **invariant at 583 and
363/220** — because this fork changes the entry *reference*, not the
trigger *gate*. C-04's condition (`close > max(H_pb, H_prev)`) is
identical under both readings.

### Recommendation — **structural close-above, anchored to `reference_level`; correct E-01's wording**

1. **The trigger candle's own high is arbitrary; the reference level is
   structural.** The trigger bar's high is whatever that one bar happened
   to print and may be a long wick with no participation behind it.
   `max(H_pb, H_prev)` is the level price was *required* to clear — it is
   the claim the strategy is actually making.
2. **The literal reading is measurably worse per trade.** It widens
   median stop distance 24.8% for the same stop placement, which
   mechanically reduces R per unit of risk. It buys a larger RSK-08
   margin (51.7% vs 18.5%), but RSK-08 already passes with 18.5% and
   there is no evidence that a wider entry is otherwise desirable.
3. **Single-bar-extreme anchoring is a determinism hazard.** One bad tick
   in the trigger bar's high moves entry directly. The structural level
   is drawn from two candles and is correspondingly harder to perturb.
4. **It preserves the §20 evidence.** A′ produces a different digest and
   forces re-baselining.

The wording, not the code, is what changes.

### Final specification wording

> **C-04 Trigger [RESOLVED — OD-2, 2026-XX-XX].** The trigger is a
> **structural close-above**, evaluated on confirmed 5m closes only,
> never on a synthetic intra-candle fill:
>
> - long: `close > H_pb` **and** `close > H_prev`
> - short: `close < L_pb` **and** `close < L_prev`
>
> where `H_pb`/`L_pb` are the deepest pullback candle's high/low and
> `H_prev`/`L_prev` are the immediately preceding candle's high/low.
>
> **`reference_level`** — the anchor E-01 builds entry from — is
> `max(H_pb, H_prev)` for a long and `min(L_pb, L_prev)` for a short.
> **It is deliberately *not* the trigger candle's own high or low.** The
> trigger candle's extreme is whatever that single bar printed and may be
> an unrepresentative wick; `reference_level` is the level price was
> required to clear, which is the structural claim this strategy makes.
> This resolves the divergence between §9 E-01's earlier wording and the
> implementation in favour of the implementation, on the measured and
> reasoned grounds in `docs/evidence/od1-od2-decision-memo.md`.
>
> EMA-reclaim and momentum-threshold are **deferred pending
> specification — not rejected.** Neither names an indicator or a
> threshold value, so neither can be measured without first inventing the
> parameter under test, which DOC-16 §0 forbids. **No evidence exists for
> or against either option, and this resolution asserts none.** Adopting
> either later requires writing that specification first, then a new spec
> version carrying its own parameters and its own §20 re-measurement.

---

## 3. Combined effect of the recommendation

| Consequence | Effect |
|---|---|
| Production code change | **None.** Both recommendations adopt current behaviour |
| §20 measurement | **Preserved.** Digest `3f97958c…` remains valid |
| Documentation change | §9 E-01 reworded; §15 OD-1/OD-2 marked RESOLVED. **No §16 checkbox is signed by this action** |
| Unblocks | §11 review of parameter *values* — buffer semantics are now fixed. §11's **structure** still depends on OD-5 (shared vs per-direction parameters), which remains open |
| Engineering effort | ~0.5 day, documentation only |
| Effort if an alternative is chosen instead | ~0.5 day, plus one measurement run, plus a re-baselined digest and re-issued evidence record |

**Conformance is not at risk under any measured interpretation.** All
four measured variants produced 0 RSK-08 and 0 RSK-09 violations across
583 candidates. The decision is therefore a design and evidence-stability
decision, not a safety decision. The one caveat worth carrying: option C
(limit at retest) reduces RSK-08 headroom to 5.8%, which is the only
measured result that approaches a hard rule.

### Epistemic status of every option considered

| Option | Status | Basis |
|---|---|---|
| OD-1 A — stop-entry at buffer | **Recommended** | Measured — 0 violations, widest RSK-08 headroom |
| OD-1 B — market-on-next-open | **Rejected** | Measured — *evidence against*: median +10.2%, makes unmeasured execution cost load-bearing |
| OD-1 C — limit at retest | **Rejected** | Measured — *evidence against*: headroom 18.5% → 5.8%, population assumes uncertain fills |
| OD-2 A — structural reference level | **Recommended** | Measured — 0 violations |
| OD-2 A′ — spec-literal trigger high | **Rejected** | Measured — *evidence against*: median +24.8%, single-bar anchoring |
| OD-2 B — EMA-reclaim | **Deferred — underspecified** | **No evidence either way.** Names no EMA; not testable as written |
| OD-2 C — momentum threshold | **Deferred — underspecified** | **No evidence either way.** Names no measure and no value; not testable as written |

Five options carry measured evidence for or against them. Two carry none,
and this memo asserts nothing about their merit. **"Deferred" is not a
weaker form of "rejected"** — the two are different in kind. Only the
specification's silence separates the deferred options from being
testable; nothing about their likely performance is known, and nothing
here should be cited as though it were.

---

## 4. Owner decision record

| Decision | Resolution | Status | Date |
|---|---|---|---|
| **OD-1** Entry mechanism | Stop-entry at buffer (option A) | **OWNER-DECIDED** (§15) | 2026-08-11 |
| **OD-2** Trigger definition | Structural close-above anchored to `reference_level`; E-01 wording corrected | **OWNER-DECIDED** (§15) | 2026-08-11 |

The owner decided both items by direct authorization on 2026-08-11,
recorded in `docs/14` §15 as `RESOLVED 2026-08-11`.

**This is an owner decision under §15. It is not approval, and it is not
a §16 sign-off.** DOC-14's own approval procedure is "Owner signs each
item in §16; spec version becomes 1.0.0; registry records it", and
`docs/13` §34 reserves the word *approval* for human sign-off against
B-07. None of that occurred here:

- the decisions are **owner-decided under §15**;
- DOC-14 remains at spec version **`0.1.0-PROPOSED`**;
- **no §16 item has been signed** through this action;
- **B-07 remains OPEN**;
- **the specification remains unapproved.**

Resolving OD-1 and OD-2 advances the §16 item "§15 open decisions
OD-1…OD-7 resolved" from 0/7 to 2/7. That item stays unsignable until
OD-3 through OD-7 are also resolved.

The decision changed **no production code, threshold, parameter or
measurement**, and post-decision validation confirmed the §20 result is
byte-identical to the one measured before it (digest `3f97958c…`, 583
candidates, 363/220, 0 RSK-08 and 0 RSK-09 violations).

Signing both permits `docs/14` §16 items "§15 open decisions OD-1…OD-7
resolved" (partial) and "§11 parameter defaults and ranges" to proceed.
It does not affect §1.1, §1.2, §19, §21, OD-3, or the reviewer
attestation.

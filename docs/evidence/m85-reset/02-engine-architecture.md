# M85 RESET — PART 2: THE PARTICIPANT INTELLIGENCE ENGINE

## The shape of the change

```
OLD   price ──→ feature ──→ correlation ──→ prediction
                                │
                                └─ M80 found: the correlation was the arithmetic
                                   of feature and label sharing a price

NEW   observable ──→ participant inference ──→ behaviour ──→ flow ──→ impact
                              │                                        │
                              └─ must be stated as an inference        └─ must be
                                 with a falsifiable signature             measurable
                                 before it is used                        in price
```

The critical discipline: **an inferred participant state is a hypothesis, not a
measurement.** "Dealers are short gamma" is not observed; it is estimated from
open interest under assumptions about who holds what. The engine must carry that
distinction in its data model, or it will do to participant inference exactly
what EDC-01 did to price features — treat a construct as an observation.

## Layer model

| layer | contents | verification obligation |
|---|---|---|
| **L-A Observable** | quotes, trades, volume, open interest, COT reports, cross-market prices | certified like L2 candles: integrity states, promotability gate, source lineage |
| **L-B Derived microstructure** | spread, quote velocity, imbalance, delta, absorption | **formula-audited before computation** (see Part 0 §2) |
| **L-C Participant inference** | dealer inventory pressure, gamma sign, crowding, trapped positioning | every value carries an **inference confidence** and the assumption set it depends on |
| **L-D Behaviour** | liquidity withdrawal, forced hedging, absorption-then-reversal | a named mechanism with a stated falsifiable signature |
| **L-E Impact** | measured price response attributable to L-D | measured against the **unconditional baseline**, not zero |
| **L-F Prediction** | only here | must clear the Part 0 IC bar and the Pillar 8 gauntlet |

**Nothing may skip a layer.** A signal that jumps from L-A to L-F is a price
feature wearing a participant costume — which is precisely what M77 found
H-M76-1 to be ("a volatility effect wearing a structure costume").

## Pillar 7 — Edge Source Detection, made operational

Every candidate finding is classified A–I. The taxonomy only has teeth if each
class carries a **discriminating test** — otherwise "Dealer Behaviour" is a
label applied after the fact to whatever was found.

| class | discriminating test | what would falsify the classification |
|---|---|---|
| **A. Dealer behaviour** | Effect concentrates when spread widens and inventory proxies are extreme | Effect is invariant to spread state |
| **B. Liquidity behaviour** | Effect scales with depth withdrawal / quote-cancellation rate | Effect is unchanged when liquidity is deep |
| **C. Inventory behaviour** | Effect follows a directional flow imbalance and decays as it unwinds | No decay after the imbalance clears |
| **D. Hedging behaviour** | Effect keys to gamma sign and strike proximity, strengthening into expiry | No expiry-proximity gradient |
| **E. Positioning behaviour** | Effect appears at positioning extremes and reverses on unwind | Effect is flat across the positioning distribution |
| **F. Macro flow** | Effect is preceded by a move in a leading market (Pillar 5 lead-lag) | Gold leads, or timing is simultaneous |
| **G. Structural** | Effect keys to a session, auction, fix, roll or settlement boundary | Effect is invariant to the calendar |
| **H. Measurement artifact** | Effect changes sign or magnitude under a *neutral* transformation (re-anchoring the label, ATR-normalising, changing venue) | Survives every neutral transformation |
| **I. Unknown** | — | **A finding may not stay here for more than one milestone.** |

**Class H is the default, not the residual.** M80–M84's record is decisive:
of 15 root-caused failures, **7 were Measurement** and only 1 was execution
friction. A new finding is more likely to be an artifact than anything else, and
the taxonomy should encode that prior. The H tests are cheap and run first.

**Aurum has already built the two most useful H tests:**
- **Re-anchoring** — recompute the label one bar later. Destroyed 78% of the
  headline finding in M81.
- **Neutral renormalisation** — divide the feature by ATR on identical rows. It
  flipped NAS100's sign in M83 and exposed a scale artifact masquerading as
  replication.

Both must be mandatory gates, run before any finding is classified A–G.

## Pillar 8 — Governance, codified from what actually worked

The ten audits the brief lists are the right ten. M76–M84 supplies their
operational definitions and, importantly, the order that catches the most for
the least:

| # | audit | pre-registered criterion | cost |
|---|---|---|---|
| 1 | **Formula audit** | Predict the sign of the feature-label correlation from algebra alone, **before touching data** | Near zero — and it caught the programme's largest error |
| 2 | **Contamination** | Re-anchor the label one bar forward; retention ≥ 70% | One re-run |
| 3 | **Measurement** | Neutral renormalisation must not change sign | One re-run |
| 4 | **Replication** | Sign preserved on an independent instrument | One corpus |
| 5 | **Aggregation** | Effect survives at ≥ 2 timeframes | Cheap |
| 6 | **Regime** | No sign reversal in any partition with n ≥ 5,000 | Cheap |
| 7 | **Session** | Same | Cheap |
| 8 | **Stability** | Sign holds in every year, unpooled | Cheap |
| 9 | **Friction** | Edge ≥ friction **measured on the traded instrument** | Blocked until Tier 2 |
| 10 | **Economic viability** | Clears the Part 0 IC bar with margin | Depends on 9 |

**Two rules M76–M84 learned the hard way:**

- **Order matters.** Audits 1–3 cost almost nothing and kill most candidates.
  Running them last — as EDC-01 effectively did — spends a year on results that
  a formula audit would have rejected in an afternoon.
- **Monotonicity is not optional.** M83 found a relationship whose rank
  correlation was real and whose decile profile was a hump, with the extreme
  deciles ordered *against* its own sign. **A conditional-mean profile must be
  produced for every candidate.** An IC without a decile profile is not
  evidence that anything can be traded.

## Pillar 9 — Portfolio thinking, with the multiplicity it implies

"A weak signal across 200 instruments may be more valuable than a strong signal
on one" is true, and it is also the most dangerous sentence in the brief.

With 200 instruments you have 200 opportunities to find noise. The programme
already saw the small version of this: EDC-01 concluded "session effects exceed
feature effects" because it compared raw |IC| across partitions of different
size — a sample-size illusion.

**Required from the outset, not retrofitted:**
- A size-matched null that scales with the number of instruments tested
- Breadth measured as *sign consistency across instruments*, not as mean |IC|
- The pre-registered instrument list fixed **before** results are seen
- Correlation of the signal's *returns* across instruments — 200 instruments
  sharing one macro driver is one bet, not 200

## Pillar 10 — Participant Atlas

Correctly placed last. It is the synthesis of L-C across every observable, and
it cannot be built before the observables exist.

One design constraint worth fixing now: the atlas must record **who is inferred
to be active and with what confidence**, never "who is active." Aurum has no
counterparty data and will never observe a participant directly. Every atlas
entry is an inference from flow, and the moment it is stored as a fact the
engine has committed the EDC-01 error at a higher level of abstraction.

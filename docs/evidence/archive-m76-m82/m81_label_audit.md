# M81 PHASE 2 — CONTAMINATION-FREE LABEL CONSTRUCTION

## Candidate 1 — forward return anchored on C_t+1  **[ACCEPTED, PRIMARY]**

```
label(t, h) = (C[t+1+h] - C[t+1]) / C[t+1]
```

**Separation proof.** The label's price set is {C_t+1, C_t+1+h}. Phase 1
establishes that every feature's newest price is stamped at candle t's close or
earlier. Candle t+1 opens after candle t closes, so C_t+1 is strictly later than
every price any feature touches. The two sets are disjoint by construction, for
every feature, at every horizon. Shared-price contamination is not reduced --
it is **impossible**.

## Candidate 2 — forward return anchored on O_t+1  **[REJECTED]**

```
label(t, h) = (O[t+1+h] - O[t+1]) / O[t+1]
```

O_t+1 belongs to candle t+1, so this satisfies the *letter* of the rule. It was
rejected on measured evidence, not on theory.

Measured on 17,563 contiguous 5m pairs (XAU/USD, 2022 Q1):

| | count | share |
|---|---|---|
| `O(t+1) == C(t)` **exactly** | 1,264 | **7.20%** |
| `O(t+1) != C(t)` | 16,299 | 92.80% |

When different, the median gap is **0.045** price units -- approximately a gold
half-spread, which is what an adjacent-print bounce looks like.

Two independent reasons to reject:

1. In **7.20% of states the vendor's open IS the previous close**, so the label
   would literally share C_t with six features. A rule that holds 92.8% of the
   time is not a rule.
2. Even where they differ, O_t+1 is the *immediately adjacent print* to C_t and
   carries correlated microstructure noise. It satisfies the rule while
   defeating its purpose.

## Candidate 3 — anything anchored on C_t, O_t, H_t, L_t  **[REJECTED]**

This is the contaminated construction M80 dismantled. Rejected by the rule.

## Excursion labels

`max_favourable_excursion` and `max_adverse_excursion` are re-anchored to C_t+1
by the same offset and measured over t+2..t+1+h. They inherit the separation
proof unchanged.

## What the offset costs

One labelled state per contiguous chunk (the tail state can no longer reach its
furthest horizon). Measured: **243,676 states versus 243,690** -- 14 lost across
14 quarter chunks, **0.006%**.

## Verification

`test_label_start_offset_removes_the_shared_price` asserts the exact structural
identity: anchoring state *i* at t+1 produces precisely the outcome that
anchoring state *i+1* at its own t produces, for every horizon. This holds on any
corpus including a flat fixture, so it tests the offset rather than a price path.
6 sampler tests pass.

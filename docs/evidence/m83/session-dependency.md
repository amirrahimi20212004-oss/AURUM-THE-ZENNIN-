# M83 PHASE 1 — SESSION DEPENDENCY (XAU/USD)

Subject: `distance_from_prev_low` (= C_t − L_{t−1}) → forward return, on
M81 contamination-free labels (anchor C_{t+1}). Reference = full-corpus
XAU/USD IC at each horizon. Both pre-registered horizons reported; a
criterion passing at one and failing at the other counts as FAILED.

Reference: h=3 **IC = −0.01359**, h=12 **IC = −0.01124** (n = 243,676).

`new_york` and `london_ny_overlap` are separate labels in Aurum's session
scheme, so "the New York session" is ambiguous. Both readings are reported
rather than one being chosen after seeing the result:
`non_ny_label` removes only the `new_york` label; `non_ny_hours` removes
`new_york` ∪ `london_ny_overlap`.

| session | n | IC h=3 | ret | IC h=12 | ret | verdict |
|---|---|---|---|---|---|---|
| ALL | 243,676 | −0.01359 | 100.0% | −0.01124 | 100.0% | reference |
| asia | 85,249 | −0.01017 | 74.9% | −0.00479 | 42.6% | WEAKENED (h=12) |
| london | 52,752 | −0.01970 | 145.0% | −0.01140 | 101.5% | HOLDS |
| **london_ny_overlap** | **38,084** | **−0.00111** | **8.1%** | **+0.00282** | **25.1%** | **DISAPPEARS (h=3) / SIGN-REVERSAL (h=12)** |
| new_york | 56,411 | −0.01557 | 114.6% | −0.02863 | 254.8% | HOLDS |
| none | 11,180 | −0.05863 | 431.5% | −0.05017 | 446.6% | HOLDS |
| ny_hours | 94,495 | −0.01008 | 74.1% | −0.01565 | 139.3% | HOLDS |
| non_ny_label | 187,265 | −0.01270 | 93.5% | −0.00649 | 57.8% | WEAKENED (h=12) |
| non_ny_hours | 149,181 | −0.01658 | 122.0% | −0.00921 | 82.0% | HOLDS |

## What this says

1. **A sign reversal exists inside XAU/USD alone.** `london_ny_overlap`,
   n = 38,084 — 7.6× the pre-registered n ≥ 5,000 floor — returns
   **+0.00282** at h=12, the opposite sign to the reference. Under the
   pre-registered grade scale this is Grade D on its own, before a single
   other instrument is opened.

2. **The pre-registered session-removal test gives two different answers,
   and both are reported.** Removing only the `new_york` label drops h=12
   retention to 57.8% — below the 70% dependency threshold, so by the
   pre-registered rule New York *is* a dependency at h=12. Removing all
   New York *hours* raises retention to 82%, because the reversing overlap
   bucket is removed along with it. The effect is therefore not "a New York
   property": it is present in London, New York and `none`, and absent or
   reversed specifically in the London/New York overlap.

3. **Effect size is inversely ordered with liquidity.** The largest IC by
   a factor of three is `none` (−0.0586, n = 11,180) — the residual bucket
   outside all three defined sessions, i.e. the thinnest quote traffic in
   the corpus. The smallest is `london_ny_overlap` — the deepest hours of
   the trading day. A market property should not be strongest where the
   fewest participants are present. This ordering is pursued in the
   integrity probe (`m83_mechanism.md`) rather than left as a remark.

## Verdict

Session removal: **FAILED**. Not because the effect vanishes outside New
York — it does not — but because it **reverses sign** in a 38,084-state
partition of the reference instrument itself.

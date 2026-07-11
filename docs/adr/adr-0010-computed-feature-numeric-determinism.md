# ADR-0010 — Numeric Determinism Representation for Computed Feature Values

| Field | Value |
|---|---|
| ADR ID | ADR-0010 |
| Status | **Approved** |
| Date | 2026-07-11 |
| Amends | `docs/18-feature-engine.md` §8.3 (numeric determinism policy), AC-18-7 |
| Concerns | `packages/contracts` (new `DecimalValue` type); `intelligence.features` (Milestone 3) |
| Scope | **Derived/computed decimal values** produced by the Feature Engine (moving averages, ATR, ratios, percentiles, slopes, distances). Does **not** extend to raw vendor-sourced prices — that scope belongs exclusively to `Price` (ADR-0003), unchanged by this ADR. |

## Context

ADR-0003 deliberately scoped itself to "exact, vendor-sourced decimal quantities" and explicitly left computed/derived feature values open, citing different tradeoffs: computed values are not raw vendor facts to preserve exactly, they are quantities Aurum itself derives through arithmetic (division, smoothing, percentile ranking) that inherently introduces rounding decisions no vendor-precision-preservation argument applies to. `docs/18` §8.3/§16 item 4/AC-18-7 recorded this as an explicit open item blocking full Feature Engine numeric-policy sign-off. Milestone 3 requires a real decision before any feature can be computed, because FE-P1 ("deterministic — same inputs + same versions ⇒ identical outputs, bit-stable") is not optional and cannot be satisfied by "we'll decide later."

## Alternatives Considered

Re-examined against the same twelve-ish criteria ADR-0003 used, adjusted for the fact that these values are computed, not preserved:

1. **IEEE-754 `float`** — fast, universal, but ADR-0003's benchmark #1 (`0.1 + 0.2 != 0.3`) applies with *more* force here, not less: a multi-step computed feature (e.g., an EMA recurrence over hundreds of candles) accumulates binary rounding error at every step, and different platforms' math libraries (even different NumPy/BLAS builds) are not guaranteed to produce bit-identical results for the same float sequence of operations — directly threatening FE-P1's "bit-stable" requirement and T-REPLAY.
2. **Python `Decimal` with a pinned context, kept as Decimal throughout** — exact per ADR-0003's own findings, but 47× slower (ADR-0003 benchmark #6) and, if used as the *stored/serialized* representation, reintroduces the same cross-language gap ADR-0003 rejected it for (no native JS/TS decimal type).
3. **Mantissa + explicit scale (`Price`-shaped), reusing `Price` itself** — rejected specifically: ADR-0003 rule 1 states "`Price` is the sole exact-decimal-quantity type... No other module may define a competing price/decimal representation" for its *own* scope (raw prices), and `Price` additionally requires `mantissa > 0` (rule 2) — computed features routinely need zero (a flat candle's body size) and negative (a signed slope, a signed distance-from-extremum) values, which `Price` structurally refuses. Extending `Price`'s constraints would either weaken `Price` itself (touching ADR-0003, out of this ADR's scope) or require a parallel type anyway.
4. **New sibling type, same shape as `Price` (mantissa + scale), computed via a pinned `Decimal` context internally, never stored/serialized as float or Decimal** — the adopted option; detailed below.

## Decision

**Adopt option 4.** A new type, `aurum_contracts.decimal_value.DecimalValue`, structurally identical to `Price` (`mantissa: int`, `scale: int`, representing `mantissa × 10⁻ˢᶜᵃˡᵉ`) but with relaxed construction rules matching what computed values actually need:

### Implementation Rules

1. `DecimalValue` is the sole representation for **computed/derived** decimal quantities the Feature Engine produces (ATR, EMA levels, slopes, ratios, percentiles-as-decimals, distances, body/wick sizes). It is a distinct type from `Price` (ADR-0003) — never used for raw vendor-sourced prices, and `Price` is never used for computed values. The two types do not compete for the same scope; each owns its own.
2. `mantissa: int` may be **any sign, including zero** (unlike `Price`'s strictly-positive rule) — a computed feature legitimately measures zero (no movement) or negative (downward slope, distance below a reference) quantities. This is the one structural difference from `Price`'s validation.
3. `scale: int` must be `0 ≤ scale ≤ 18`, identical to `Price`'s bound, for the identical reason (generous enough for any realistic computed ratio/level while bounding pathological inputs).
4. Canonicalisation: identical to `Price` rule 4 — no automatic trailing-zero stripping; `DecimalValue(mantissa=150, scale=2)` ("1.50") and `DecimalValue(mantissa=15, scale=1)` ("1.5") are distinct, both valid, and each serialises deterministically to its own bytes.
5. **Arithmetic mechanism**: all computation producing a `DecimalValue` (division for ratios, EMA recurrences, ATR smoothing, percentile interpolation) is performed internally using Python's `decimal.Decimal` under a **pinned, explicitly-versioned `decimal.Context`**: 34 significant digits (matching IEEE 854/general-decimal-arithmetic's decimal128 precision — generous enough that no realistic feature computation exhausts it), rounding mode `ROUND_HALF_EVEN` (banker's rounding — the standard, bias-free choice for repeated aggregation, and the IEEE 754-2008 default). This context is a named constant (`intelligence.numeric.FEATURE_DECIMAL_CONTEXT`) — pinned once, never varied per-feature, so "same inputs + same versions ⇒ identical outputs" holds across the entire engine, not just within one feature.
6. `Decimal` itself is **never** the stored, serialized, or cross-module-passed representation — exactly as ADR-0003 ruled for `Price`. A `DecimalValue` is constructed from a `Decimal` result only at the point of quantizing to the feature's **declared output scale** (a property of the feature definition, DOC-18 §5 `output_type`/`units`), via `Decimal.quantize(..., rounding=ROUND_HALF_EVEN)` under the same pinned context, then decomposed into `(mantissa, scale)` via `.as_tuple()` — identical mechanism to `Price.from_str`'s internal use of `Decimal`, just entering from computation rather than string parsing.
7. Wire format is the structured object `{"mantissa": <integer>, "scale": <integer>}`, identical to `Price` (ADR-0003 rule 5) and for the identical reason (a bare string or number invites silent float reintroduction downstream).
8. No `float` may appear anywhere in the construction, validation, comparison, arithmetic, or serialisation path of a `DecimalValue` or in any Feature Engine computation that produces one — mirroring ADR-0003 rule 7, verified the same way (a static source-grep test proving the literal string `"float"` never appears in the relevant modules' computation paths, extended from `packages/contracts/tests/test_price.py`'s existing pattern).
9. **Non-decimal feature outputs are out of this ADR's scope by construction**: pure counts (candles elapsed, swing counts) are plain `int`; categorical/status outputs (session identity, data-quality status) are plain `str`/enum. Only continuous, decimal-valued computed quantities use `DecimalValue`. This mirrors DOC-18 §5's `output_type` field, which already anticipates non-scalar/non-decimal outputs.

### Determinism argument (why this satisfies FE-P1/T-REPLAY)

`decimal.Decimal` arithmetic is exactly specified by the General Decimal Arithmetic Specification (the same specification IEEE 754-2008's decimal formats implement) — given a pinned context (precision + rounding mode), a given sequence of decimal operations produces one exact, specified result, independent of platform, CPU, or Python build, unlike IEEE-754 binary float whose *bit pattern* for a given decimal-looking literal is well-specified but whose *accumulated rounding across many operations* can differ across math-library implementations of transcendental-adjacent operations (though not for the four basic operations Python's `Decimal` itself performs). Because the stored/replayed artifact is the exact `(mantissa, scale)` integer pair — not a re-run of the arithmetic — replay (T-REPLAY) compares stored integers, not recomputed floats, which is unconditionally exact regardless of any of the above; the `Decimal`-with-pinned-context choice matters for the *initial computation* being reproducible the *next* time the same feature version runs (e.g., after a live halt-and-recompute, or a scheduled replay), which is exactly what FE-P1 and T-REPLAY require.

### Evaluation summary (delta from ADR-0003's table, only where it differs)

| Criterion | float | Decimal (kept as Decimal) | `DecimalValue` (adopted) |
|---|---|---|---|
| Bit-stable across multi-step recurrences (EMA, ATR) | Weak — binary rounding compounds | Strong | **Strong — exact decimal arithmetic, pinned context** |
| Handles zero/negative values | Yes | Yes | **Yes (relaxed from `Price`'s positive-only rule)** |
| Cross-language compatibility | Strong | Weak (no native JS/TS decimal) | **Strong — plain integers, same argument as ADR-0003** |
| Performance | Best | Worst (47× slower, ADR-0003 benchmark) | **Moderate — `Decimal` used only for the arithmetic step, not the stored/passed form; acceptable for feature-engine cadence (15m/5m closes, not tick-rate)** |
| Consistency with existing `Price` tooling | N/A | N/A | **High — identical mental model, serialization shape, and test patterns as `Price`; new engineers learn one representation family, not two** |

### Rejected alternatives (delta from ADR-0003)

- **float**: rejected for the same core reason as ADR-0003 (benchmark #1), with the additional force that computed features involve *many* sequential operations (an EMA recomputed over a full historical backfill), where binary rounding compounds in a way a single raw-price field never does.
- **Decimal kept as the stored/passed type**: rejected for the same reason ADR-0003 rejected it for prices (cross-language gap, performance) — retained only as the *internal arithmetic mechanism*, exactly mirroring how ADR-0003 retained it for `Price.from_str`.
- **Reusing `Price` directly**: rejected because it cannot represent zero or negative values without weakening `Price`'s own validated invariants (ADR-0003 rule 2), which is out of this ADR's authority to touch.

## Consequences

- `docs/18` §8.3 is updated: the numeric determinism policy is now resolved for **both** exact vendor-sourced prices (`Price`, ADR-0003) **and** computed feature values (`DecimalValue`, this ADR). AC-18-7 is fully satisfied by the pair of ADRs (the cross-platform hash test itself is implemented as this milestone's T-REPLAY/schema tests — see the completion report for what actually ran).
- Every feature implemented in Milestone 3 (`intelligence.features`) that produces a continuous decimal value uses `DecimalValue`, never a bare Python `float` or `Decimal`, in its public return type.
- `DecimalValue` lives in `packages/contracts` (stdlib-only, alongside `Price`), not in `apps/core`, for the same reason `Price` does: it is a shared contract type, not application logic, and must be importable by any future TypeScript binding (Phase 6) without pulling in application code.
- This ADR does not decide the *feature-specific* output scale for any individual feature (e.g., "ATR is stored at scale 5") — that remains each feature definition's own registered property (DOC-18 §5 `units`/`output_type`), set when that feature's registry entry is created (§6 lifecycle), not fixed globally by this ADR.
- No migration is required: no computed-feature schema existed before this ADR (Milestone 3 is the first implementation of the Feature Engine).

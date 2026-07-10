# ADR-0003 — Numeric Determinism Representation

| Field | Value |
|---|---|
| ADR ID | ADR-0003 |
| Status | **Approved** |
| Date | 2026-07-10 |
| Amends | Resolves the OPEN status recorded 2026-07-10 (Sprint 1 Ticket 2 correction) |
| Concerns | `docs/18-feature-engine.md` §8.3 (numeric determinism policy), AC-18-7; `docs/03-system-architecture.md` §5.2/§5.4 (`CandleClosed` OHLC fields); `packages/contracts` (Sprint 1 Ticket 3) |
| Scope | **Exact, vendor-sourced decimal quantities** — prices (OHLC and similar raw market data). Does **not** extend to derived/computed feature values (moving averages, ATR, RSI, etc.) — see "Scope boundary" below. |

## Context

`docs/18` §8.3 requires bit-stable reproducibility (FE-P1) but left the underlying numeric representation open. This blocked `CandleClosed`'s OHLC fields (Sprint 1 Ticket 3): DOC-03 §5.2 documents "OHLC" as required payload, but every concrete Python numeric type is one of the candidates this ADR had to choose between — there is no neutral option once a schema field must actually hold a price.

## Alternatives Considered

Four representations, evaluated against twelve criteria. Trading profitability was explicitly excluded as a criterion (not relevant to a data-representation decision).

1. **IEEE-754 `float`** (Python `float` / binary64)
2. **Python `Decimal`** with a fixed, explicitly versioned `decimal.Context`
3. **Fixed-point integer** with one globally fixed number of decimal places
4. **Integer mantissa + explicit per-value decimal scale** (`mantissa * 10^-scale`)

## Benchmark / Proof Methodology

Empirical checks run against Python 3.13.5 (this repository's environment) rather than asserted from memory — full output in the Ticket 3 amendment session log:

1. **Binary-representation exactness**: `0.1 + 0.2` → `0.30000000000000004`; `float('1900.10')` formatted to 20 decimal places → `1900.09999999999990905053`. Confirms float does not store the exact decimal value, only the nearest representable binary64.
2. **Vendor-precision preservation**: `float('1900.50') == float('1900.5')` → `True` (both collapse to the identical bit pattern — the vendor's reported precision, 2dp vs 1dp, is destroyed). `Decimal('1900.50').as_tuple()` → `(sign=0, digits=(1,9,0,0,5,0), exponent=-2)` vs `Decimal('1900.5').as_tuple()` → `(digits=(1,9,0,0,5), exponent=-1)` — value-equal, digit-tuple distinguishable. Decimal (and by construction, mantissa+scale) preserve what float cannot.
3. **JSON round-trip** (within Python alone): `json.dumps`/`json.loads` round-trips test values (`1900.1`, `1900.05`, `0.1`, `1900.3`) byte-identically. This shows float round-trips *within one language's own tooling* but does not test cross-language byte-identity, which is the harder, more consequential requirement (see "Cross-language compatibility" below).
4. **Cross-language integer safety**: ECMAScript's `Number.MAX_SAFE_INTEGER` = 2⁵³−1 = 9,007,199,254,740,991 (spec fact, not benchmarked). A price of $1,000,000.00000000 (generous, crypto-level scale=8) has mantissa 100,000,000,000,000 — comfortably within JS's safe-integer range without needing `BigInt`.
5. **Malformed-input rejection**: `Decimal(...)` used purely as an exact string parser correctly rejects `"abc"`, `"1900.05.05"`, `""`, `"1900,05"` (`InvalidOperation`), and correctly flags `"1e10"`, `"NaN"`, `"Infinity"` as needing explicit rejection (non-finite or positive-exponent scientific notation) — this is the exact rejection logic implemented in `Price.from_str`.
6. **Performance**, 200,000 additions: `float` 0.0009s (baseline); plain `int` 0.0008s (0.98× — statistically indistinguishable from float); `Decimal` 0.0402s (**47× slower than float**). Integer arithmetic carries no measurable performance penalty versus float; `Decimal` carries a substantial, real one.

## Decision

**Adopt option 4: integer mantissa + explicit non-negative decimal scale**, as an immutable value type (`aurum_contracts.price.Price`, fields `mantissa: int`, `scale: int`, representing `mantissa × 10⁻ˢᶜᵃˡᵉ`), for every exact, vendor-sourced decimal price field (starting with `CandleClosed`'s `open`/`high`/`low`/`close`).

### Evaluation summary

| Criterion | float | Decimal (fixed context) | Fixed-point (global scale) | Mantissa + scale |
|---|---|---|---|---|
| Byte-identical deterministic serialisation | Weak — cross-language float formatters vary; not exact even within Python (benchmark #1) | Strong — exact string digits | Strong — plain integers | **Strong — plain integers, no ambiguity** |
| Exact equality under replay | Weak — accumulated binary rounding | Strong, if context is pinned | Strong | **Strong — no rounding at all for storage** |
| Cross-language compatibility | Strong — every language has IEEE-754 doubles | Weak — no native JS/TS decimal type; needs a third-party library and non-default JSON parsing | Strong — plain integers/BigInt | **Strong — plain integers/BigInt, no library required** |
| Python + future TypeScript support | Good both, but exactness gap | Good in Python; genuine gap in TS/JS (benchmark #4 context) | Good both | **Good both** |
| Database storage | Native `DOUBLE PRECISION`, fast, but lossy | Native `NUMERIC`, exact, natural fit | Native `BIGINT`, exact, fast | **Maps directly onto `NUMERIC`'s own internal coefficient+exponent, or two plain columns** |
| Arithmetic safety | Weak (benchmark #1) | Strong within a pinned context | Moderate — scale bookkeeping is manual | Moderate — same manual bookkeeping as fixed-point, but only needed when arithmetic is later added (not required for storage/carrying, this ticket's actual scope) |
| Overflow risk | None practically (huge range) | None practically | Real, if scale is too fine for one instrument and too coarse for another | None (Python `int` unbounded; safe-integer range covers any realistic price, benchmark #4) |
| Vendor precision differences | **Destroyed** (benchmark #2) | Preserved exactly | **Destroyed** (one global scale forces one convention) | **Preserved exactly, per value** |
| XAU/USD suitability | Adequate (2dp within float's ~15-17 sig figs) | Excellent | Adequate | **Excellent** |
| Future multi-instrument extensibility | Adequate magnitude-wise, precision issues remain | Good | **Weak** — one global scale can't serve gold (2dp) and crypto (8dp) without compromise | **Excellent — scale travels with the value** |
| Performance | **Best** (benchmark #6 baseline) | Worst (47× slower, benchmark #6) | Good | **Good — matches int, benchmark #6** |
| Operational complexity | **Lowest** — no custom code | Moderate — context management, custom JSON handling, cross-language risk | Moderate-high at multi-instrument scale | Moderate — custom type, but simple and self-contained; no cross-language library dependency |

Mantissa+scale is not merely "the option suggested in the ticket" — it is the only candidate that avoids float's precision loss *and* Decimal's cross-language gap *and* fixed-point's multi-instrument weakness simultaneously. Its real cost (own custom type, no free arithmetic operators from the language) is honestly the same cost fixed-point already pays, for meaningfully better guarantees on the criteria this project weights most heavily (determinism, auditability, vendor-precision preservation, extensibility).

### Rejected alternatives

- **float**: rejected — fails vendor-precision preservation (benchmark #2) and exact-replay guarantees (benchmark #1), the two criteria this platform's core principles (P-01, P-07, P-11) weight above raw performance.
- **Decimal with fixed context**: rejected as the *wire/storage* representation — genuinely the closest competitor (exact, well-specified, natively good in Python), but the missing native JS/TS decimal type is a real, unresolved cross-language risk, and it is 47× slower than integer arithmetic (benchmark #6) for no additional exactness benefit over mantissa+scale. **Retained internally** as the implementation mechanism for `Price.from_str`'s exact string parsing — Decimal's `as_tuple()` gives exact digit/exponent decomposition with zero binary rounding, used only as a parsing utility, never as the stored or serialized representation.
- **Fixed-point (one global scale)**: rejected — actively hostile to "future multi-instrument extensibility" and "preserve vendor precision," two criteria this ADR's brief explicitly required evaluating, and the platform's own roadmap (DOC-18 §14) plans multi-instrument support.

## Implementation Rules

1. `Price` (`aurum_contracts.price`) is the sole exact-decimal-quantity type. No other module may define a competing price/decimal representation.
2. `mantissa: int` must be strictly positive (> 0) — negative-price policy is explicit: negative and zero prices are structurally invalid data, rejected at construction (see `docs/04` P-11 spirit: no fabricated/corrupt data admitted as `verified`).
3. `scale: int` must be `0 ≤ scale ≤ 18` — generous enough for any realistic instrument (gold: ~2dp; crypto: up to ~8dp) while bounding pathological/resource-exhaustion inputs. Not tied to XAU/USD specifically; revisit via a superseding ADR if a real instrument ever needs more.
4. Canonicalisation: **no automatic trailing-zero stripping.** `Price(mantissa=190050, scale=2)` ("1900.50") and `Price(mantissa=19005, scale=1)` ("1900.5") are distinct, both valid, and each serialises deterministically to its own exact bytes every time. This is a deliberate choice, not an oversight — automatically normalising away a vendor's reported trailing zero would destroy exactly the vendor-precision information this ADR was decided to preserve. Determinism here means "the same value always serialises the same way," not "logically equal values are forced into one encoding."
5. Wire format is the structured object `{"mantissa": <integer>, "scale": <integer>}`, never a decimal string. A string invites a careless consumer to `Number(x)`/`parseFloat(x)` it, silently reintroducing float. The structured form makes correct handling the path of least resistance.
6. `Price.from_str` is the only sanctioned string→`Price` constructor; it parses via `decimal.Decimal` internally (exact digit decomposition, never touching `float`) and rejects non-finite values, scientific notation, and malformed strings (benchmark #5).
7. No `float` may appear anywhere in the construction, validation, comparison, or serialisation path of a `Price`.

## Scope Boundary

This ADR decides the representation for **exact, vendor-sourced decimal quantities** — raw prices (OHLC and equivalents). It does **not** decide the representation for **derived/computed feature values** (moving averages, ATR, RSI, regime scores, etc.) — those are already statistical/approximate by nature and may have different, still-open tradeoffs (float's performance advantage may be acceptable there in a way it is not for a raw, replayable price). DOC-18 AC-18-7's cross-platform hash test requirement is satisfied by this ADR for price-typed fields; it remains open for the feature engine's computed-value types generally, pending a follow-up decision when that work begins (Phase 3).

## Consequences

- `CandleClosed.open/high/low/close` are `Price`-typed (Sprint 1 Ticket 3 amendment).
- `docs/18` AC-18-7 is partially satisfied (price-typed fields); the feature-engine-wide cross-platform hash test for computed values remains a Phase 3 open item.
- Any future price-bearing field (e.g. a strategy's stop/target levels, once strategy code exists) must use `Price`, not a new ad hoc numeric type.
- No migration is required: `CandleClosed`'s schema was unreleased/uncommitted at the time of this amendment (Sprint 1 Ticket 3 correction) — the draft schema version `1.0.0` is amended in place, not superseded by a new version. See `docs/adr/README.md` note and the Ticket 3 amendment report for this determination.

# GR-35 Taxonomy Register (governance design)

| Field | Value |
|---|---|
| Date | 2026-11-20 |
| Authority | Owner Phase 8 directions A8 (adopt the layered taxonomy as the governance design) and A9 (withdraw the one-line vocabulary alignment) |
| Basis | Phase 7 K-5 (`5d8d021`) |
| Version | 1 |
| Status | **Design only.** No code is changed. The ACI schemas (`research/aci/schemas.py`) still use the flat `IGNORANCE` and `QUALITY` tuples; that gap is known (K-5) and its alignment needs a separate implementation authorisation |

## 1. Rule

Each record carries **one value per axis**. A value on one axis never replaces a value on another. Axis G is derived,
never stored as a substitute for A–F. Existing value names are kept.

## 2. Axes

| Axis | Question | Values |
|---|---|---|
| A. Evidence type | What kind of claim is this value? | OBSERVED, PROXY, INFERRED, INTERPRETED, RETROSPECTIVE, METADATA |
| B. Delivery quality | How good is a value that *was* delivered? | OK, DEGRADED, DELAYED_RECEIPT, LATE_AFTER_FRONTIER |
| C. Processing state | Where is the datum in ingestion? | ADMITTED, PENDING_CORRECTION, REJECTED_INVALID_CORRECTION, CONFLICTED (an identical duplicate is a no-op, not a state) |
| D. Missing information | Is there a value at all, and why not? | PRESENT; NOT_DELIVERED (the current UNAVAILABLE); WITHDRAWN (cause recorded from axis C); insufficient_data (cause: invalid inputs) |
| E. Outcome censoring | Was the outcome's follow-up complete? | UNCENSORED; CENSORED_SESSION_END; CENSORED_DATA (cause recorded from axis D) |
| F. Knowledge limitation | Can the assessment be made even with data? | UNCALIBRATED, NO_COMPARABLE_HISTORY, NOT_ASSESSABLE, INSUFFICIENT_EVIDENCE |
| G. Decision eligibility | May this record enter a given decision? | ELIGIBLE or INELIGIBLE(reason), derived from A–F by a stated rule |

## 3. GR-35 scope

GR-35 (addendum v2 §6) covers axes D, E and F and the axis-C value CONFLICTED. These values are recorded, counted in
every denominator to which they belong, and reported.

## 4. Classification of the values at issue (Phase 7 K-5.2)

| Value | Axis | Note |
|---|---|---|
| CONFLICTED | C (consequence on D: WITHDRAWN) | The disagreement itself is observed; the true value is unknown |
| CENSORED_SESSION_END | E | Structural censoring |
| CENSORED_DATA | E, with a cause on D | Censoring caused by invalid inputs |
| UNAVAILABLE | D (as NOT_DELIVERED) | Currently also in the code's `QUALITY` tuple: the name is ambiguous there |
| insufficient_data | D | Computed absence |
| INSUFFICIENT_EVIDENCE | F | A study-level verdict (for example the SUI-1 D2 verdict, which is unchanged) |
| UNCALIBRATED, NO_COMPARABLE_HISTORY, NOT_ASSESSABLE | F | — |

## 5. Withdrawn proposal

The Phase 6 register item GOV-GR35-K5 ("Authorise later alignment of the ACI ignorance vocabulary with GR-35", a
one-line addition to `IGNORANCE`) is **withdrawn** (A9). A later implementation, if authorised, splits values by axis
instead of extending one tuple.

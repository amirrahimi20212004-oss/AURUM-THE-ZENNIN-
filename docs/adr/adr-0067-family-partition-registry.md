# ADR-0067 — Family Partition Registry (an additional, tightening-only holdout layer)

| Field | Value |
|---|---|
| ADR ID | ADR-0067 |
| Status | **Proposed.** Implemented as an *additional* layer under owner Decision C (2026-10-23). It needs the owner's sign-off before it is cited as Approved |
| Date | 2026-10-23 |
| Extends | ADR-0016 (holdout-unlock governance). Nothing in ADR-0016 is changed or weakened |
| Amends | Nothing in `docs/03` (module map, import matrix, schema ownership). No production module, schema, role or migration. The code lives in `apps/core/scripts/research/aree/` (research scripts) |
| Creates | `docs/evidence/aree/partition_registry.json` (sha-pinned), `apps/core/scripts/research/aree/guard2.py`, `apps/core/tests/test_aree_guard2.py` |
| Concerns | AREE families (S01, S02, S03, C3 and later). Proposal: `docs/evidence/aree/13-holdout-architecture-proposal.md`. Inputs: `12-exposure-ledger.md` |

## Context

AREE's data guard, `lse.guard`, is one global list of forbidden date
ranges:
- pre-2008 is reserved;
- 2023-01-01 → 2026-09-30 is consumed by the P911 holdout;
- ≥ 2026-10-01 is forward.

It knows nothing about *which instrument* a period was seen on. So:
- it lets any family read 2008–2022 as though fresh, although the
  exposure ledger shows most of it was seen;
- it cannot express that **a proxy carries the same exposure**. SPY
  outcomes expose ES; GLD outcomes expose XAU/USD.

Building this registry found a concrete instance (RE-21). The proposed C3
reserve R02 (gold 2009–2015) was declared "unread" because no committed
study read **XAU/USD** intraday before 2016. But P804/P810 traded the ORB
rule on **GLD** intraday 2008–2026: 4,490 trades, 09:30–16:00 ET.
- The *class* "gold" was therefore seen in US hours throughout 2009–2015.
- A guard keyed on the instrument string would have missed it.

## Decision

1. **A partition registry**, `docs/evidence/aree/partition_registry.json`.
   - It is versioned and append-only.
   - Its sha256 is pinned in `guard2.REGISTRY_SHA`, exactly as a
     preregistration is pinned. A changed file is refused.
   - Each cell has: equivalence class(es), `[start, end)`, resolution,
     optional time-of-day window, status, owner, and exposure-ledger
     evidence.
2. **An additional guard, `guard2.check(...)`**, evaluated in this order,
   failing closed at every step:
   1. **`lse.guard` runs first, unchanged.** Whatever it refuses is
      refused. The new layer can only add refusals, never remove one.
   2. The registry sha is verified.
   3. The instrument is resolved to an **equivalence class** through a
      normalised alias table. An unknown symbol is refused, never treated
      as fresh. That covers a renamed dataset (`XAU/USD.v2`), a new
      proxy, or a typo.
   4. Every overlapping cell applies.
      - Intraday cells apply to daily queries too.
      - Daily cells apply to daily queries only. X03's daily gold
        exposure is weak contamination for intraday families: recorded,
        not enforced.
   5. **The statuses:**
      - **RESERVED, CONSUMED, FORWARD and whole-day PROTECTED refuse
        every purpose.**
      - A **PROTECTED time-of-day** cell (the 15:30–16:30 London FX fix
        on FX and gold) refuses unless the caller declares that exact
        window excluded. The caller must then enforce it, as C3 does
        through `c3_guard`.
      - **SEEN** permits discovery and validation with an
        **EXPLORATORY** ceiling, and refuses confirmation.
      - No cell means UNREAD, subject to the X00 caveat.
3. **`family` is recorded, never consulted.** A new strategy id, family
   name or variant cannot reset exposure.
4. **No unlock mechanism exists in `guard2`, and none is authorised.**
   Owner Decision C explicitly authorises no single-use holdout access.
   ADR-0016 remains the only unlock path, through a named human. Adding
   an unlock path to `guard2` would need its own ADR.
5. **Monotonicity is tested, not promised.** `test_aree_guard2.py`
   enumerates all 56 aliases × 435 date periods × 3 purposes ×
   2 resolutions. It asserts that every combination `lse.guard` refuses
   is also refused by `guard2`: more than 10,000 cases.
6. **Adoption is additive.**
   - New work calls `guard2.check` **in addition to** its existing
     guards. C3 (`c3_signals.load`) calls `lse.guard` (inside
     `aree_data.fetch`), `c3_guard.check_partition` and `guard2.check`.
   - Frozen experiments are **not edited**. S03's frozen code keeps its
     existing guards. A compatibility test shows that S03's declared
     cells are discovery-compatible and capped at EXPLORATORY, which is
     what S03's preregistration already claims.

## Registry contents (pr-1)

| cell | class | period | resolution | status | evidence |
|---|---|---|---|---|---|
| C01 | all | < 2008 | any | RESERVED | lse.guard; R01 |
| C02 | all | 2023-01 → 2026-09 | any | CONSUMED | P911 lock (X05, X08) |
| C03 | all | ≥ 2026-10 | any | FORWARD | R03 |
| C04 | US equity index (SPY, QQQ, ES, NQ, CFDs …) | 2008–2022 | intraday | SEEN | X05, X06, X07, X09 |
| C05 | gold (XAU/USD, GC, MGC, GLD, IAU) | 2008–2022 | intraday | SEEN | GLD ORB P804/P810; X06; X07; X01 |
| C06 | gold | 2009–2015 | intraday | RESERVED | R02 (C3 confirmation; no unlock) |
| C07 | silver, US Treasury, US credit | 2008–2022 | intraday | SEEN | P810 (SLV, TLT, HYG); X07 |
| C08 | FX majors, EU and JP indices | 2016–2022 | intraday | SEEN | X06, X01 |
| C09 | gold, silver, FX, US indices, Treasuries, credit | 2008–2022 | daily | SEEN | X03, X07, X10 |
| C10 | FX majors | 2008 → 2026-09 | any, 15:30–16:30 London | PROTECTED | X11 (PEI-Q1) |
| C11 | gold | 2008 → 2026-09 | any, 15:30–16:30 London | PROTECTED | X11 (AREE convention) |

The registry is more conservative than proposal `13` §3:
- **gold 2008–2015 is SEEN** (GLD, RE-21), not UNREAD;
- **gold 2023+ is not relaxed** for gold families. The proposal had
  offered that, but Decision C allows no weakening.

FX 2008–2015 intraday outside the fix window has no cell. It is UNREAD
in the committed record only (X00).

## Consequences

- **C3** may run discovery (2016–2019) and validation (2020–2022), both
  capped at EXPLORATORY. A confirmatory C3 claim is impossible on any
  2008–2022 gold data:
  - 2009–2015 is RESERVED, and SEEN in US hours via GLD even if it were
    ever unlocked;
  - 2016–2022 is SEEN.

  Confirmation is forward-only (≥ 2026-10-01), under its own future
  preregistration.
- **S03** is unchanged: EXPLORATORY ceiling, as frozen.
- **C1 (FX fix)** stays blocked: C10 is PROTECTED.
- The registry may only be **tightened**. Any edit changes the sha, so
  the edit and the new pin must be reviewed together. A relaxation needs
  a new ADR.
- **Limitations:**
  - The registry is built from the *committed* record. X00 (lost
    scratchpad analyses) means "UNREAD" is best-available, never
    certified.
  - Equivalence classes are a judgement. Gold miners (GDX) and the
    dollar index are deliberately **not** in the gold class. A reviewer
    may tighten that.
  - Time-of-day exposure (e.g. GLD seen only 09:30–16:00 ET) is recorded
    in the cell owner text but enforced as whole-day SEEN, the
    conservative direction.

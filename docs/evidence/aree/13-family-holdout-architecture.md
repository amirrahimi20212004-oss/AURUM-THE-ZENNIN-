# AREE — Proposed Family-Specific Holdout Architecture

**Status: PROPOSAL ONLY. Nothing here is implemented.**
- `lse.guard` is unchanged.
- No protection is loosened.
- Implementation requires the owner's explicit approval (Decision 4), and
  then an ADR extending ADR-0016.

**Inputs:** `12-exposure-ledger.md` / `exposure_ledger.json`; `docs/15`
§5.1–§5.4; ADR-0016.

## 1. The problem with today's guard

`lse.guard` is **global**: one list of forbidden date ranges applies to
every AREE family. This causes two failures in opposite directions.

1. **Too strict for unrelated families.** The window 2023-01 → 2026-09
   was consumed by P911 for US-index *open-drift* intraday outcomes. The
   guard blocks it for gold and FX work too. (Gold 2023+ was read anyway,
   by ORB, X06.)
2. **Too loose about what has been *seen*.** The guard lets any family
   read 2008–2022, yet the ledger shows much of it was seen. Examples:
   - X06: gold, FX and index intraday 2016–2026;
   - X07: index close windows 2008–2026.

   A new strategy ID could treat those outcomes as fresh, which the
   owner's rule forbids.

## 2. Design

### 2.1 A partition registry, versioned and append-only

`docs/evidence/aree/partition_registry.json` (proposed). Its sha256 is
pinned in code, exactly as the preregistrations are. Each entry:

| field | meaning |
|---|---|
| `instrument` | vendor symbol, plus an `equivalence_class` (e.g. {XAU/USD, GC.F, GLD} = gold; {ES.F, SPY, US500 CFD} = US500) |
| `period` | [start, end) UTC dates |
| `time_of_day_mask` | optional, in local exchange time (e.g. FX-fix window 15:30–16:30 Europe/London) |
| `resolution` | daily or intraday (intraday ⊃ daily for exposure purposes) |
| `status` | one of the six states below |
| `owner_family` | the family that consumed, reserved or protects it |
| `evidence` | exposure-ledger row id(s) |

**The six states:**

| state | who may read | for what |
|---|---|---|
| `UNREAD` | any family | discovery, validation, or a confirmation *partition declared in advance* |
| `SEEN` | any family | **discovery only.** Results are capped at EXPLORATORY |
| `CONSUMED` | nobody, for confirmation | discovery only, and only for families *other than* `owner_family`, when the information set is unrelated (§2.3) |
| `RESERVED` | nobody until an owner unlock | after an unlock: one confirmatory read, by one named family, then `CONSUMED` |
| `PROTECTED` | nobody | another programme's evidence (PEI-Q1). The mask applies to signals *and* positions |
| `FORWARD` | monitoring only | data after the freeze date; preregistered forward tests |

### 2.2 The guard query

```
allowed(family, instrument, period, time_of_day, purpose) -> ALLOW / DENY + status ceiling
```

- It resolves the instrument to its **equivalence class**. SPY outcomes
  expose US500, and GLD exposes gold, so the exposure check spans the
  class.
- **purpose = confirmation** requires every overlapping registry cell,
  for the whole class and any intraday or daily resolution at or above
  the test's, to be `UNREAD`, or `RESERVED` with a matching unlock record.
- **purpose = discovery** is allowed on `UNREAD`, `SEEN` and (unrelated
  information set) `CONSUMED`. It is never allowed on `PROTECTED` or on
  `RESERVED` without an unlock.
- Every result file records the cells it read and their statuses. The
  **status ceiling** is computed mechanically: any `SEEN` cell means at
  most EXPLORATORY.

### 2.3 Cross-family contamination: conservative by construction

**"New strategy ID" is not a defence.** A cell becomes `SEEN` for **all**
families once any family has looked at outcomes on that instrument class,
period and resolution, whatever the rule.

The only relaxation is for `CONSUMED`: another family may use it for
*discovery* if its information set is declared unrelated. Example: a
daily carry family on a window consumed by an intraday open-drift family.
Even then:
- the declaration is part of that family's preregistration;
- the result is capped at EXPLORATORY.

### 2.4 Monotonicity invariants (tested, not promised)

1. **Existing protections are preserved.** A property test proves the
   new guard denies everything today's guard denies for the families
   that own those reserves:
   - pre-2008 for open-drift;
   - 2023-01 → 2026-09 for the US-index open-drift and close-window
     families;
   - forward for all.

   In code: `old_denied ⊆ new_denied` for those families. The only
   relaxations allowed are listed explicitly and owner-approved: for
   example, gold 2023+ for *discovery* by a gold family, already `SEEN`
   via X06.
2. **Registry edits only tighten**, with one exception: an owner-signed
   unlock record (ADR-0016 extension) that names reviewer, family, cells,
   reason and scope. Each unlock is single-use, and it flips the cell to
   `CONSUMED` afterwards.
3. **Holdout reads are logged before data are returned**, as with
   `holdout_lock.json` in P911.
4. **Uncertain exposure counts as `SEEN`**, never `UNREAD`. The X00 caveat
   applies to every claim of `UNREAD`.

## 3. Initial registry (proposed contents, from the ledger)

| class | period | mask | status | owner / evidence |
|---|---|---|---|---|
| US500 / US100 (SPY, QQQ, ES, NQ, CFDs) | 2005–2007 | — | `RESERVED` | open-drift (R01) |
| US500 / US100 | 2008–2022 | — | `SEEN` | X05, X06, X07, X09 |
| US500 / US100 / GER40 | 2023-01 → 2026-09 | — | `CONSUMED` | P911 open-drift (X05/X08); P904 close-window (X07) |
| gold (XAU/USD, GC.F, GLD) | 2009–2015 | — | `UNREAD` → **proposed `RESERVED`** for C3 | R02 |
| gold | 2016 → 2026-09 | — | `SEEN` | X06 (ORB), X01 (2021–24), X04 (2024–25), X02 (2026) |
| FX majors | 2009 → 2026-09 | 15:30–16:30 London | `PROTECTED` | PEI-Q1 (X11) |
| FX majors | 2016 → 2026-09 | — | `SEEN` | X06 |
| FX majors | 2009–2015 | outside the fix mask | `UNREAD` (committed record) | X00 caveat |
| gold | 2009 → 2026-09 | 15:30–16:30 London | `PROTECTED` (correlated with the FX fix, AREE convention) | X11 |
| all | ≥ 2026-10-01 | — | `FORWARD` | R03 |

**Consequences** (if approved):
- **S03 (US-index last hour):** discovery on 2008–2022 (`SEEN`), capped
  at EXPLORATORY. Confirmation is forward only.
- **C3 (gold failed breakout):** discovery on 2016–2022 (`SEEN`).
  Confirmation on 2009–2015 after an owner unlock. Forward as well.
- **C1 (FX fix):** blocked. `PROTECTED`, pending PEI-Q1's own exposure
  publication.

## 4. Implementation plan (after approval only)

1. ADR-0067: "Family-specific partition registry (extends ADR-0016)".
2. `partition_registry.json` and a sha-pinned loader. `guard2.allowed()`
   alongside `lse.guard`, which is kept, never replaced, until both agree
   on every existing protection (invariant 1).
3. Tests:
   - the monotonicity property over the existing protections;
   - equivalence-class resolution;
   - time-of-day masks across both DST regimes;
   - unlock is single-use;
   - the status ceiling is computed from the cells read.
4. Each new preregistration declares its cells and purposes. `run`
   refuses if any cell's status does not permit the declared purpose.

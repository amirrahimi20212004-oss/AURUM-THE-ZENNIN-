# AREE — Forward-Observation Protocol (PROPOSAL; item G)

**Status: PROPOSAL.**
- **No guard, registry or code change is made by this document.**
- `lse.guard` and guard2 continue to refuse all data from 2026-10-01
  (registry C03, FORWARD), for every purpose.
- Implementing anything below needs a **separate owner approval and an ADR**.

**Why it matters:** `32` §4. For every current candidate (N1, N2, M1), the
only route to confirmation is prospective.

## 1. Two permissions, kept separate

| permission | what it allows | what it never allows | who grants |
|---|---|---|---|
| **COLLECT** (passive) | fetch the registered instruments' 1m bars for dates **after** the registration date; write them **append-only** to a sealed store outside the repo; commit **hashes only** | any read of prices by research code; any statistic; any summary beyond row counts and hashes | owner, once, through the ADR |
| **INSPECT** (per hypothesis, per look) | run the **frozen** runner of one registered hypothesis on the sealed data up to a **preregistered look date** | an unscheduled look; a changed runner, window or definition; inspecting another hypothesis's outcomes | owner, per look, **named human** (as ADR-0016) |

**Collection is not strictly needed for availability:** the vendor archive
retains history, so forward data could be fetched at inspection time. It
adds two things only:
- **integrity:** proof of what the vendor served at the time, so later
  revisions are detected;
- **independence from vendor retention.**

**Independence comes from not inspecting, not from collecting.** If the
owner prefers, COLLECT can be omitted and INSPECT alone used. Integrity is
then weaker: vendor revisions become undetectable.

## 2. Registration (before any forward date is eligible)

| element | rule |
|---|---|
| Registration record | a commit containing the frozen preregistration, the runner, the event calendar and the look schedule. **Its commit date is the registration date** |
| Pinned identities | sha256 of the prereg, the runner, the event calendar (every event date listed in advance), and, for N1, the official holiday file (pinned before the first look; `32` §8) |
| Eligible dates | strictly after the registration date; nothing earlier, ever |
| Instruments | only those named in a registered prereg (proposal: USD/JPY and EUR/USD for N1/F2; XAUUSD for N2; EUR/USD, USD/JPY and GBP/USD for M1) |
| Windows | COLLECT stores whole days (simpler to verify). The C10/C11 PROTECTED fix windows (15:30–16:30 London) are **excluded at collection**, so PEI-Q1's protected cells are never stored |

## 3. The sealed store (append-only)

- **Layout:** one file per instrument per UTC day, under the AREE scratch
  cache (never the repo).
  - **Content:** the vendor response as served. No transformation.
  - **Ledger:** a line in a committed `forward_ledger.csv` with date,
    instrument, row count, sha256 of the file, and sha256 of the previous
    ledger line. That makes a **hash chain**: any edit or deletion breaks
    every later hash.
- **Append-only rule:**
  - ledger lines are never edited or removed;
  - a vendor revision is stored as a **new** file with a new line marked
    `REVISION`;
  - the original stays.
- **The collector process** may only write, list and hash. Its output to
  the session is row counts and hashes. **It never prints, plots or returns
  a price.**
- **Verification (any time, by anyone):** recompute the file hashes and
  the chain. A mismatch suspends every INSPECT permission until the owner
  rules on it.

## 4. Inspection

- **Looks** are fixed at registration (for example annual, under
  O'Brien–Fleming spending; `32` §2.3).
- **At each look:**
  - the owner names the look;
  - the frozen runner reads the sealed files up to the look date;
  - the stopping rule is applied mechanically;
  - the result is committed together with the ledger hash at that moment.
- **No look may be added or moved.** Missing a look is recorded as skipped,
  and the alpha spent at that look is forfeited, not carried forward.
- **One hypothesis per inspection.** Outcomes of one hypothesis are not
  shown while another is inspected. The exposure ledger (`12`) gains a row
  per look.
- **A definition change after registration** voids that registration. A
  new one starts its own clock on its own later dates.

## 5. Governance changes this would require (NOT made)

1. **A new guard2 purpose** `forward_collect`:
   - ceiling: write-only;
   - allowed on C03 dates after a hypothesis's registration date, for its
     registered instruments only;
   - never on PROTECTED cells.
2. **A new purpose** `forward_inspect`:
   - allowed only with an owner-named look record whose hash matches the
     registration's look schedule.
3. An `lse.guard` exception for **≥ 2026-10-01**, restricted to these two
   purposes.
4. An ADR (proposed number: next free) recording the above, the hash-chain
   rule, and that **ADR-0067's existing ceilings are unchanged** for every
   historical cell.

**Estimated AREE effort after approval:**
- collector, ledger chain and verifier, with tests: 1–1.5 days;
- each registration: about 0.5 day.

## 6. Remaining limitations

- The vendor's forward 1m data quality is unmeasured. Collection would
  reveal row counts, never prices.
- The protocol protects against Aurum's own peeking, **not** against public
  publication of the same effect during the forward period. That would not
  void independence, but it would be recorded.
- A collector that stores whole days stores data that no current
  hypothesis needs. The alternative (window-only collection) narrows
  integrity coverage for future hypotheses.
- The protocol assumes the owner's approval chain is available at each
  look. A missed look forfeits alpha.

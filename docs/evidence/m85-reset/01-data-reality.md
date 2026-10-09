# M85 RESET — PART 1: DATA REALITY AND ACQUISITION TIERS

The ten pillars are not equally reachable. Sequencing them by pillar number
would start with the hardest. This is what each actually requires, measured
against what is in the database today.

## What Aurum has, verified

| asset | state |
|---|---|
| XAU/USD 5m/15m/1h/4h certified L2 | 247,737 / 82,570 / 20,623 / 4,475 candles |
| EUR/USD, NAS100 5m + 1h | 264,355 / 69,628 at 5m |
| **Volume on XAU/USD** | **247,737 of 247,737 populated** — median 240, max 44,158, 5,782 distinct values |
| Volume on NAS100 | 42,528 of 69,628 non-zero (61%) |
| Volume on EUR/USD | **zero** — consistent with spot FX having no central tape |
| Bid / ask / spread | **absent at every layer** (B-03, open since inception) |
| Order flow, options, positioning | absent; no ingestion path exists |
| Economic calendar | **no module exists anywhere in the source tree** |
| Daily candles | **unbuildable** — 538 windows considered, 0 built |

## Acquisition tiers

### Tier 0 — startable today, zero acquisition

| pillar | why it is reachable now |
|---|---|
| **6 — Regime transitions** | Needs no new data. The regime engine is committed, tested, and reconstructs 97.1% definite coverage byte-identically. Transition probabilities, dwell distributions and pre-transition behaviour are re-analysis of an existing corpus. |
| **7 — Edge source taxonomy** | A classification framework. No data. |
| **8 — Discovery governance** | Already exists — it is M80–M84's method. Needs codifying, not inventing. |
| **Volume analysis** | 247,737 populated values, used in zero analyses across nine milestones. Gated on **one vendor question**, not a purchase. |

### Tier 1 — cheap acquisition, existing data model

| pillar | requirement | realistic cost |
|---|---|---|
| **4 — Positioning (COT)** | CFTC publishes Commitments of Traders **free**, weekly, with full history. No vendor negotiation. Needs a new low-frequency table and a publication-lag-aware join. | Lowest-cost pillar in the entire reset |
| **5 — Cross-market** | 10 more instruments from the **same LSE vendor already integrated**. Same ingestion path, same certification cascade, same candle builder. | Vendor cost only; no engineering redesign |

### Tier 2 — new vendor, same data model

| pillar | requirement | blocker |
|---|---|---|
| **1 — Microstructure / quotes** | A vendor publishing bid/ask, plus persistence columns at L0/L1/L2 | **B-03.** The LSE payload carries `open/high/low/close/volume/symbol/ts` and nothing else; `dataset_vendor_lse` sets `bid=None, ask=None`. Ingesting real data did **not** advance this. |

### Tier 3 — new vendor *and* new data model

| pillar | requirement | scale of work |
|---|---|---|
| **2 — Order flow** | Futures tick data with aggressor side (COMEX GC, CME 6E/ES/NQ). New instrument class, contract rolls, expiry calendars, tick-level storage | Largest data-volume commitment in the programme |
| **3 — Options** | Chains, strikes, expiries, implied vols, open interest; a greeks engine; dealer-positioning inference | Largest *modelling* commitment — dealer gamma is an **estimate**, not an observable |

### Tier 4 — synthesis, gated on the above

| pillar | gated on |
|---|---|
| **9 — Portfolio thinking** | Tier 1 Pillar 5 (breadth is meaningless at 3 instruments) |
| **10 — Participant atlas** | Tiers 2 and 3; this is the programme's terminal objective, not its starting point |

## The recommended sequence, and why it differs from pillar order

```
NOW          Tier 0 : volume semantics → volume analysis
                      regime transitions
                      governance codification + edge-source taxonomy
     ↓
NEXT         Tier 1 : COT (free) → cross-market expansion
     ↓
THEN         Tier 2 : quotes (B-03) — also the only way friction is ever measured
     ↓
LATER        Tier 3 : order flow → options
     ↓
TERMINAL     Tier 4 : portfolio → participant atlas
```

**Three reasons this order, not 1→10:**

1. **Tier 0 costs nothing and one of its items is embarrassing to leave undone.**
   Volume has been sitting populated on a quarter-million candles through nine
   milestones. It is the only participant-adjacent signal Aurum already owns.
2. **COT before quotes.** COT is free, public, has decades of history, and
   directly answers Pillar 4's questions ("who is crowded, who is trapped").
   Quotes cost a vendor relationship. Doing the free one first is not timidity;
   it is sequencing by cost per question answered.
3. **Quotes before order flow.** Pillar 1 is a prerequisite for interpreting
   Pillar 2 honestly — and it is the only item in the entire reset that converts
   Aurum's *unmeasured* friction into a measured one. Every economic verdict the
   programme has ever issued depends on that number.

## The one item that should be done this week

**Confirm `volume_semantics` with the vendor.**

`instrument_metadata_versions` declares `volume_semantics = 'unknown'` and
`metadata_version = 'v1-unverified'` for all three instruments, with
`requires_provider_verification = true`. The certification pipeline already
emits `VOLUME_SEMANTICS_UNKNOWN` as a soft warning.

Until that question is answered, 247,737 populated values are uninterpretable —
tick count, notional and contract volume imply different participant models. It
is one email, and it unblocks the only Tier 0 item with genuine participant
content.

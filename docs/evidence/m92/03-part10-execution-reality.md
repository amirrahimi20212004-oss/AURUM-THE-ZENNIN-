# M92 Part 10 — Execution Reality

**Result: no finding is viable at measured costs. Not one, at any horizon, in
any session.**

Reproduce: `apps/core/scripts/research/m92/execution_reality.py`.

---

## 1. What the two cost numbers actually are

This distinction decides the report, and M83 got it wrong.

**Configured: 0.25 price units round-trip.** A backtest constant. DOC-11 §5
requires all three cost components to be "explicit, required … none has a
built-in default", and AC-11-3 records that **"no concrete
spread/slippage/commission magnitude is asserted as a fact about any market"** —
both deferred to B-03.

M83's `economics.md` opens by attributing 0.25 to M77 as *"round-trip friction
0.25 price units (spread 0.15 + 2 × slippage 0.05)"*, "measured on gold fills".
**That contradicts DOC-11 and is corrected here.** The decomposition into 0.15
spread and 0.05 slippage was never established; the whole 0.25 is configured.

**Measured: 0.60 price units.** The median quoted spread of 8,605,401 XAU/USD
ticks, M91-corrected with Artifact A removed. It is a **lower bound on
friction**: it contains no slippage at all, and DOC-11 §5 charges slippage
separately at both entry and exit. True round-trip friction is 0.60 + slippage.

**Period mismatch, declared not hidden.** The edges are measured on
2021-01 → 2024-07 candles; the spread on 2026 ticks. Aurum has no bid/ask before
2026-04-27 (DOC-11 §11 confirms M65's real payload carried none), so this cannot
be fixed, only stated.

## 2. Shortfall multiples (friction ÷ edge; below 1.0 would be viable)

Every edge is quoted from `docs/evidence/m83/economics.md`; none is re-derived.

| id | finding | h | edge (px) | @0.25 configured | @0.60 median | @0.66 p90 | @0.675 p95 |
|---|---|---|---|---|---|---|---|
| F-01a | `distance_from_prev_low`, full corpus | 3 | **−0.00296** | **WRONG SIGN** | WRONG SIGN | WRONG SIGN | WRONG SIGN |
| F-01b | full corpus | 12 | +0.03517 | 7.1× | **17.1×** | 18.8× | 19.2× |
| F-01c | new_york | 3 | +0.01714 | 14.6× | **35.0×** | 38.5× | 39.4× |
| F-01d | new_york | 12 | +0.09142 | 2.7× | **6.6×** | 7.2× | 7.4× |
| F-01e | new_york bottom decile | 12 | +0.14210 | 1.8× | **4.2×** | 4.6× | 4.8× |
| F-03a | `session = new_york`, absolute drift | 12 | +0.12136 | 2.1× | **4.9×** | 5.4× | 5.6× |
| F-03b | `session = new_york`, excess drift | 12 | +0.08591 | 2.9× | **7.0×** | 7.7× | 7.9× |

**Findings viable at the measured median cost: NONE.**

## 3. The shift

Every shortfall worsens by exactly **2.40×** — the ratio of measured 0.60 to
configured 0.25 — because the multiple is linear in cost. The uniformity is
arithmetic, but the consequences are not:

- **F-01e**, the most favourable figure the programme ever produced, goes from
  **1.8× short to 4.2× short**. Under the configured constant it was close
  enough to argue about; under measured spread it is not.
- **F-03a**, `session = new_york` — M83's Grade C, the only finding with no
  sign reversal anywhere — goes from **2.1× to 4.9× short**.
- The two closest-to-viable findings both cross from "arguably within reach of
  execution improvement" to "out of reach of any execution improvement",
  because friction now has a **measured floor of 0.60 before slippage**, and no
  execution work reduces the quoted spread.

**F-01a needs no cost analysis at all.** At h=3 on the full corpus — the
horizon that replicated in all four years and across both OTC instruments, the
strongest surviving reading in the programme — the extreme deciles are ordered
the wrong way. It loses 0.00296 px per trade **before any friction**. No cost
level rescues a negative edge.

## 4. Effect on M84's decision

M84 chose **E — stop market-edge discovery** while explicitly noting that the
largest term in its stopping criterion was assumed rather than measured, and
built a sensitivity table down to an impossible zero spread. Its strongest
rival, option A, was *"acquire quote-level data"*, on the reasoning that
concluding "stop" from an assumed number would repeat the failure M80 caught.

**Part 10 closes that gap.** The spread is now measured, and the measurement
moves the verdict in the direction M84 anticipated but could not confirm: not
0.15 as the M83 decomposition supposed, but **0.60 — four times larger** — and
that is quoted spread alone, before slippage.

M84's sensitivity table asked what happens as friction falls. The measurement
says friction was understated by 2.4× in the other direction. Every cell in
that table was optimistic.

**M84's decision E is confirmed on measured rather than assumed friction.** That
was the one thing it said it could not do.

## 5. Kill-rule application

KR-5 (measured-cost failure) applies to every finding in the table.

| id | KR-5 |
|---|---|
| F-01a | **ARCHIVE** — negative edge before friction |
| F-01b, F-01c, F-01d, F-01e | **ARCHIVE** — 4.2× to 35.0× short |
| F-03a, F-03b | **ARCHIVE** — 4.9× and 7.0× short |

## 6. One thing this strengthens rather than kills

B-03 is the blocker DOC-11 has carried since it was written: no confirmed
bid/ask series, so no spread magnitude. M90 and M91 obtained real tick-level
bid/ask for XAU/USD, EUR/USD and NAS100/USD.

**The spread half of B-03 is now closable for XAU/USD** — with the two caveats
M91 established: usable history begins 2026-07-22, and the pinned era before it
carries no tick-level spread information. The slippage half remains open and
needs fills, not quotes.

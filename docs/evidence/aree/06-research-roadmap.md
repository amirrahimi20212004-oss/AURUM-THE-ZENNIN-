# AREE Deliverable 6 — Prioritised Research Roadmap

Budgets are in **preregistered runs**, the unit that consumes evidence.
Every run is counted in the methodology ledger's trial counter.
Owner decisions are marked **[OWNER]**. AREE does not proceed past them
alone.

## Stage 0 — done in this session

- Environment audit and PEI-Q1 boundary.
- 27-row inventory.
- Shortlist and paper-pipeline design.
- S01 frozen, run, and reported in `05`.
- **Result: no conditional structure detected.** Hence S01-C (1b–1c) does not arise. The one optional amendment S01-A1 (QQQ only, 3 monotone tests) is an owner call. AREE recommends spending the run on Q3.

## Stage 1 — finish the open-drift chapter (weeks 0–2)

| step | what | budget | depends on |
|---|---|---|---|
| 1a | **[OWNER] FTMO free-trial cost protocol** (P912 §C, already frozen): 20 sessions each of US500.cash and US100.cash at 09:35/15:55 | 0 runs (a measurement) | the owner's sign-up |
| 1b | If S01 produced a DISCOVERY CANDIDATE: write S01-C, a confirmation preregistration for **that policy only** | 1 run | `05` |
| 1c | **[OWNER] ADR-0016 decision on MP-3:** may S01-C read SPY/QQQ 2005–2007 once? | — | 1b |
| 1d | Otherwise S01-C waits for forward data (≥ 2026-10-01) as a **monitoring run** with a futility rule, per P912 | 0 runs until it matures | 1b |

**Stage-1 exit rule:**
- If 1a measures a cost > 3.29 bp, **terminate OPEN_DRIFT for FTMO**,
  whatever S01 found.
- If S01 found nothing and 1a passes, OPEN_DRIFT stays INCONCLUSIVE and
  is deprioritised. **No S01-A re-run with new features without a new
  mechanism.**

## Stage 2 — rehabilitation queue (weeks 1–6)

Each item reuses the S01 harness: the partition guard, the poison test,
the explore → check ladder, matched random abstention, and the
conservative-cost total-R gate. Each adds a **gate-satisfiability
section** to its preregistration (MP-1).

| order | candidate (shortlist #) | first run | budget | stop rule |
|---|---|---|---|---|
| 1 | MONTH_END_REBAL (#2) | monthly event test with no-shared-leg controls, 2008–2022 | 2 runs | stop if the CHECK sign flips or the dose-response slope is ≤ 0 |
| 2 | Morning-move continuation (#3) | inverted H2, unchanged parameters | 1 run | stop if corr(daily P&L, S14) > 0.5 (a duplicate bet), or CHECK ≤ 0 |
| 3 | Gap fade on ETFs (#4) | one rule | 1 run | one run, then archive either way (predicted to fail) |
| 4 | Failed breakout on gold (#5) | — | 1 run | **[OWNER/PEI-Q1]** only after PEI-Q1 publishes its gold boundary |

**Conditional research is attached per strategy, never shared.** A
strategy enters its own S0x-conditional pilot only after its
unconditional V1 shows gross > 0 in CHECK. There is no point conditioning
a rule that has nothing to condition.

## Stage 3 — published research pilot (weeks 4–10)

1. Build `papers/` cards and the schema test for P-1, P-2 and P-3
   (`03`).
2. **P-2 merges with shortlist #2.** That gives the rebalancing
   mechanism two sources.
3. **P-1, market intraday momentum.** Re-examination on SPY/QQQ, with
   in-paper years (2008–13) reported separately from post-publication
   years (2014–22). Budget: 1 run plus 1 conditional run.
4. **P-3, the periodicity transfer.** One run. Archive on failure; it
   is a transfer hypothesis with no direct support.

Intake cap: 5 papers per quarter.

## Stage 4 — complete the inventory sweep (months 2–4)

For each remaining inventory row with diagnosis K, L, G or E, and a
"warrants more" other than NO, write a one-page Phase-2 diagnosis:
- competing explanations;
- the smallest decisive experiment.

**Expected volume.** Most rows in the inventory are already A with
adequate power, so this stage is small: about 4 pages.

## Stage 5 — validation and prop-firm integration (only if earned)

**Entry condition:** a strategy reaches VALIDATED RESEARCH CANDIDATE on
untouched data under its frozen rule. Until then, Stage 5 does not run.

**What it then uses:**
- volta's PCAE engine and the product configs verified on 2026-10-14
  (re-verified at use);
- the strategy's own clustered daily P&L;
- US500 and US100 treated as one risk unit (P912);
- fees, survival, time to first payout.

## Methodology notice RE-15 (PEI-Q1, 2026-10-22)

A suspected defect in the P910-X intake power rule: higher costs can make
an underpowered design look acceptable. PEI-Q1 investigates; AREE does
not touch P910-X.

Until PEI-Q1 reports, every queued AREE design below carries a **REVIEW**
flag. Its preregistration must state a cost-independent power target and
pass the cost-monotonicity check (MP-6; ledger §D N-001) before it is
frozen. Q3 (MONTH_END_REBAL) has the highest exposure, because of its
low event frequency.

## Research queue (state at this writing)

| id | item | status | owner gate |
|---|---|---|---|
| Q1 | FTMO cost measurement (P912 §C) | waiting | owner |
| Q2 | S01-A1 (QQQ, 3 monotone tests), optional | not recommended ahead of Q3 | owner; REVIEW (RE-15) |
| Q3 | MONTH_END_REBAL: S02 frozen (`10`), provenance (`09`), audit 0/716, power simulated | **awaiting owner approval to run** | owner; RE-15 addressed (target fixed in rho, cost-independent) |
| Q4 | Morning continuation | queued | REVIEW (RE-15) |
| Q5 | Gap fade ETFs | queued | REVIEW (RE-15) |
| Q6 | P-1 intraday momentum | queued | REVIEW (RE-15) |
| Q7 | P-3 periodicity transfer | queued | REVIEW (RE-15) |
| Q8 | Failed breakout gold | blocked | PEI-Q1 |
| — | ORB family, forced flows A1/B1/D1/H2/I1/F1, trend on CFDs, session fair-price reversion, OHLC state features | **ARCHIVED** | reopening needs a genuinely new, testable explanation (brief, Phase 10) |

## Superseded queue (2026-10-23)

The owner's intraday scope correction supersedes the queue above. The
current order is in `11-intraday-scope-and-shortlist.md` §3–5.

| order | item | gate |
|---|---|---|
| 1 | C2: US500/US100 month-end last-hour rebalancing (S03 preregistration) | owner approval of the design, then of the run |
| 2 | C1: FX month-end 4pm-fix hedge rebalancing | owner confirms PEI-Q1 boundary; family-specific partition guard |
| 3 | C3: XAUUSD failed breakout (DOC-24) | PEI-Q1 gold boundary |
| 4 | C4: US500/US100 market intraday momentum | — |
| 5 | C5: OPEN_DRIFT, forward monitoring + FTMO cost measurement | owner (cost data) |
| — | S02 five-session SPY−TLT | out of scope: preserved, not run |

## Queue after owner decision N-003 (2026-10-23)

| order | item | state | gate |
|---|---|---|---|
| 1 | S03: US500/US100 month-end last hour | frozen (`14`), not run | owner review → run once |
| 2 | C3: XAUUSD failed breakout (DOC-24) | draft (`15`) | owner decisions G1–G3 + harness route → build, freeze, review |
| 3 | C4: market intraday momentum | queued | — |
| 4 | C5: OPEN_DRIFT forward monitoring + FTMO cost measurement | waiting | owner (cost data) |
| — | C1: FX month-end fix | **coordination-blocked** (PEI-Q1 owns the FX fix) | PEI-Q1 exposure publication |
| — | Family-specific holdouts | proposal (`13`) | owner approval → ADR |


## Queue after owner Decisions A–E (2026-10-23)

| order | item | state | gate |
|---|---|---|---|
| 1 | S03: US500/US100 month-end last hour | frozen (`14`); final audit READY (`17`); not run | owner review → run once (command in `17` §8) |
| 2 | C3: XAUUSD failed breakout (DOC-24) | adapter gates 1–7 passed (parity: provisional); frozen for review (`15`); not run | owner Q1 (5m vs 15m regime) and Q2 (MDE ~0.33 R vs 0.10 R target: descriptive run or close) |
| 3 | C4: market intraday momentum | queued | count setups and compute the MDE before ranking (RE-25) |
| 4 | C5: OPEN_DRIFT forward monitoring + FTMO cost measurement | waiting | owner (cost data) |
| — | C1: FX month-end fix | **coordination-blocked** (guard2 C10 PROTECTED) | PEI-Q1 exposure publication |
| — | Holdout architecture | ADR-0067 proposed; `guard2` implemented as an additional layer | owner sign-off; no unlocks authorised |

## Queue after the C3 information-value gate (2026-10-23, `18`)

| order | item | decision |
|---|---|---|
| 1 | S03 frozen run | GO as a large-effect screen, on separate owner approval |
| 2 | C3 v1 (frozen) | NO-GO |
| 2a | C3 v2 futility diagnostic | after the Q1 regime ruling and a re-frozen amendment; otherwise archive DOC-24 on XAU/USD as untestable at 0.10 R |
| 3 | C4 market intraday momentum | count setups, MDE and cost-in-R first (RE-25, RE-32) |

## Queue after owner research decision (2026-10-23, `19`, `20`)

| priority | item | state |
|---|---|---|
| 1 | Execution-cost measurement (FTMO US500/US100/XAUUSD by session) | protocol to draft; owner collects |
| 2 | S03, one approved run | blocked (`19`): owner chooses R1 runner v1.1 (recommended) or R2 |
| 3 | Unread-data audit (instrument-periods with no registry cell) | next AREE task |
| 4 | Forward-confirmation protocol (>= 2026-10-01) | to preregister |
| — | C3 | archived; revival conditions in `20` §4 |
| — | C4 | deprioritised: seen null in neighbouring form (P904 A1) |
| — | C1, S02 | blocked / out of scope |

## Queue after S03 v1.1 and the feasibility screen (2026-10-23, `22`-`25`)

| priority | item | state |
|---|---|---|
| 1 | FTMO read-only cost measurement (`25`) | owner collects; `ftmo_quotes.py` ready |
| 2 | Unread-data coverage audit | next AREE task |
| 3 | C5 OPEN_DRIFT: P912 frozen cost gate on measured spreads (can only terminate) | after 1 |
| — | S03 / C2 | closed (`22`) |
| — | C3 | archived (`23`) |
| — | C4 | not worth further work (screen) |
| — | C1 | requires better data (PEI-Q1) |

## Queue after the research-pipeline recovery milestone (2026-10-23, `26`-`28`)

| priority | item | state |
|---|---|---|
| 1 | N1 Gotobi USD/JPY mechanism study (exploratory; forward confirmation) | recommended; awaits approval, PEI-Q1 Tokyo-fix confirmation and literature magnitudes |
| 2 | FTMO read-only pilot, then the 20-week collection | owner collects |
| 3 | N2 gold AM-auction mechanism study | second; mechanism permission only |
| — | N3 FX time-of-day | not worth further work (underpowered) |
| — | N4 08:30 ET releases | requires a calendar source |

## Queue after the N1 design gate (2026-10-23, `29`)

| priority | item | state |
|---|---|---|
| 1 | FTMO read-only pilot (`27`), adding USDJPY Tokyo-morning windows | owner |
| 2 | Re-audit N2 (gold AM auction) power with the corrected contrast method (RE-41) | AREE, next |
| 3 | N1 preconditions: holiday calendar (network or approved package), full-text papers, PEI-Q1 declaration (`30`) | owner |
| — | N1 historical runner | NO-GO until P1-P3; confirmation infeasible within 3 years at central assumptions |

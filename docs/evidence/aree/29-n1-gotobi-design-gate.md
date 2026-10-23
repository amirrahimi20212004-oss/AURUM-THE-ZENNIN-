# AREE N1 Gotobi — Design Gate (owner: DESIGN ONLY)

> **Audit note (2026-10-23, `32` §2, RE-42):** the 5.4-year forward figure in §4 and §6 used inconsistent day counts and the z = 2.80 convention. Corrected under the preregistered convention: central **4.2 years**, range 1.6–18.6. The NO-GO stands.

**Date:** 2026-10-23.
- **No historical outcome was computed.**
- No protected data, no reserve, no PEI-Q1 workspace.
- Governance unchanged (ADR-0067 not relaxed).

**Companions:**
- `30`: the PEI-Q1 declaration request;
- `31`: the preregistration DRAFT;
- `hypotheses_screen.json`: the corrected screen.

**Access limits encountered.** The environment's network policy blocks:
- `www.nber.org`, `business.columbia.edu` and `arxiv.org` (the papers'
  full texts);
- `www8.cao.go.jp` (the Cabinet Office holiday CSV).

So the evidence below comes from **abstracts and search summaries**,
labelled as such. Full texts were **not** read. Trading-product pages,
forums, blogs and code repositories were excluded as sources.

## 1. Mechanism verification

| question | finding | evidence level | source |
|---|---|---|---|
| Tokyo fixing convention and time | Japanese banks set their customer rate (TTM, telegraphic transfer middle) from interbank prices around **09:55 JST**, announced around 10:00. Each bank sets its own; there is no single benchmark like WM/R London | **Partly verified.** The 09:55 timing is in both papers' abstracts and summaries. Bank-by-bank TTM rests on practitioner descriptions | Ito & Yamada (2017), *J. Int. Econ.* 109:214–234, NBER w22820; Bessho, Sugimoto & Suzuki (2023), arXiv 2301.13204 |
| Gotobi definition | dates "divisible by five" (abstract); practitioner usage adds the 30th and month-end | **Partly verified** (abstract: divisible by five). Month-end inclusion is an **assumption**, to confirm from full text (P2) | Bessho et al. abstract |
| Business-day and holiday adjustment | a non-business gotobi date moves to the **preceding** business day | **ASSUMPTION** (practitioner sources only). F3 tests the direction | — |
| Importer vs exporter demand | **importers** pay foreign invoices in USD on gotobi dates and buy USD at TTM, so banks pre-buy. **Exporters'** yen-buying is weaker that day (their foreign counterparties do not use the goto-barai custom). Ito & Yamada: customer orders at the fix are **biased toward buying foreign currency**, predictably | **Verified at abstract/summary level.** Ito & Yamada is peer-reviewed; Bessho et al. is not peer-reviewed | both |
| Direction | USD/JPY **rises into 09:55** on gotobi days relative to other days, and **falls just after 09:55** | **Verified at summary level** (Bessho et al., EBS order book, 2018–2020). Magnitudes **not** obtained | Bessho et al. |
| Timing | **before** the fix (pre-positioning), with a partial **reversal after** | as above | as above |
| Currency specificity | the predictable imbalance is specific to **USD/JPY** | summary level | Ito & Yamada |
| Decay or regime dependence | **regime dependence:** the fixing-price bias was larger **before 2008**, and still present after. No published test of gotobi-drift decay was found. Bessho et al. are motivated by the anomaly's "popularity", so crowding is plausible | Partly verified (abstract). **Decay: UNKNOWN** | Ito & Yamada abstract |

**Exposure note (indirect, through literature).** Ito & Yamada's sample
(1999–2013 per secondary summaries) overlaps N1's 2008–2013. Bessho et
al. publish 2018–2020. Outcome behaviour for these periods is therefore
**publicly reported**. N1's historical test is a **replication**, not a
novel test, whatever PEI-Q1 declares.

## 2. Cross-programme exposure

- **Request:** `30`, sent through the owner. It asks for a declaration
  only: no outcomes, and no entry to PEI-Q1's workspace.
- **Until it arrives:** USD/JPY 2008–2015 independence is **UNKNOWN**;
  registry C12 (SEEN) stands; ADR-0067 is unchanged.

## 3. Data availability (bar presence only)

| item | status |
|---|---|
| USD/JPY 1m 2008–2015 | available; June-week density 4,193–4,200 of 4,200 (00:00–14:00 UTC) |
| EUR/USD 1m (falsifier F2) | available, same density |
| **Japanese holiday calendar** | **NOT AVAILABLE.** The Cabinet Office CSV is network-blocked. No vetted package (`holidays`, `jpholiday`) is installed, and installing one is a dependency change needing owner approval. Without it, gotobi dates and controls cannot be computed correctly. **Blocker P1** |

## 4. Statistical feasibility: the earlier numbers reconstructed, and corrected

**What the previous screen assumed (`28`):**
- 60 events a year, 6.2 years, n = 372;
- per-event SD 10 bp; plausible effect 3 bp; prior SD τ = 2 bp;
- a **one-sample** SE = 10/√372 = 0.52 bp, so MDE = 2.80 × 0.52 =
  **1.45 bp**;
- forward n = (2.80 × 10/3)² = 87 events, ÷ 60 a year = **1.45 years**;
- bits = ½·log₂(1 + τ²/SE²) = **1.99**.

**Three errors (RE-41):**
1. **Wrong test.** The scientific contrast is gotobi **minus non-gotobi**
   days, not gotobi against zero. A test against zero is confounded by
   any general Tokyo-morning drift. The contrast adds the control's
   variance.
2. **Undercounted events.** Exact counts (weekend shift only; holidays
   not yet applied) give **76–78 gotobi days a year** and 183–185 control
   days.
3. **Point values presented as if certain.** Ranges are needed.

**Corrected, contrast design.** SE = σ·√(1/n_g + 1/n_c); MDE = 2.80·SE
(one-sided α 0.025, 80% power). σ is the SD of the 55-minute window
return:
- annual USD/JPY volatility of about 8–12% gives about 50–75 bp a day;
- 55 minutes of a 24-hour day is √(55/1440) ≈ 0.2 of that;
- the Tokyo opening hour runs somewhat above average.

Hence **σ ∈ {8, 12, 16} bp** (assumption, not data).

| partition | n_g / n_c | σ 8 | σ 12 | σ 16 |
|---|---|---|---|---|
| DISCOVERY 2008–11 | 306 / 738 | MDE 1.52 | **MDE 2.29** | MDE 3.05 |
| VALIDATION 2012–15 | 308 / 736 | 1.52 | **2.28** | 3.04 |
| pooled 2008–15 | 614 / 1,474 | 1.08 | **1.61** | 2.15 |

**Power, VALIDATION, at true β = 1 / 2 / 3 bp:**

| σ | β = 1 | β = 2 | β = 3 |
|---|---|---|---|
| 8 | 0.45 | 0.96 | 1.00 |
| 12 | 0.23 | **0.69** | 0.96 |
| 16 | 0.15 | 0.45 | 0.79 |

**Forward years to reach MDE ≤ β** (about 73 gotobi and 188 control days
a year):

| σ \ β | 1 bp | 2 bp | 3 bp |
|---|---|---|---|
| 8 | 9.6 | 2.4 | 1.1 |
| 12 | 21.5 | **5.4** | 2.4 |
| 16 | 38.2 | 9.6 | 4.2 |

**Information gain** (prior μ ~ N(0, τ²)):

| sample | σ 12, τ 1 | σ 12, τ 2 | range across σ 8–16, τ 2 |
|---|---|---|---|
| VALIDATION | 0.65 bits, P(significant) 0.11 | 1.39 bits, 0.23 | 1.05–1.91 bits |
| pooled | 0.99 bits | 1.83 bits | — |

**The decision threshold (fixed now, cost-independent):** β = 2 bp. That
is the centre of the plausible 1–3 bp range; magnitudes are to be
replaced by the papers' own figures under P2, never by Aurum outcomes.

**Revised feasibility** (`hypotheses_screen.json`):
- class **REQUIRES_BETTER_DATA** (the holiday calendar);
- with the calendar, MECHANISM would be granted only narrowly (pooled
  MDE 1.61 ≤ 2);
- **CONFIRMATION is not granted:** forward needs about 5.2 years at the
  central assumptions, beyond the 3-year horizon;
- ECONOMIC is not granted.

The "about 2 bits" and "1.5-year forward" claims in `28` are
**withdrawn**.

## 5. Economic compatibility (not authorised; requirements only)

| layer | requirement | status |
|---|---|---|
| A. Gross relationship | H-N1 (`31`) | design only |
| B. Implementable entry and exit | enter at 09:00:00 JST (00:00 UTC) and exit at 09:55:00 JST on calendar-known dates. Both instants sit in the Tokyo morning, when FTMO FX trades (to be confirmed in the specification) | not verified |
| C. Spread, commission, slippage, latency | **FTMO USD/JPY costs are UNKNOWN.** They are **not** inferred from US500, US100 or gold quotes. The pilot (`27`) needs **USDJPY added**, with windows 23:30–01:30 UTC. Commission per lot and swap come from the account specification. Slippage and latency stay unmeasured without orders | missing |
| D. Prop-firm restrictions | FTMO rules on news, weekends, minimum holding time and the daily-loss limit, for USDJPY | not assessed |

**Arithmetic, not a claim.** A 2 bp gross effect against an unknown
round-trip cost: if the Tokyo-morning spread were 0.5–1.5 bp, the net
would be 0.5–1.5 bp per event. That is below the historical MDE.
**Economic validation would need measured costs and a larger sample than
history provides.**

## 6. Forward-confirmation protocol (design)

| element | rule |
|---|---|
| Registration date | the date the owner approves a frozen N1 preregistration; recorded in the commit |
| Immutable identities | sha256 of the preregistration, the runner, the holiday-calendar file, and the event calendar (all dates listed **before** they occur) |
| Eligible data | Japanese business days **strictly after** the registration date; vendor 1m USD/JPY; the §5 data-quality rule in `31` |
| **Governance prerequisite** | `lse.guard` and guard2 refuse **all** data from 2026-10-01 (FORWARD, C03) for every purpose. Forward reading needs a **new, owner-approved "forward-monitoring" purpose** (an ADR). It is **not** created here |
| Horizon | fixed, from the power table at the frozen σ prior and β = 2 bp: about **5–6 years at σ 12** (2.4 at σ 8). This exceeds the screen's 3-year horizon, so CONFIRMATION is **not feasible** within it at central assumptions |
| Sequential testing | annual looks with a Lan–DeMets **O'Brien–Fleming** α-spending function (overall one-sided α 0.05). Non-binding futility at each look if the conditional power at β = 2 bp falls below 10% |
| Stopping | stop for efficacy only at an O'Brien–Fleming boundary; stop for futility per the rule above; otherwise run to the fixed horizon. No extension, no added looks |
| No retroactive changes | windows, calendar, direction and model are fixed at registration. A changed definition is a **new** registration with a new horizon |

## 7. Engineering cost (if ever approved)

| item | days |
|---|---|
| Holiday calendar: primary-source ingestion, hash pin, tests (after P1) | 0.5–1 |
| Event calendar and windows; tests (weekend and holiday shifts, month-end, duplicates) | 0.5 |
| Guarded loader (`lse.guard` + guard2), data-quality rule, availability audit, clock check | 0.5–1 |
| HAC regression and bootstrap (reuse `s02_core.ols_hac`); falsifiers F1–F5; Holm for secondaries | 1 |
| Poison-the-future and calendar-leak tests; synthetic power check | 1 |
| Freeze, audit and review documents | 0.5–1 |
| **Total** | **4–5.5 days** (plus the forward-monitoring ADR if confirmation is pursued) |

## 8. Recommendation: **NO-GO** for building the historical exploratory runner now

1. **Hard blockers:**
   - **P1:** no primary-source Japanese holiday calendar (network policy
     / unapproved dependency).
   - **P2:** the primary papers can't be read in full, so the
     definitions (month-end, holiday rule) and the priors can't be
     verified.
   - **P3:** PEI-Q1's declaration is outstanding.
2. **It fails the confirmation-feasibility criterion at central
   assumptions.**
   - Forward confirmation needs about 5.4 years (σ 12, β 2 bp).
   - Historical 2008–2015 can be **exploratory only** (C12, plus
     published-literature overlap).
   - So even a positive historical result could not be confirmed within
     the screen's horizon.
3. **The information value is modest:**
   - 0.65–1.4 bits from VALIDATION;
   - P(significant primary) 0.11–0.23 under sceptical priors;
   - about 5 days of effort.
4. **N1 is not reshaped to pass** (owner rule): no wider window, no
   larger effect assumption, no extra pairs.

**What would change the recommendation:**
- P1 to P3 resolved;
- **and** the papers' verified magnitudes put β ≥ 3 bp (forward about
  2.4 years at σ 12);
- **or** PEI-Q1 declares no exposure **and** an ADR opens a
  confirmatory 2012–2015 partition.

**Return to the queue** (`24`, `28`, owner rule):

| step | item | who |
|---|---|---|
| 1 | FTMO pilot (`27`), **adding USDJPY** with Tokyo-morning windows | owner |
| 2 | **Re-audit N2** (gold AM auction) with the corrected contrast method **before** any further design. Its `28` power figures used the same one-sample shortcut (RE-41) | AREE |
| 3 | Send `30` to PEI-Q1; request network access to the four hosts (or approval to install a pinned holiday package) so P1 and P2 can close | owner |

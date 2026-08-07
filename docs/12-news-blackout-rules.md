# /docs/12-news-blackout-rules.md

# Project Aurum — News Blackout Rules

| Field | Value |
|---|---|
| Document ID | DOC-12 |
| Status | APPROVED-DRAFT — **B-10 partially resolved** (see §10: taxonomy, tiers, windows, and the availability contract are decided and enforced; no calendar vendor is credentialed, so nothing here has been verified against a live feed) |
| Version | 0.1.0 |
| Resolves | B-10 (partially — see §10 for exactly what remains) |
| Written | Milestone 69, Phase 1 |
| Scope discipline | This document decides *which events matter, how severe they are, how wide their blackout windows are, and what happens when no calendar exists*. It does **not** restate `docs/03` §3's ownership (`intelligence` owns "economic-calendar ingest, blackout predicate") or `docs/09`'s risk-rule architecture. It deliberately does not select a vendor contract — §4 makes a **recommendation**, not a procurement decision. |

Conventions: P-xx (DOC-02), B-xx (DOC-01 §7), RSK-xx (DOC-09), NB-xx (this document's own parameter register, §6).

---

## 1. Purpose and Honesty Statement

`intelligence.news` has existed since Milestone 5 as a mechanical interface — `NewsEvent`, `NewsContext`, `evaluate_news_context` — with no calendar behind it. B-10 has stayed open because the missing piece was never code; it was **a decision about which real-world events warrant standing aside, and for how long**, plus a vendor to source them from.

This document makes the decision half. It cannot make the vendor half real: no calendar credential exists in this environment, exactly as `docs/06` §5 could not verify London Strategic Edge without one. Every vendor fact in §3 is separated into **confirmed from public documentation** and **not verifiable without credentials**, and nothing in the second column is presented as though it were in the first.

**The single most consequential thing in this document is §7**, and it is not a threshold. Before Milestone 69, "no calendar vendor is configured" and "a calendar was consulted and the window is clear" both produced `in_blackout=False`. The distinction existed in prose and nowhere in the type system, so no consumer could act on it. §7 makes them different values and makes the absence fail closed.

## 2. Scope

**Decided here**: event taxonomy (§5), severity tiers (§6.1), blackout window defaults (§6.2), the availability contract (§7), and pipeline integration (§8).

**Explicitly not decided here**:
- **A vendor contract.** §4 recommends one and states why; signing, paying, and verifying is Phase 2.
- **Unscheduled events.** A calendar contains scheduled releases. Geopolitical shocks, central-bank emergency actions, and exchange halts are *by construction* absent from it. Aurum must not be described as "news-aware" in a way that implies coverage of these — see §9.
- **Sentiment or news *interpretation*.** This document governs standing aside around scheduled events. Nothing here reads a headline, scores it, or lets an LLM near an eligibility decision (P-04/NG-06; `intelligence.news`'s own module docstring).

## 3. Calendar Vendor Evaluation

Evaluated the same way `docs/06`/`docs/28` evaluated market-data vendors: live public research, confirmed and unconfirmed facts kept strictly apart, no fabricated endpoints, schemas, or pricing.

| Vendor | Confirmed from public docs | Not verifiable without credentials | Architecture fit |
|---|---|---|---|
| **Trading Economics** | Documented field set: `CalendarId`, `Date`, `Country`, `Category`, `Event`, `Actual`, `Previous`, `Forecast`, `TEForecast`, **`Importance`**, **`LastUpdate`**, **`Revised`**, `Currency`, `Ticker`, `Symbol`. `Importance = (1-Low, 2-Medium, 3-High)`. `Date` is ISO-8601. Auth is an API key as a query parameter (`?c={key}`). Plans: free trial (limited data points/requests), Standard ~$149/mo billed yearly, Professional ~$299/mo, Enterprise custom | **Timezone semantics of `Date` are not stated in the docs** — critical for Aurum and must be confirmed first (§10). Whether the trial tier includes calendar access at usable volume. Redistribution terms | **Best.** `Importance` 1/2/3 maps one-to-one onto Aurum's existing `EventSeverity` (`low`/`medium`/`high`) with no invented mapping. `LastUpdate`/`Revised` are exactly the fields §9.2's point-in-time problem needs |
| **FXStreet** | Economic Calendar API exists; events curated by FXStreet editors; models "Events" (recurring indicators) vs "Event Occurrences" carrying `actual`, `consensus`; OAuth2 v2 authentication; webhooks available instead of polling | No public pricing. Response field names, any impact/volatility rating, and timezone semantics are not on the documentation index page | Good — forex/metals editorial focus suits XAU/USD. OAuth2 is heavier than a query-param key for a headless service, and the absence of public pricing is a procurement unknown |
| **Finnhub** | Publishes an economic-calendar endpoint. **Already evaluated in `docs/28`** as a market-data candidate | Documentation pages are JavaScript-rendered and could not be read; tier access, field names, and whether the calendar is premium-gated are all unconfirmed. Search results suggest some endpoints are premium-locked | Interesting for a reason unrelated to the data: it would mean **one vendor relationship and one credential** across market data and calendar. Not recommended ahead of Trading Economics while its calendar tier is unconfirmed |
| **Forex Factory / MQL5 / RapidAPI aggregators / OHLC.dev** | Widely used retail calendars; several free or near-free tiers exist | Licensing for programmatic use, redistribution rights, uptime commitments, and provenance of the underlying data are unclear across all of them | Not recommended. Aurum's problem is not finding *a* calendar — it is having one whose provenance and revision history can be defended in a research record |

## 4. Recommendation

**Trading Economics as primary**, for three reasons that are about architecture rather than marketing:

1. **Its severity scale already matches Aurum's.** `Importance` 1/2/3 maps directly onto `EventSeverity` `low`/`medium`/`high`. No invented mapping means no place for a silent judgement call to hide.
2. **It exposes `LastUpdate` and `Revised`.** §9.2 explains why a calendar without revision metadata makes point-in-time-correct backtesting impossible. Most retail calendars do not expose this.
3. **Its auth model is a query-param key**, matching the shape `marketdata.adapters` already handles (`LondonStrategicEdgeConfig(api_key=...)`), so the eventual adapter mirrors an existing pattern rather than introducing OAuth2 token lifecycle management into a headless service.

**FXStreet is the recommended failover candidate** if Trading Economics' timezone semantics (§10 step 2) turn out to be unusable, on editorial-quality grounds for metals.

This is a **research recommendation for prioritising Phase 2 effort**, not an activation decision, and it authorises skipping none of §10's acceptance steps.

## 5. Event Taxonomy

Scoped to **XAU/USD**, PD-01's only v1 instrument. Spot gold is driven predominantly by US real-rate expectations and dollar strength, so the taxonomy is deliberately US-macro-weighted rather than a generic global calendar. Extending to a second instrument requires extending this table, not reinterpreting it.

| Event class | Examples | Default tier (§6.1) | Why it is in scope for gold |
|---|---|---|---|
| `monetary_policy_decision` | FOMC rate decision and statement, ECB/BoE decisions | `high` | Direct repricing of real rates, the dominant driver of non-yielding-asset valuation |
| `monetary_policy_communication` | FOMC minutes, Chair press conference, scheduled testimony | `high` | Historically moves gold as much as the decision itself |
| `inflation_release` | US CPI, US PCE, PPI | `high` | The primary input to real-rate expectations |
| `employment_release` | US Non-Farm Payrolls, unemployment rate, jobless claims | `high` for NFP, `medium` for claims | NFP is a scheduled, high-variance dollar event |
| `growth_release` | US GDP (advance/second/third), retail sales, ISM | `medium` | Moves the dollar, second-order for gold |
| `sentiment_survey` | Consumer confidence, Michigan sentiment | `low` | Rarely a standalone gold driver |
| `other_scheduled` | Anything the vendor supplies that maps to none of the above | `low` | A catch-all so an unmapped event is never silently dropped — it is tiered conservatively low and disclosed, never discarded |

**`other_scheduled` exists on purpose.** A vendor will publish event categories this table does not anticipate. The failure mode to avoid is silently ignoring them; they are retained, classed, and given the lowest window rather than being filtered out.

## 6. Severity Tiers and Blackout Windows

### 6.1 Tiers

Three tiers, matching `intelligence.news.EventSeverity` exactly (`low`/`medium`/`high`) and Trading Economics' `Importance` 1/2/3. No fourth tier is introduced: the existing type is adequate and widening it would invalidate every persisted `NewsContext` shape for no decided benefit.

### 6.2 Blackout window register

Every value below is **`[RESEARCH DEFAULT — UNVALIDATED]`**, in the identical sense `docs/10` §4 uses the label: a stated, defensible starting point, not an empirically derived one. §9.1 states plainly why none of them can currently be validated.

| ID | Parameter | Default | Basis |
|---|---|---|---|
| NB-01 | `blackout_before` for `high` | 30 minutes | Positioning and spread-widening ahead of a scheduled high-impact release are widely observed; 30 minutes is a conventional retail-desk convention, adopted as a starting point, not measured on Aurum's own data |
| NB-02 | `blackout_after` for `high` | 60 minutes | Post-release price discovery on high-impact events typically exceeds the pre-event window; the asymmetry (60 > 30) reflects that reversals and spread normalisation take longer than anticipation |
| NB-03 | `blackout_before` for `medium` | 15 minutes | Half the `high` window, a deliberate proportional convention rather than an independent measurement |
| NB-04 | `blackout_after` for `medium` | 30 minutes | As NB-02, proportionally |
| NB-05 | `blackout_before` for `low` | 0 minutes | A `low` event does not warrant standing aside ahead of time |
| NB-06 | `blackout_after` for `low` | 15 minutes | A short post-release window only, acknowledging that even minor releases can produce a brief spread widening |

**The asymmetry (after > before) is the one genuinely load-bearing design choice here**, and it is deliberate: the pre-event risk is *anticipatory* (widening spreads, thinning book) while the post-event risk is *realised* (gap, reversal, re-quote). Treating them symmetrically would understate the second.

**Per-event windows, not a global constant.** `NewsEvent` already carries its own `blackout_before`/`blackout_after`, which this register populates by tier. A future event class needing a bespoke window sets it on the event, without amending §6.2.

## 7. Calendar Availability — "Unavailable" Is Not "Clear"

### 7.1 The distinction

Two facts that were previously indistinguishable are now different values of `NewsContext.calendar_status`:

| `calendar_status` | Meaning | How produced |
|---|---|---|
| `"available"` | A calendar **was** consulted. `in_blackout` is then a real claim in either direction | `evaluate_news_context(calendar=<events>)`, including `calendar=EMPTY_CALENDAR` for a genuinely empty window |
| `"unavailable"` | **No calendar was consulted at all** — no vendor configured, or a fetch failed. Makes no claim about scheduled news in either direction | `evaluate_news_context(calendar=None)` — the current production state and the default |

`NewsContext.__post_init__` enforces that `calendar_status="unavailable"` can never coexist with `in_blackout=True`: an unconsulted calendar cannot assert a blackout any more than it can assert clearance.

**`EMPTY_CALENDAR` is no longer the production default.** It now means what its name says — a calendar that was consulted and contained nothing. Passing it when nothing was consulted would fabricate precisely the "verified clear" claim this section exists to prevent.

### 7.2 The fail-closed predicate

`NewsContext.blocks_news_dependent_strategy` is the single predicate `pipeline` consumers gate on:

```
blocks_news_dependent_strategy = in_blackout or calendar_status == "unavailable"
```

A strategy that declares `required_news_context` may not trade during a known blackout **or** while the calendar is unavailable, because in the second case Aurum cannot demonstrate the window is clear. **"We did not look" is never grounds to proceed** (P-08, fail-closed).

The two causes get **distinct reason codes** — `NEWS_BLACKOUT_ACTIVE` and `NEWS_CALENDAR_UNAVAILABLE` — rather than one merged code. They call for different operator responses ("wait for the window to pass" versus "configure a vendor"), and collapsing them would destroy that signal in the audit trail.

### 7.3 Blast radius today: none

All four registered strategies declare `required_news_context=[]` (`pipeline.strategy_bootstrap`), so no strategy is gated on news context today and this change alters no current decision. It is correct-by-construction for the first strategy that declares a dependency, rather than a behaviour change applied retroactively.

## 8. Integration

Enforced at the two existing gates that already consulted `news_context`, using the current abstraction rather than a new one:

- **`pipeline.eligibility.evaluate_eligibility`** — a strategy declaring `required_news_context` is ineligible when `blocks_news_dependent_strategy`, with the §7.2 reason code.
- **`pipeline.validation.validate_candidate`** — the identical check on the candidate path, so a candidate produced before a blackout opened cannot be validated inside one.

**No new Risk Engine veto code was added.** The blackout predicate belongs at the eligibility/validation layer where `required_news_context` is declared and where it has always been evaluated; `risk` has no access to a strategy's news-context declaration, and routing it there would duplicate a working gate and put the determination in a module that cannot see its input. `docs/09`'s veto set is unchanged.

## 9. Limitations

### 9.1 The windows cannot currently be validated

NB-01 through NB-06 are conventions, not measurements, and Aurum cannot presently upgrade them. Per `docs/10` §12.4.1, the real market-data corpus is **~14 days** — enough to contain a handful of scheduled releases, nowhere near enough to characterise the distribution of post-release behaviour across regimes. Validating a blackout window requires observing many instances of the same event class across differing volatility conditions.

Restating §12.4.1's rule in this document's terms: **absence of an event class from the evidence window is not evidence about that event class**, and no NB-xx value may be tightened or widened on evidence that never contained the conditions it governs.

### 9.2 Economic calendars are revised, and naive use is look-ahead

This is the subtlest issue in the document and the reason §4 weights `LastUpdate`/`Revised` so heavily.

A calendar entry is not immutable. Scheduled times move, importance ratings are re-rated, and `Actual`/`Previous` values are revised after publication. **A backtest that asks "was 2026-07-03 14:30 inside a blackout?" using a calendar fetched today is using knowledge that did not exist at that instant** — a look-ahead leak through the calendar rather than through prices, and one that no amount of `MarketView` time-bounding catches, because the calendar is not read through `MarketView`.

Aurum's existing look-ahead defences do not cover this, and Phase 2's ingest must be point-in-time-correct: store what the calendar said *as at* each evaluation instant, not merely what it says now. This lands on the same architectural gap already tracked from research evidence — the read path having no as-of bound on revised data (`docs/04` §6.1). No implementation is attempted here; the requirement is stated so Phase 2 cannot quietly skip it.

### 9.3 Unscheduled events are structurally out of scope

A calendar covers scheduled releases only. Geopolitical escalation, emergency central-bank action, exchange halts, and flash events are absent by construction. Gold is *especially* exposed to the first of these. Aurum must not be described as protected from news generally; it is protected from a specific, enumerated, scheduled subset.

### 9.4 Nothing is verified against a live feed

No credential exists. Every §3 fact is from public documentation; §4's recommendation rests on documented field sets and pricing pages, not on a response Aurum has ever received. Trading Economics' timezone semantics — the single most operationally dangerous unknown, since a UTC misinterpretation would silently shift every window — are explicitly unconfirmed.

## 10. B-10 Resolution Status

**Partially resolved — decided and enforced, not verified.**

- **RESOLVED**: the event taxonomy (§5), severity tiers (§6.1), blackout window defaults (§6.2), the availability contract (§7), and pipeline enforcement (§8) all exist, are decided, and are tested against representative fixtures.
- **NOT RESOLVED**: no calendar vendor is credentialed, no live feed has been consulted, no ingest adapter exists, and the point-in-time requirement (§9.2) is stated but unimplemented. The NB-xx windows remain research defaults.

### Acceptance steps to fully resolve B-10 (Phase 2 — explicit, actionable, none require guessing)

1. Obtain a Trading Economics credential (trial tier is sufficient for steps 2–4).
2. **Confirm the timezone semantics of the `Date` field against a known event** — e.g. a specific FOMC decision whose UTC instant is independently known. This is step 2 because every window in §6.2 is wrong if it is wrong.
3. Confirm the calendar endpoint is reachable at the obtained tier, and record real request/response samples the same way ADR-0024 recorded LSE's.
4. Confirm `Importance` genuinely emits only 1/2/3 in practice, and that §5's event classes can be derived from `Category`/`Event` without a judgement call that belongs in this document instead.
5. Build the ingest adapter behind the existing `intelligence.news` interface, supplying a real `Sequence[NewsEvent]` so `calendar_status` becomes `"available"` in production.
6. Implement point-in-time storage per §9.2 — the calendar as-at each evaluation instant, not as-at fetch time.
7. Only then may a strategy declare `required_news_context` and be gated on real data.

## 11. Acceptance Criteria for This Document

- [x] AC-12-1: Event classes are enumerated with a stated reason for inclusion, scoped to PD-01's instrument, with a disclosed catch-all rather than silent omission (§5).
- [x] AC-12-2: Every blackout window carries an explicit `[RESEARCH DEFAULT — UNVALIDATED]` label and a stated basis; none is presented as measured (§6.2).
- [x] AC-12-3: "Calendar unavailable" is a distinct, type-level state from "calendar clear", cannot assert a blackout, and fails closed for news-dependent strategies with its own reason code (§7).
- [x] AC-12-4: The blackout policy is enforced through the existing `intelligence.news` abstraction at the existing eligibility/validation gates; no parallel mechanism and no new Risk Engine veto were introduced (§8).
- [x] AC-12-5: Vendor facts are separated into confirmed and unverifiable-without-credentials, and the recommendation is explicitly a research recommendation rather than a procurement decision (§3, §4).
- [x] AC-12-6: The point-in-time/look-ahead exposure of revised calendar data is disclosed as a Phase 2 requirement rather than left to be discovered during implementation (§9.2).
- [x] AC-12-7: B-10's status is stated precisely — decided and enforced, not verified — with actionable Phase 2 steps (§10).

---
*End of DOC-12.*

# AREE — Research Allocation Gate (N1 estimands and power audit; N2 audit; new mechanisms; allocation)

**Date:** 2026-10-23. **Owner gate:** RESEARCH ALLOCATION GATE, items A–G.

**What was done:**
- one bounded evidence-recovery attempt;
- design and statistics only, using declared assumptions and the civil
  calendar.

**What was not done:**
- **no price, return or outcome was read or computed;**
- no historical runner;
- no reserve touched;
- no PEI-Q1 workspace or branch accessed;
- no guard, registry, production or dependency change;
- no network setting changed.

**Companions:**
- `power_design_audit.py` → `power_design_audit.json` (every number below);
- `33-forward-observation-protocol-PROPOSAL.md` (item G);
- tests in `test_aree_power_design_audit.py`.

Every σ, effect and cost is an **assumption** fixed before any outcome. None
is an estimate from Aurum data.

---

## 1. Item A — N1 estimands, separated

Two estimands were previously used as if they were one: the *mechanism
contrast* and the *trade*. They are different quantities with different
power.

| # | estimand | definition (09:00→09:55 JST USD/JPY window, bp) | what it answers | testable as |
|---|---|---|---|---|
| E1 | μ_G | mean window return on gotobi business days | level on gotobi days | one-sample |
| E2 | μ_C | mean window return on other business days | general Tokyo-morning drift (a **nuisance** for the mechanism) | one-sample |
| E3 | **Δ = μ_G − μ_C** | gotobi minus control | **the mechanism** (H-N1 in `31`); robust to any general morning drift | two-sample contrast |
| E4 | gross directional trade | long 09:00→09:55 on gotobi days only, so expectancy = **μ_G**, not Δ | whether the trade earns gross | one-sample on gotobi days |
| E5 | net executable | μ_G − c (round-trip spread, commission, slippage; c **unknown** for FTMO USD/JPY) | whether the trade earns net | one-sample against c |

**Two facts follow.**
1. **The contrast is not a trade.** "Long on gotobi days, short on control
   days" is a portfolio of trades on different days. Its expectancy is
   μ_G − μ_C only if one also trades every control day, paying costs twice.
   The single-leg trade earns μ_G = μ_C + Δ. **A positive Δ with a negative
   μ_C can be a losing trade.**
2. **μ_C is unknown and was never declared.** E4 and E5 depend on it, and
   E3 does not. This is why the mechanism is the contrast and why the trade
   grid below is shown for μ_C ∈ {−1, 0, +1} bp.

**Power, stated separately** (one-sided α 0.05, 80%; σ 12; holidays central;
forward years):

| | Δ or edge = 1 bp | 2 bp | 3 bp |
|---|---|---|---|
| E3 mechanism contrast (Δ) | 16.9 | **4.2** | 1.9 |
| E4 gross trade, μ_C = 0 (μ_G = Δ) | 11.6 | 2.9 | 1.3 |
| E5 net, μ_C = 0, c = 0.5 bp | 46.4 | **5.2** | 1.9 |
| E5 net, μ_C = 0, c = 1.0 bp | never | 11.6 | 2.9 |
| E5 net, μ_C = −1, c = 0.5 bp | never | 46.4 | 5.2 |

**Why the gross trade looks easier than the contrast:** E4 assumes μ_C = 0
and has no control-group variance. That assumption is exactly what the
contrast exists to avoid. **The trade is not easier; it is a stronger
assumption.**

---

## 2. Item B — audit of the power model behind "5.4 years"

### 2.1 Reconstruction

**Formula (doc 29 §4):** T = (z/β)² · σ² · (1/g + 1/c), where g and c are
gotobi and control days a year.

**Inputs used in doc 29:**
- z = 2.8016 (one-sided α 0.025, 80% power);
- σ = 12 bp, β = 2 bp;
- **g = 73, c = 188.**

**Result:** T = 1.962 · 144 · (0.01370 + 0.00532) = **5.37 years.**
Reproduced to two decimals (test `test_doc29_figure_reproduced`).

### 2.2 Defects found (RE-42)

| defect | detail | effect on T |
|---|---|---|
| **D1 inconsistent counts** | 73/188 sums to all 261 weekdays, but the exact calendar split (definition B, weekend shift only) is **76.75 / 184.25**. The screen (`hypotheses_screen.json`, 5.2 years) used 77/184. Two figures in one document disagreed | 5.37 → 5.22 |
| **D2 holidays not applied** | both counts ignore Japanese bank holidays. Each weekday holiday removes about one control day (a holiday on a control date removes it; a holiday on a gotobi date shifts the gotobi onto a control date). Declared range: **13–17 weekday holidays a year** (not a calendar; no primary source read). Controls fall to about **169** | 5.22 → 5.35 at z 2.80 |
| **D3 test convention** | doc 29 used z = 2.80 (one-sided 0.025, the screen's Holm first step). The prereg (`31` §4) declares **one-sided α 0.05** (z sum 2.486). Neither is wrong, but the document must state one. Under the preregistered convention, **T = 4.2 years** | 5.35 → **4.22** |
| D4 point values | a single T was reported as if σ, β and the counts were known. They are not; ranges follow | — |

### 2.3 Every factor the owner listed

| factor | treatment in the audit | effect on T at the central case (4.22 y) |
|---|---|---|
| Counts: definition A (no month-end) | 71 / 190 → 175 | 4.41 |
| Counts: definition C (30th replaced by month-end) | 72 / 189 → 174 | 4.37 |
| Counts: definition B (prereg) | 76.75 / 184.25 → 169 | 4.22 (central) |
| Holidays 13 / 17 a year | controls 171 / 167 | 4.20 / 4.23 (negligible) |
| n_eff / design effect | one event per day, so m* = 1; clustering enters only through serial correlation (next row) and year-level regimes (τ) | — |
| **Serial correlation** | the gotobi indicator itself is strongly autocorrelated over weekdays (ACF lag 1 −0.32, lag 2 −0.41, lag 3 +0.34; calendar only). Slope VIF = 1 + 2Σρ_ε^k·ρ_G(k) for AR(1) errors | ρ_ε +0.2: VIF 0.84 → 3.55; ρ_ε −0.1: VIF 1.06 → 4.45 |
| Variance (σ) | σ ∈ {8, 12, 16} bp from 8–12% annual vol scaled to 55 minutes | σ 8: **1.87**; σ 16: **7.49** |
| Heteroskedasticity (σ_G ≠ σ_C) | ratio r = σ_G/σ_C ∈ {1, 1.25} (gotobi flow could raise volatility) | r 1.25: 5.85 |
| Heavy tails | they do not change the asymptotic SE given σ. With n ≈ 1,000 the relative SE of σ̂ is √((κ−1)/4n), a few percent even at kurtosis 10. **They matter through the level of σ** (jump days dominate) and through finite-sample HAC size. A tail rule (for example exclusion of pre-listed intervention dates, or winsorisation) **must be fixed in the prereg before data**; it is not chosen here | inside the σ range |
| Control-group uncertainty | the contrast's variance includes 1/c; with c → ∞ it would collapse to the one-sample case (test). The contrast inflates the SE by √(1 + g/c) ≈ 1.20 | included in every row |
| **Regime dependence** (across-year SD of the true Δ, τ_y) | Ito & Yamada report the fixing bias larger before 2008 (abstract level). If Δ varies by year, the estimand is the across-year mean and its variance gains τ_y²/T, **which does not shrink with more events per year** | τ 0.5: 4.60; τ 1.0: **5.76** |
| Multiple testing | primary is a single test; secondaries are Holm within their own family. If the programme treats N1, N2 and M1 as one family (Bonferroni k = 3) | 6.01 |
| One-sided vs two-sided | two-sided 0.05 equals one-sided 0.025 (z sum 2.80) | 5.35 |
| **Sequential monitoring** | Lan–DeMets O'Brien–Fleming, annual looks, one-sided 0.05, computed by numerical integration (not a table). Max-information inflation: 3 looks 1.020, 5 looks 1.035, 6 looks 1.040, 8 looks 1.046. Two-look boundaries 2.54 / 1.66 match published values (test) | 6 looks: 4.38 |
| Economic thresholds | affect E5 only, never the mechanism (§1) | see §1 |

### 2.4 The defensible range

| case | assumptions | forward years to MDE ≤ 2 bp |
|---|---|---|
| favourable | σ 8, ρ_ε +0.2, 13 holidays, τ 0, one-sided 0.05, fixed sample | **1.6** |
| central | σ 12, r 1, τ 0, 15 holidays, one-sided 0.05, fixed | **4.2** (4.4 with O'Brien–Fleming, 6 looks) |
| doc 29 convention | central at z 2.80 | 5.35 |
| adverse | σ 16, r 1.25, ρ_ε −0.1, 17 holidays, τ 1, Bonferroni k = 3, O'Brien–Fleming | **18.6** |

At β = 1 bp the central case is 16.9 years; at β = 3 bp, 1.9 years.

**Conclusion of B.** The 5.4-year figure was a point value with
inconsistent counts and an undeclared convention. Corrected under the
preregistered convention, the central value is **4.2–4.4 years**, inside
a plausible range of **1.6–18.6 years**.
- **σ and β dominate:** σ 8–16 gives 1.9–7.5 years; β 3–1 gives 1.9–16.9 years.
- Counts, holidays and the month-end definition barely matter (±5%).
- Year-level regime variation is the most underrated term (+37% at τ 1).

N1 **still fails** the screen's 3-year forward horizon at central
assumptions. It passes only if σ ≤ about 10 bp or β ≥ about 2.4 bp, and
neither can be checked without the papers (P2) or data.

**Historical VALIDATION 2012–2015, for reference** (exploratory only, C12):

| σ | MDE (one-sided 0.05) | power at Δ = 2 | power at Δ = 2 with τ_y 1 |
|---|---|---|---|
| 8 | 1.37 | 0.98 | 0.85 |
| 12 | 2.05 | 0.78 | 0.67 |
| 16 | 2.74 | 0.57 | 0.50 |

---

## 3. Item C — evidence recovery (fixed budget; spent)

**Budget:** 10 host probes and 3 web searches, fixed before starting.

**Hosts tried, by plain HTTPS through the session proxy, no setting
changed:**
- ideas.repec.org, doi.org, sciencedirect.com, ssrn.com, export.arxiv.org,
  api.semanticscholar.org;
- elaws.e-gov.go.jp, laws.e-gov.go.jp, boj.or.jp, jpx.co.jp;
- plus, in the previous gate: nber.org, business.columbia.edu, arxiv.org,
  www8.cao.go.jp.

**Every one was refused** with `CONNECT tunnel failed, response 403` by the
environment's network policy. No workaround was attempted (no mirrors, no
third-party copies, no code repositories).

**The three searches returned search-engine summaries only.** No full text
or primary page was read.

| # | claim | status | basis |
|---|---|---|---|
| L1 | the Tokyo fixing (TTM) is set around 09:55 JST | **verified at abstract level** | both papers' abstracts (summaries) |
| L2 | "calendar effects also matter for determination of the fixing rate and the price fluctuation around fixing time" | **verified at abstract level** (quoted from a search summary of Ito & Yamada 2017) | search summary |
| L3 | the fixing bias was larger before 2008 and still present afterwards | abstract level (previous gate) | search summary |
| L4 | gotobi = dates "divisible by five" | abstract level (Bessho, Sugimoto & Suzuki 2023) | search summary |
| L5 | the **month-end** is a gotobi date | **UNVERIFIED** (practitioner usage only) | — |
| L6 | a non-business gotobi date moves to the **preceding** business day | **UNVERIFIED** | — |
| L7 | Ito & Yamada's sample is 1999–2013 | **UNVERIFIED** (secondary summary) | — |
| L8 | Bessho et al. use EBS order-book data, 2018–2020; USD/JPY rises into 09:55 on gotobi days and falls after | summary level; **not peer-reviewed**; direction verified at summary level, **magnitudes not obtained** | search summary |
| L9 | any published **magnitude** (bp) of the gotobi effect | **UNVERIFIED.** The 1–3 bp range in `29`/`31` is an assumption, not a literature value | — |
| L10 | published decay or crowding tests | **UNVERIFIED** (none found) | — |
| H1 | Japanese bank holidays = Sundays, national holidays, 31 Dec–3 Jan and Saturdays (Banking Act Enforcement Order, Art. 5) | **summary level** (an FSA document via a search summary; the law text was not opened) | search summary |
| H2 | national holidays are defined by the Act on National Holidays (Act No. 178 of 1948), with substitute-holiday and "citizens' holiday" rules (Art. 3) | **secondary only** (encyclopaedia summary) | search summary |
| H3 | the per-year list of holidays, including one-off moves by special legislation (e.g. 2019, 2020, 2021) | **UNVERIFIED.** A rule-based reconstruction **cannot** replace the Cabinet Office list, because of the one-off laws | — |
| H4 | BOJ closing days = weekends, national and substitute holidays, 31 Dec–3 Jan | summary level | search summary |
| L11 | Osler (2003, 2005) round-number order clustering in FX (used by M1, §6) | **UNVERIFIED** (citation from prior knowledge; not even an abstract was read this session) | — |
| L12 | Breedon & Ranaldo (2013); Caminschi & Heaney (2014) (N3, N2 context) | **UNVERIFIED** this session | — |

**Not done, by rule:** no detail was invented from an abstract. The prereg
draft's month-end and holiday-shift choices stay labelled as assumptions,
to be confirmed or replaced by the full texts under P2.

**What would close C:** the owner allowing these hosts (or uploading the two
PDFs and the Cabinet Office holiday CSV into the repo), or approving a
pinned holiday package. This is an environment setting the owner controls;
AREE has not changed it.

---

## 4. Item D — historical independence, in four classes

**Classes:**
- **PROSPECTIVE CONFIRMATION**: data that did not exist when the hypothesis,
  definitions and analysis were frozen, and that is inspected only at
  preregistered looks.
- **HISTORICAL EXTERNAL REPLICATION**: past data outside every published
  sample for the hypothesis and never read by Aurum, tested on a frozen
  published definition. **It replicates; it does not confirm prospectively**:
  the period existed when the definitions were chosen, and unpublished
  third-party use cannot be ruled out.
- **HISTORICAL EXPLORATORY**: past data that Aurum has seen, whose exposure
  is unknown, or that lies inside the published discovery samples.
- **CONSUMED**: data whose outcomes for this family have been used, or that
  the programme has spent.

**These labels are descriptive. The guard2 ceiling still governs** (ADR-0067
unchanged). A label above EXPLORATORY can only be proposed through an ADR,
and never self-applied.

| hypothesis | period | Aurum registry | published-sample overlap | class today | best class reachable | what it would take |
|---|---|---|---|---|---|---|
| N1 | 2008–2011 | C12 SEEN (unknown) | inside Ito & Yamada (L7, unverified) | HISTORICAL EXPLORATORY | HISTORICAL EXPLORATORY | — (in a published sample) |
| N1 | 2012–2013 | C12 SEEN | inside Ito & Yamada (L7) | HISTORICAL EXPLORATORY | HISTORICAL EXPLORATORY | — |
| N1 | 2014–2015 | C12 SEEN | none known (I&Y end 2013 unverified; Bessho starts 2018) | HISTORICAL EXPLORATORY | **HISTORICAL EXTERNAL REPLICATION** | PEI-Q1 declares NO on items 1–4 of `30`, **and** L7 verified, **and** an ADR narrowing C12 for USD/JPY. Even then, n_G ≈ 154: MDE 2.9 bp at σ 12, power 0.53 at Δ = 2. **Underpowered** |
| N1 | 2016–2022 | C08 SEEN | 2018–2020 inside Bessho et al. | HISTORICAL EXPLORATORY | HISTORICAL EXPLORATORY | — |
| N1 | 2023-01 → 2026-09 | CONSUMED | — | CONSUMED | CONSUMED | — |
| N1 | after registration | C03 FORWARD (refused today) | none | not yet available | **PROSPECTIVE CONFIRMATION** | frozen prereg plus the forward-monitoring ADR (`33`) |
| N2 | 2009–2015 | C06 RESERVED (C3 R02) | unknown | **not usable** (reserve; ADR-0016 unlock is human-only and not requested) | — | — |
| N2 | 2016–2022 | C05 SEEN | unknown (no literature check for N2 within budget) | HISTORICAL EXPLORATORY | HISTORICAL EXPLORATORY | — |
| N2 | 2023-01 → 2026-09 | CONSUMED | — | CONSUMED | CONSUMED | — |
| N2 | after registration | FORWARD | — | — | PROSPECTIVE CONFIRMATION | as for N1 |
| M1 | FX 2008–2022 | C12 / C08 SEEN | Osler's samples (unverified) predate them | HISTORICAL EXPLORATORY | HISTORICAL EXPLORATORY | — |
| M1 | after registration | FORWARD | — | — | PROSPECTIVE CONFIRMATION | as for N1 |

**A PEI-Q1 "no exposure" declaration does not make a period confirmatory.**
At most it lifts 2014–2015 from exploratory to external replication, via an
ADR, and that partition is too small to decide anything. **Published
studies remove 2008–2013 and 2018–2020 from any independent use, whatever
PEI-Q1 says.**

**Consequence:** for every candidate here, **the only route to confirmation
is prospective.** This makes the forward registration (`33`) the binding
constraint of the whole programme, not any single hypothesis.

---

## 5. Item E — N2 (gold London AM auction), with the corrected method

**Hypothesis as written in `28`, not modified:** "participants pre-position
before the 10:30 London LBMA auction, so a price drift into the auction and
a reversal after it."

**Declared inputs:**
- n = 252 auctions a year;
- 2016–2022 = 7 years, C05 SEEN (exploratory);
- 30-minute window SD σ = 8 bp.

**Structural fact:** every London business day has an auction. UK holidays
close the market itself, so **there are no comparable non-auction days.**
Any control must be within the day: another window on the same day.

| # | estimand | is it defined before entry? | SE / MDE (one-sided 0.05) | comment |
|---|---|---|---|---|
| E-a | mean pre-auction return 10:00–10:30 (absolute) | **no: the hypothesis fixes no sign** | 0.19 / 0.47 bp | **not an estimand as written.** Doc 28's 0.54 bp MDE was this one-sample number; it measures a drift whose direction is undefined, so it supports nothing |
| E-b | auction window minus a same-day control window | sign still undefined; testable only for the variance, \|r\| or r² | 0.27 / 0.67 bp (signed) | a mechanism statement about volatility, not direction; no trade |
| E-c | **post-auction reversal:** slope b of the post-auction return on the pre-auction return | **yes:** the pre-auction return is known when the auction ends | slope SE 0.024, MDE 0.059 | **the only directional estimand.** Gross trade expectancy = \|b\|·E\|pre\| = \|b\|·σ·√(2/π) |
| E-d | reversal at the auction minus reversal at a control hour | yes | slope-difference MDE 0.084 | needed to separate the auction from ordinary short-horizon reversal |
| E-e | net expectancy | — | — | gross E-c minus c; FTMO XAUUSD London-morning cost **unmeasured** (pilot `27`, window london_0300_0800 ET) |

**E-c, at three declared reversal strengths:**

| \|b\| | historical power | forward years (slope) | gross bp | net at c 0.3 / 0.5 / 1.0 / 1.5 | forward years for net > 0 at c 0.5 |
|---|---|---|---|---|---|
| 0.05 | 0.68 | 9.8 | 0.32 | +0.02 / −0.18 / −0.68 / −1.18 | never |
| 0.10 | 0.99 | 2.5 | 0.64 | +0.34 / +0.14 / −0.36 / −0.86 | 82 |
| 0.15 | 1.00 | 1.1 | 0.96 | +0.66 / +0.46 / −0.04 / −0.54 | 7.5 |

**Further corrections:**
1. **Mechanical bias.** Adjacent windows that share the 10:30 price
   inherit bid–ask (or last-price) bounce. That gives cov(pre, post) =
   −s²/4, so a spurious slope of −s²/(4σ²): −0.004, −0.016 and −0.035 for
   spreads of 1, 2 and 3 bp. At 3 bp that is **60% of the slope MDE**. Any
   N2 design must skip a gap after the auction and use mid prices. If the
   vendor price type stays unknown, the bias cannot be bounded.
2. **Entry timing.** The auction ends after a variable number of rounds,
   and the vendor data carry no auction-end timestamp. A fixed post-auction
   entry time would have to be declared from LBMA's published procedure
   (not read; the budget was spent).
3. **Separating the mechanism from ordinary reversal (E-d)** doubles the
   variance.

**N2 verdict:**
- The mechanism (E-c / E-d) is **well powered on exploratory data**, but the
  only data are SEEN (C05). 2009–2015 is reserved and stays so.
- **Economically, N2 is near-hopeless:** gross ≤ 1 bp at any plausible
  reversal, against an unmeasured cost band of 0.3–1.5 bp. A positive net
  needs c ≤ 0.5 bp and |b| ≥ 0.15.
- **Doc 28's MDE of 0.54 bp and "forward about 2.0 years" are withdrawn**
  (RE-43). They referred to E-a, which is not a hypothesis.

---

## 6. Item F — new intraday mechanisms (up to three; two fail the screen)

**Excluded as recycled** (unchanged from `28`, plus this gate's): ORB,
intraday momentum, month-end and fix windows, sweep-and-reject, gotobi,
gold auctions (including the Shanghai benchmark auction, which is N2's
family), FX time-of-day (N3) and US release reversal (N4).

All screened with `feasibility.screen` / `permissions` on declared inputs
(`power_design_audit.json`).

| | **M1 FX round-number order clustering** | M2 FX 17:00 New York rollover dislocation | M3 FX option-expiry pinning (10:00 NY cut) |
|---|---|---|---|
| Economic explanation | stop-loss orders cluster just beyond round levels and take-profit orders at them. Crossing a level can trigger a cascade; touching it from inside meets resting liquidity (Osler 2003/2005; **L11 unverified**) | liquidity providers withdraw at the daily value-date roll, so temporary price impact reverses afterwards (inventory or liquidity premium) | dealers delta-hedging long-gamma positions pin spot near large strikes into the cut |
| Pre-entry observable | price, the level grid, the touch direction (all known at entry) | price dislocation versus pre-roll mid (known at 17:05 ET) | strike open interest (**not available**) |
| Frequency | about 750 a year (3 pairs) | about 150 a year | about 500 a year |
| Costs measurable? | yes (FTMO pilot, normal hours) | yes, but rollover spreads are the widest of the day | yes |
| Data | FX 1m, 2008–2022 (SEEN) | as M1 | **missing** (no option data; a round-number proxy would duplicate M1) |
| Independent route | forward only | forward only | — |
| Screen class | **REQUIRES_COST_MEASUREMENTS** | **ECONOMICALLY_UNSUITABLE** (plausible 1 bp ≤ lowest cost 1 bp) | **REQUIRES_BETTER_DATA** |
| Permissions | MECHANISM ✓, ECONOMIC ✗, CONFIRMATION ✓ (forward) | MECHANISM ✓, ECONOMIC ✗ | none |
| Declared numbers | MDE 0.22 bp; forward 0.34 years; 3.2 bits | MDE 0.41 bp | — |

**Caveats on M1, which looks best and is the least verified:**
- **P-05 applies to designs too.** Its favourable numbers come from a high
  declared frequency and a 1 bp effect that has **no verified source**.
- **The forking-path risk is the highest of any candidate:** the level
  grid, the touch rule, the horizon and cascade-vs-reversal are four free
  choices. Every one must be fixed from the literature before any data, and
  the literature is unreadable here (L11).
- **Partial family overlap with ORB:** the cascade half is a breakout, but
  level-anchored rather than time-anchored. The take-profit-reversal half
  is not.
- **The honest yield of item F is one defensible candidate (M1),
  conditional on literature verification. M2 and M3 are reported as
  screened out, not proposed.**

---

## 7. Ranked allocation

**Principle:** every candidate's only independent route is prospective
(§4). So the forward clock and cost measurement, which are shared
infrastructure, outrank any single hypothesis.

| rank | item | who | AREE effort | why |
|---|---|---|---|---|
| 1 | **FTMO read-only pilot** (`27`), with **USDJPY** (Tokyo morning, 23:30–01:30 UTC) and XAUUSD London-morning windows added | owner (AREE adds the windows: about 0.2 day) | ≈ 0.2 d | unblocks every ECONOMIC permission. Without costs, N1, N2 and M1 cannot reach E5 |
| 2 | **Forward-observation protocol** (`33`): owner decision on the ADR | owner, then AREE | about 1–1.5 d after approval | the binding constraint. Every month unregistered is a month of prospective data lost to **all** candidates |
| 3 | **M1: literature verification only** (Osler's definitions and magnitudes), then a design gate if verifiable | owner (access), AREE | 0.5 d after access | the best declared information per effort day, but unverified. No design before verification |
| 4 | **N2 E-c/E-d: design gate only**, if rank 1 shows XAUUSD London-morning cost ≤ 0.5 bp | AREE | 1 d | the mechanism is powerful but economically marginal. Only a measured cheap cost revives it |
| 5 | **N1: registration only** (§8) | AREE, on approval of rank 2 | about 0.5 d | the cheapest way to keep its option value |
| — | M2 | — | 0 | screened out (economics) |
| — | M3, N4 | — | 0 | data blocked |
| — | N3 | — | 0 | underpowered (`28`) |

---

## 8. Item 7 — does N1 deserve further investment?

**Decision: no further design or evidence-recovery investment, and no
historical runner.** N1 is **PARKED**, with one cheap exception.

**Reasons:**
1. **Confirmation is prospective only** (§4). The central horizon is 4.2–4.4
   years under the preregistered convention (1.6–18.6 across the declared
   range), beyond the 3-year screen.
2. **No historical period can confirm.**
   - 2008–2013 and 2018–2020 are inside published samples.
   - 2014–2015 can at best become an underpowered external replication
     (power 0.53).
   - Everything else is SEEN or CONSUMED.
3. **The trade is weaker than the mechanism.**
   - A net-positive USD/JPY gotobi trade needs μ_C ≥ 0 **and** c ≤ 0.5 bp,
     and still 5+ years at Δ = 2.
   - At c = 1 bp it needs 11.6 years; at μ_C = −1 bp, 46.
4. **The binding facts are not obtainable here:**
   - P1: the holiday list (H3: one-off laws make a rule-based calendar
     unsafe);
   - P2: the magnitudes (L9);
   - both are blocked by the network policy.

**The one exception (about 0.5 day, only if the owner approves `33`):**
include N1 in the forward registration.
- Freeze the definition (B), the window and the test now.
- Pin the official holiday file **before the first look**. A holiday
  calendar is outcome-independent: it is fixed by law, not by prices. So
  pinning it later leaks nothing, provided the definition rule is frozen
  first.
- This starts N1's prospective clock at near-zero cost and preserves the
  option if P2 later shows β ≥ 3 bp (forward about 1.9 years).

**What would reopen active investment:**
- the papers show a published effect of at least 3 bp at a σ at or below
  12 bp;
- **or** the FTMO pilot measures Tokyo-morning USD/JPY round-trip cost of
  0.3 bp or less;
- **and** P1 is resolved.

---

## 9. Methodology ledger entries (`07`)

- **RE-42.**
  - **Error:** the N1 5.4-year figure used counts (73/188) inconsistent
    with the calendar (76.75/184.25), applied no holidays, and used
    z = 2.80 while the prereg declares one-sided α 0.05.
  - **Fix:** this audit; central value 4.2 years; range 1.6–18.6.
  - **Also:** `hypotheses_screen.py` cited "doc 32" for the doc-29
    correction; fixed.
- **RE-43.**
  - **Error:** N2's power (doc 28) was computed for an unsigned pre-auction
    drift, which is not an estimand.
  - **Fix:** the directional estimand is the post-auction reversal slope;
    the doc-28 N2 figures are withdrawn; the bounce bias is quantified.

## 10. Remaining limitations

- **Every magnitude is assumed.** σ and β dominate every horizon (β alone
  moves the central case from 1.9 to 16.9 years). No literature magnitude was verified (L9).
- The holiday count is a **declared range**, not a calendar (H3). It barely
  moves the power, but it **does** decide the event set, so P1 remains a
  hard blocker for any run.
- The AR(1) VIF is a first-order approximation. The HAC estimator's own
  finite-sample bias is not modelled.
- Year-level regime variation (τ_y) is the largest underrated term, and its
  size is unknown.
- The O'Brien–Fleming inflation is computed numerically on a 0.02 grid and
  checked against published two-look boundaries only.
- N2's entry-timing (auction end) and price-type questions are unresolved.
  The bounce bias can be large relative to the slope MDE.
- M1 rests on literature not read this session.
- **The allocation assumes the owner wants prospective confirmation at all.**
  If not, every candidate here is exploratory-only and the ranking reduces
  to rank 1 (costs) alone.

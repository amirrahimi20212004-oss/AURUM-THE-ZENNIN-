# M108 — Information Diffusion Engine

**Date:** 2026-09-16
**Published artifact:** https://claude.ai/artifact/8vAVKPhjMnX82cXa983aBB
**Reproduce:** `apps/core/scripts/research/m108/diffuse.py`
**Raw output:** [`diffusion_result.json`](diffusion_result.json) ·
[`calendar_offset_regimes.json`](calendar_offset_regimes.json) ·
[`feature_evolution.json`](feature_evolution.json) ·
[`options_flow_probe.json`](options_flow_probe.json)

> ## The answer to the question this milestone asks
>
> **Where does information appear first, and how long does it take to reach
> every other market?**
>
> **It does not appear first anywhere. It appears everywhere at once.**
>
> Ten pre-registered instrument pairs spanning rates, FX, equities, credit,
> commodities and crypto were scanned across seventeen wall-clock lags from
> minus one hour to plus one hour. **All ten returned a best lag of exactly
> zero minutes**, with the lagged correlation equal to the contemporaneous
> one to four decimal places. **Zero LEADING relationships.**
>
> The engine was not blind: it recovered GLD against spot gold at r = 0.970,
> SPY against QQQ at r = 0.921, and EUR/USD against USD/JPY at r = −0.479 —
> the correct *negative* sign for two pairs that share the dollar on
> opposite sides. It found the structure and refused to call any of it a
> lead.
>
> What differs between markets is not *when* the information arrives but
> **how long its footprint stays visible.** For US macro releases at 08:30
> Eastern, the excess volatility half-life is:
>
> | | EUR/USD | USD/JPY | XAU/USD | BTC/USD |
> |---|---|---|---|---|
> | **half-life** | **3.25 min** | **4.47 min** | **7.65 min** | **10.63 min** |
> | peak excess (1 min) | 4.06× | 3.68× | 2.03× | 2.11× |
>
> Every one peaks at the shortest horizon measured — one minute — and decays
> to indistinguishable from an ordinary minute within one to four hours.
>
> **Standing:** the lead/lag result is a genuine negative with adequate
> power (floor 0.0025 against a 0.005 bar). The reaction result is **power-
> limited, not evidence-limited**: all four cells sit exactly at their own
> p-floor, and only BTC/USD had enough control days to express a p small
> enough to clear Bonferroni.

---

## 0. What this milestone actually produced

The brief asked for machinery to measure information diffusion. The
machinery exists, is tested, and produced the answer above. But the
milestone's most valuable output is narrower: **four ways this platform was
about to measure diffusion that is not there, each caught by a probe or by
the study's own output, each now impossible to repeat.**

That is not a consolation prize. M104 promoted six artifacts because a
combination function was wrong by a factor of three. M105 measured market
drift and called it economic value. M107 ranked its highest-value dataset
last because of a 404 on a guessed URL. The pattern across four milestones
is that the measurement apparatus, not the market, produces the findings —
and the only defence that has ever worked is building the falsification
into the run.

## 1. Gap analysis against the repo

| Capability | Existed? | Disposition |
|---|---|---|
| Rotation nulls, empirical p | `feature`, `causal_discovery` | **Pattern reused** |
| Normal CDF, Stouffer, Bonferroni, BH | `causal_discovery` | **Reused**, not reimplemented |
| Feature registry, lineage, gates | `feature` (M107) | **Reused**, extended with `lifespan` |
| Paired scoring-rule comparison | `forecast.skill` | **Reused** |
| **Event records with public-time identity** | absent | built |
| **Event-study response curves** | absent | built |
| **Decay / absorption / half-life** | absent | built |
| **Cross-market lead/lag with overlap enforcement** | absent | built |
| **Time-of-day-matched null** | absent | built — and it replaced a wrong one |
| **Feature birth / death / decay** | absent | built |

## 2. Reuse analysis

`diffusion` is a leaf (contract added; **56 kept, 0 broken**) and imports
nothing from `aurum_core`. `governance` takes `family_alpha` as a parameter
rather than computing it, exactly as `feature.governance` does, because
only the caller knows how many tests the scan ran — M105 was caught
deriving a family size from the subset that had already looked promising.

## 3. Architecture

```
  calendar rows ──► release_time_utc ──► InformationEvent
       │              per-regime UTC offset;   content-addressed;
       │              refuses the ambiguous    one minute = one event
       │              span outright
       ▼
  candles ──► relabelled to (time the close occurred, close)
       │
       ├─► reaction ──► ReactionCurve ──► decay ──► DecayProfile
       │      │           7 horizons,                half-life,
       │      │           ONE event sample           absorption,
       │      │                                      signed persistence
       │      └── null: THE SAME CLOCK TIME ON OTHER DAYS,
       │              event-free days only
       │
       ├─► leadlag ──► SynchronisedWindow ──► LeadLagResult
       │      │          genuine overlap          wall-clock lags,
       │      │          or refusal               rotation null
       │      └── requires lagged > contemporaneous
       │
       └─► governance ──► LEADING / COINCIDENT / LAGGING / UNDETERMINED
```

## 4. The four defects this milestone found in its own method

### 4.1 An all-hours null makes every scheduled release significant

**This is the one that mattered most, and the study's own output found it.**

The first null rotated events to arbitrary offsets. Scheduled releases do
not arrive at random moments — US macro data lands at 08:30 Eastern, and
08:30 Eastern is a busy minute whether or not anything is released. A null
that scatters those events across all hours compares a busy minute against
the Asian afternoon, so the null is systematically calmer than the events
it is meant to test.

Measured on a synthetic series whose volatility peaks daily, with events
placed at that peak carrying **zero** information:

| horizon | vs all-hours baseline | vs same clock time on other days |
|---|---|---|
| 15m | **5.12×** | 1.042 |
| 1h | **9.08×** | 0.974 |
| 4h | **9.00×** | 0.990 |
| 1d | **13.56×** | 0.861 |
| 5d | **29.72×** | 1.141 |
| | | curve p = **0.5172** |

The symptom that exposed it was in the real run: 10:00 ET releases showed
significant *pre-event* moves (XAU/USD p = 0.0125, BTC/USD p = 0.0050),
because the hour before a 10:00 ET release contains the 09:30 equity open.
The replacement null shifts events by whole days, so 08:30 is compared
against 08:30, and days carrying an event of their own are excluded —
a release day is not a control for a release day.

**The cost is stated, not hidden.** Day shifts bound the number of null
placements by the days in the window, which bounds the smallest expressible
p, which bounds how large a family the study may test. Section 6 is that
bound in numbers.

### 4.2 The vendor changed its timezone convention mid-archive (KF-015)

Probing one year says the calendar is stamped at a fixed UTC+1 with no
daylight saving. That is true for 2024 and false for 2026. Measured against
US Initial Jobless Claims — 08:30 America/New_York every Thursday by
statute, so its true UTC time is known exactly — across 109 release days:

| span | implied offset | days |
|---|---|---|
| 2024-07-03 → 2025-09-17 | **+1** | 65 |
| 2025-09-18 → 2025-12-03 | ambiguous (both +1 and 0; one day at −2) | — |
| 2025-12-04 → 2026-09-15 | **0**, and correctly tracking US DST | 41 |

**The first run of this milestone assumed a constant offset.** The 08:30 ET
bucket then thinned from 14 events a month to about one, leaving 7 of 208
events in the test split. It looked exactly like missing vendor data; the
vendor data was complete and the correction was wrong.

The ambiguous ten weeks are **excluded**, not guessed. Usefully, that turns
the two regimes into a train/test split separated by a gap — a stronger
design than a 70/30 cut, because the halves are not adjacent and were not
even stamped the same way.

### 4.3 Candle `ts` is the bar's open (KF-016)

SPY's 5-minute bars for a session run 13:30 → 19:55, not 13:35 → 20:00. So
the `close` on the row labelled `T` is the price at `T + interval`, and
reading the row as `(ts, close)` back-dates every price by one bar — a
look-ahead leak at every anchor, which at a one-minute horizon is the whole
measurement.

### 4.4 ETF extended-hours bars exist on 9% of days (KF-018)

SPY carries pre-market bars on **46 of 509 days**. The danger is the
presence, not the absence: of 87 US 08:30 ET releases in the test window,
20 had a live SPY anchor — every one on those 46 days — and only 19 control
placements could be raised against the 20 required, so the cell was
refused. A naive engine would have reported those 20 as a measurement of
all 87.

**Also (KF-017):** `/options/flow` truncates from the *start* of a window
and its archive begins 2026-06-26. M107 read four end-of-window slices as
four days of coverage. The data is dense (≈41 prints/second, full Greeks)
and pageable — it is simply younger than the study that would use it.

## 5. Results

### 5.1 Phase 0 — both timezone regimes confirmed by price behaviour

Candidate offsets applied to the raw vendor stamp, scored by EUR/USD's
5-minute excess. The table's answer wins in both regimes, decisively:

| regime | −1h | 0h | **+1h** | +2h | table | verdict |
|---|---|---|---|---|---|---|
| train (modal stamp 13:30) | 1.076 | 0.645 | **3.249** | 1.004 | +1 | AGREE |
| test (modal stamp 12:30) | 0.651 | **2.017** | 1.182 | 0.953 | 0 | AGREE |

Two independent methods — statutory-release arithmetic and market reaction
— agree per regime. Note the train regime's correct offset scores 1.182 in
the test regime: that is the first run's bug, quantified.

### 5.2 Cross-market lead/lag — the headline

Ten pre-registered pairs, 17 wall-clock lags, 400 rotations, out of sample.

| leader | follower | lag | r at lag | r at 0 | n shared | status |
|---|---|---|---|---|---|---|
| GLD | XAU/USD | 0 | +0.9697 | +0.9697 | 70,102 | COINCIDENT |
| SPY | QQQ | 0 | +0.9212 | +0.9212 | 75,202 | COINCIDENT |
| HYG | SPY | 0 | +0.5258 | +0.5258 | 55,189 | COINCIDENT |
| SPY | BTC/USD | 0 | +0.4853 | +0.4853 | 75,421 | COINCIDENT |
| EUR/USD | USD/JPY | 0 | −0.4788 | −0.4788 | 210,440 | COINCIDENT |
| EUR/USD | XAU/USD | 0 | +0.3385 | +0.3385 | 199,764 | COINCIDENT |
| HYG | TLT | 0 | +0.3356 | +0.3356 | 55,163 | COINCIDENT |
| TLT | EUR/USD | 0 | +0.1662 | +0.1662 | 66,472 | COINCIDENT |
| TLT | SPY | 0 | +0.1239 | +0.1239 | 65,922 | COINCIDENT |
| TLT | GLD | 0 | +0.1147 | +0.1147 | 64,729 | COINCIDENT |

Every pair: best lag zero, and the lagged correlation identical to the
contemporaneous one. The brief's three named questions are all answered
**no** — yields do not move before FX, FX does not move before gold, credit
does not move before equities.

**This is a negative with adequate power.** The p-floor is 1/401 = 0.0025
against a ten-pair Bonferroni bar of 0.005. The gate was reachable. Nothing
reached it.

### 5.3 Reaction curves — excess ratio by horizon, 08:30 ET releases

| instrument | 1m | 5m | 15m | 1h | 4h | 1d | 5d | half-life | absorption | reverted |
|---|---|---|---|---|---|---|---|---|---|---|
| EUR/USD | **4.063** | 1.972 | 1.981 | 1.017 | 0.952 | 0.932 | 0.979 | 3.25 m | 60 m | yes |
| USD/JPY | **3.683** | 2.240 | 1.586 | 1.310 | 0.993 | 0.929 | 0.914 | 4.47 m | 240 m | no |
| BTC/USD | **2.110** | 1.886 | 1.404 | 1.164 | 1.329 | 1.105 | 0.970 | 10.63 m | 15 m | no |
| XAU/USD | **2.033** | 1.642 | 1.319 | 0.932 | 1.220 | 1.032 | 0.977 | 7.65 m | 15 m | yes |

All four peak at the shortest horizon measured. **The peak being at the
first horizon is itself the finding**: whatever happens, happens inside the
first minute, and this study cannot see below it.

**Magnitude is elevated; direction is not predictable.** The drift-adjusted
*signed* excess at one minute is −0.05, +0.82, −0.28 and −1.22 bps
respectively — essentially zero, against absolute moves of 3.8 to 12.0 bps.
A release reliably moves these markets and does not reliably move them one
way, which is what a two-sided surprise should do.

**Five of nine cells were refused**, each with a reason: SPY, QQQ, GLD and
TLT could not raise 20 control placements (§4.4), and HYG had 3 measurable
events of 271.

### 5.4 Phase 6 — feature evolution

The same reaction measured separately in each half-year:

| cell | periods measured | alive in | decay / half-year |
|---|---|---|---|
| 08:30 ET → EUR/USD | 4 | 4 | −0.172 |
| 08:30 ET → USD/JPY | 4 | 4 | −0.256 |
| 08:30 ET → XAU/USD | 4 | 3 | −0.175 |
| 08:30 ET → BTC/USD | 4 | 4 | −0.215 |
| 10:30 ET → SPY | 4 | **0** | +0.018 |

The 08:30 reaction is alive in every measured half-year on all four
continuously traded instruments, and fading in all four. Every period sits
at its own p-floor, so these are floor-limited too.

SPY's 10:30 ET reaction was **never** alive — peak excess 1.09 to 1.30 at
p = 0.40 to 0.81 across four half-years. Its record carries
`death_date = None`: a feature that never worked did not die, and filing it
under "stopped working" would be a different and more interesting claim
than the truth.

## 6. Governance and multiplicity

| family | attempted | testable | Bonferroni α | worst p-floor | **gate reachable** | survivors |
|---|---|---|---|---|---|---|
| reaction, confirmatory (08:30 ET) | 9 | 4 | 0.01250 | 0.01493 | **No** | 1 Bonferroni, 4 BH |
| reaction, exploratory | 27 | 22 | 0.00227 | 0.04348 | **No** | 0, 0 |
| lead/lag | 10 | 10 | 0.00500 | 0.00249 | **Yes** | 0 |

The confirmatory family's floor exceeds its own threshold, so three of its
four cells **cannot** clear Bonferroni however real the effect. Only
BTC/USD does — and the reason is mechanical rather than economic: crypto
trades weekends, and weekends are both tradeable and release-free, so it
raised 180 control placements where FX and gold raised 66.

That is the honest shape of the reaction result: **a power ceiling, not a
null**. Under Benjamini-Hochberg all four confirmatory cells survive.

## Standing of the claims

**VERIFIED FACT.** No market in the ten pre-registered pairs leads any
other at one-minute resolution. All ten best lags are zero; the gate was
reachable and nothing reached it.

**VERIFIED FACT.** US 08:30 ET macro releases raise one-minute absolute
volatility by 2.0× to 4.1× in EUR/USD, USD/JPY, XAU/USD and BTC/USD against
the same clock time on release-free days, with half-lives of 3.3 to 10.6
minutes.

**VERIFIED FACT.** The calendar's UTC offset changed between 2025-09-17 and
2025-12-04; candle `ts` is the bar open; ETF extended-hours bars cover 9% of
days; `/options/flow` truncates from the start of a window and begins
2026-06-26.

**VERIFIED FACT.** An all-hours null reports 5× to 30× reactions to events
carrying no information at all.

**NOT ESTABLISHED.** That no market leads another at *any* resolution. This
study's shortest bar is one minute and its shortest horizon is one minute.
Diffusion at sub-minute scale — where it is most likely to exist — is
entirely outside what was measured.

**NOT ESTABLISHED.** That the four reaction cells are real at the
Bonferroni bar. Three of them cannot reach it with the control days
available. They survive BH; that is a ranking, not a finding.

**NOT ESTABLISHED.** Anything about US equities and 08:30 ET releases. The
cells were refused, not measured.

**NOT ESTABLISHED.** Anything about options flow, dealer positioning, gamma
or vega. The archive begins after this study's window ends.

## Recommended M109

1. **Go below one minute, or stop asking about leads.** Every lead/lag
   answer here is "zero lag", which is the resolution floor. Either acquire
   sub-minute data and re-run the same ten pairs, or accept that precedence
   among liquid instruments is not measurable with minute bars and stop
   spending milestones on it.
2. **Buy control days, not more events.** The reaction family is floor-
   limited because US macro releases happen on most weekdays. A sparser
   event class — or a market that trades when releases do not, as crypto
   does — raises the ceiling. More releases do not.
3. **Options flow deserves its own milestone on its own window.** Every
   Phase 7 field is present and the feed is pageable; it is simply younger
   than this study. Budget ≈200 paged requests per session-day.
4. **Do not re-test insider trades** until the vendor explains
   `filing_date` (KF-013 still stands).

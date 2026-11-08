# Options Positioning and Order-Flow Absorption — Mechanism Research and Decision Report

Date 2026-11-08. Phase: **mechanism discovery** (design and feasibility only). Constraints honoured: no parameter
optimisation of the failed price-only strategies; the 2024-01-01 → 2026-11-06 holdout stays locked (no outcome
analysis on it); no data purchased; no edge claimed.

**Bottom line**

* **Order-flow absorption: there is a credible and probably affordable path.** CME NQ trades with exchange-reported
  aggressor side and top-of-book size (Databento `GLBX.MDP3`, `tbbo` schema) cover the full DEV/VAL period
  (2017-05 → 2023-12). Event-window extraction around the existing failed-auction entries should fit inside
  Databento's $125 new-account credits. The exact cost must be confirmed with Databento's free cost endpoint before
  any download.
* **QQQ options positioning: no credible affordable path to a *confirmatory* test.** Point-in-time open interest
  before the holdout is affordable only for 2023-03-28 → 2023-12-29 (Databento OPRA, ~190 sessions), which is enough
  for an exploratory study only. A properly split multi-year test needs purchased EOD OI history (2010+). Every
  options-derived level beyond raw OI (GEX, dealer positioning, zero-gamma) also depends on unobservable assumptions.
* **Single highest-information next experiment:** **E1 — absorption at prior-day value-area failed auctions**
  (§6). It tests the component the trader credits for his payouts, as a clean conditional split of an entry set
  Aurum has already validated as edge-less (BV2-VA), on DEV/VAL only.

---

## 1. What Aurum already knows (inputs to this phase)

* Price-only skeletons of both models (v1, N1, V2; 24 preregistered tests) show no edge versus matched random
  entries. Results preserved; not re-optimised.
* The trader's bracket on random entries is a fair coin before costs (L1), so any edge has to come from entry
  selection: the options level (Model A) or the order-flow read (Model B).
* Free LSE data: NQ 1m bars and trade prints 2017+ (no aggressor side, no quotes); OPRA trades/Greeks only from
  2025-10 (inside the holdout, no OI); CME L3 only on a paid plan and only from 2026-02 (inside the holdout).

## 2. QQQ options positioning — what professionals actually measure

### 2.1 Taxonomy: observed facts vs model outputs vs assumptions

| Measurement | Definition used in practice | Inputs | Observed or assumed? | Historically reconstructable? |
|---|---|---|---|---|
| **Options volume** by strike/expiry | Contracts traded per strike per day (or per minute) | OPRA trade tape | **Observed** — but volume does not say whether a trade opens or closes a position, or who is long | Yes: Databento OPRA from 2023-03-28; LSE from 2025-10 (holdout); older history via paid EOD vendors |
| **Open interest (OI)** by strike/expiry | Outstanding contracts, published by OCC before the open (start-of-day = prior close + overnight processing) | OCC/OPRA daily statistics | **Observed** (once a day; intraday and 0DTE positioning is invisible until the next morning) | Yes: Databento OPRA `statistics` from 2023-03-28; paid EOD vendors from ~2010 |
| **OI concentrations ("call wall", "put wall", max-OI strike)** | Strike with the largest call (put) OI, often restricted to near expiries | OI + strike grid | Observed inputs; the **selection rule** is a choice (which expiries, calls vs puts vs total) | Yes, with OI |
| **Per-contract gamma** | Γ from a pricing model (Black–Scholes/Black-76 with dividends) and that contract's implied vol | Option prices or IV, spot, rates, dividends | **Model output** (model and IV-surface choices matter, especially for 0DTE) | Yes, with EOD option prices/IV |
| **Gamma exposure (GEX)** | Σ sign × Γ × OI × 100 × S² × 1%: dollar delta change per 1% move | OI, Γ, spot, **dealer sign** | **Assumption-dependent.** The common SqueezeMetrics convention assumes dealers are long calls and short puts; vendors disagree and some infer signs from trades | Inputs yes; the sign is never observed |
| **Dealer positioning estimate** | Net customer vs market-maker inventory per strike | Origin-coded volume (customer/firm/MM, buy/sell, open/close) | **Partially observed** for Cboe's own exchanges only (Cboe Open-Close); everything else is inference | Paid (Cboe DataShop); single-exchange coverage |
| **Zero-gamma ("gamma flip")** | Spot S* at which aggregate GEX(S) changes sign, recomputed on a spot grid with IV held fixed | GEX inputs + a revaluation rule | **Doubly assumption-dependent** (dealer sign + IV dynamics). Not a market observable | Computable from the above; never verifiable |
| **Strike-based levels** (round/listed strikes) | Any listed strike | Strike list | Observed but **uninformative** on their own (§2.2) | Trivially |

### 2.2 Why an arbitrary QQQ strike above price is not an options level

Near-the-money QQQ strikes are listed every $1. On 2026-11-06 NQ/QQQ ≈ 27,107 / 656.5 ≈ **41.3**, so a $1 QQQ strike
spacing equals ~41 NQ points. Almost every NQ swing high therefore has a listed strike within ~41 points above it
by construction. "A QQQ level above the high" carries information only through a **selection rule** that ranks strikes
by something economically meaningful (OI, GEX, customer positioning). Any test must therefore include an
**arbitrary-strike control** (the same setup with a randomly drawn listed strike at a matched distance), and must
show that the *selected* level beats it.

### 2.3 Which options plausibly matter for NQ, and the mechanism

* **Mechanism (published):** dealers who are short gamma hedge *with* the move (amplifying it); long-gamma dealers
  hedge *against* it (dampening it, "pinning"). Baltussen, Da, Lammers & Martens (2021, *JFE*) find intraday momentum
  in index futures concentrated on **negative-gamma** days (S&P 500 options proxy), with reversal on following days.
  Ni, Pearson & Poteshman (2005, *JFE*) document stock-price clustering at strikes on expiration days, consistent with
  hedge rebalancing. These are aggregate, daily/expiry-scale effects, not tick-level entry signals.
* **QQQ is only one of the relevant chains.** NQ is hedged with NQ futures, NDX/XND index options, CME options on NQ
  and QQQ. A QQQ-only GEX is a partial measure of dealer gamma on the Nasdaq-100. CME NQ options OI is available in
  Databento `GLBX.MDP3` `statistics`, which is the natural cross-check.
* **0DTE caveat:** QQQ has expirations on most weekdays. Same-day 0DTE positioning never appears in published OI, so
  OI-based levels systematically miss the flow most likely to matter intraday. Trade-signed 0DTE volume needs quotes
  (OPRA NBBO), which Databento sells but at OPRA scale (large).
* **Mapping to NQ:** level_NQ = strike × (NQ/QQQ ratio at decision time), using the same-minute ratio known before
  entry (causal). The ratio drifts with dividends and futures basis, so a fixed ratio is invalid.

## 3. Order-flow absorption — measurable definitions and minimum data

| Concept | Measurable definition | Minimum granularity | Free LSE data? | Paid/credit data |
|---|---|---|---|---|
| **Aggressive buying/selling** | Volume executed by buy- vs sell-initiating orders | Per-trade **aggressor side** (CME MDP3 trade summary) | No side. Tick test only: 36% of events are zero-ticks (measured, §3.1) | Databento `trades`/`tbbo` `side` field (CME aggressor) |
| **Signed imbalance (OFI)** | Cont–Kukanov–Stoikov OFI: net change of best-bid demand minus best-ask supply | Every top-of-book update (MBP-1) | No | `mbp-1` (larger than tbbo) |
| **Passive absorption** | At price P: aggressive volume executed at P **exceeds the displayed size at P** while price fails to move through P. Executed ≫ displayed implies hidden or replenishing liquidity | Trades with side **+ displayed size at the touched price** before each trade | No (no quotes) | `tbbo` (trade + BBO before each trade) suffices for the best level |
| **Book replenishment** | After fills at P, new or refreshed resting size reappears at P within Δt | Order-level adds/cancels at P (MBO); MBP-1 shows size refills but cannot tell an iceberg refresh from a new order | No | `mbo` (from 2017-05; large) |
| **Iceberg detection** | Native icebergs: fill sizes exceed the visible resting order size in the trade summary (Zotikov & Antonov, *Quant. Finance* 2021, ES MBO) | MBO + trade summaries | No | `mbo` |
| **Failed auction** | Price trades beyond a reference (prior VAL/VAH or prior extreme) and closes back inside without acceptance | 1m bars suffice | **Yes** (already implemented, BV2) | — |
| **Liquidity exhaustion** | (a) aggressive volume per unit of price progress declines into a new extreme; (b) displayed depth thins ahead of price | (a) trades with side; (b) MBP-10 | (a) only via the inaccurate tick rule | (a) `tbbo`; (b) `mbp-10` |
| **"Heatmap" (resting liquidity over time)** | Displayed size by price level through time | MBP-10 (aggregated) or MBO | No | `mbp-10`/`mbo` |

### 3.1 Measured: what the free LSE tick tape can and cannot support

`mechanism/tick_feasibility.py` on 20 already-downloaded DEV/VAL sessions (no returns analysed):

| Property (median per RTH session) | Value |
|---|---|
| Prints per session | 183,004 |
| Fields | `time, price, size, kind`; `kind` is always `trade` (no side, no quote) |
| Timestamp resolution | 1 µs (minimum non-zero gap 1,000 ns) |
| Size-1 prints | 68% |
| Prints per timestamp group | 1.12 (prints are mostly not grouped by match event) |
| Multi-price (sweep) groups, direction unambiguous | 4.4% |
| Event groups with zero tick (tick test cannot sign) | 36% of events, 33% of volume |

**Conclusion:** free LSE data can support price-defined auction concepts, but **not absorption** (no displayed
liquidity at all), and only a noisy, unvalidated approximation of aggressor side. It is not used for any
order-flow decision. Its tick-rule accuracy could be measured against true CME aggressor side (F0), which would
show whether free data can serve future order-flow research.

### 3.2 Causality rules for every order-flow signal

All features are computed from events with exchange timestamp < the entry decision time. Features use the
front-month contract, selected by prior-session volume (causal roll). The entry is the next 1m open after the
decision (same as BV2). The BBO used for "displayed size" is the snapshot *before* each trade (tbbo semantics), never
after. No feature uses the bar being entered.

## 4. Data feasibility

| Source | What | Coverage | Granularity | Cost / access | Licensing / caveats | Verification status |
|---|---|---|---|---|---|---|
| **LSE Data 3.0 (current key, free)** | NQ bars + trade prints; QQQ trades; OPRA trades/Greeks | NQ 2017-04+; OPRA **2025-10+** | trades without side/quotes; no OI | $0 (in use) | OPRA and CME L3 history lie **inside the holdout** | Verified live this session |
| LSE CME Group Lite (paid) | CME trades/quotes/L3 | trades 2014-06+, L3 orders **2026-02+** | per event | paid; price not checked | L3 entirely inside the holdout → no DEV/VAL use | Verified via `/v3/tables` |
| **Databento `GLBX.MDP3`** | CME futures + options on futures: trades (with aggressor side), tbbo, mbp-1/10, mbo, statistics (OI) | 2010-06+ (MBO from 2017-05) | per event, ns | usage-based, "from $0.50/GB" (per-schema rates in the portal); **$125 free credits** for new accounts (expire after 6 months; card required, not billed within credits); free pre-download cost estimate | Licensing terms for research use need confirming with Databento/CME; host not on this environment's allowlist | Vendor pages via search; not tested |
| **Databento `OPRA.PILLAR`** | US equity options: trades, quotes, **statistics (OCC open interest)**, definitions | **2023-03-28+** (earlier data noted as subsampled) | per event; OI daily pre-open | usage-based; credits apply | OPRA scale is large for quotes; OI/statistics are small | Vendor pages via search; not tested |
| FirstRate Data | EOD US options incl. OI and Greeks | 2010+ | daily | paid (price not verified) | vendor-computed Greeks | Search only |
| Cboe DataShop Open-Close | Volume by origin (customer/pro/BD/MM), buy/sell, open/close | multi-year | 10-min or EOD | paid (academic discount exists) | **Cboe exchanges only**, not the whole OPRA market | Search only |
| OptionMetrics, ORATS, ThetaData, Cboe EOD | EOD chains with OI/IV | long histories | daily | paid / institutional | — | Not verified in this session |

**Holdout interaction.** Everything the free plan offers for options/order flow begins inside the holdout.
Databento's pre-2024 coverage is the only route to DEV/VAL-period tests. Data dated after 2026-11-06 is new,
post-holdout data. A forward study on it needs no backfill purchase, but it accrues slowly.

## 5. Hypotheses (small, economically motivated, falsifiable) — designed, not run

Common to all: NQ 1m paths from LSE (already held); base costs ($4.50 RT, 1 tick in, 1 tick stop slippage, +1 spike
tick); pessimistic intrabar ordering; day-block bootstrap; controls under identical exits/costs; Holm across this
family; holdout locked.

| ID | Mechanism | Signal (causal) | Expected direction | Controls | Data | Validation | Status |
|---|---|---|---|---|---|---|---|
| **F0** | Measurement: can free prints be signed? | Tick-test sign of LSE prints matched to Databento aggressor side on the same 20 sessions | ≥90% agreement would make LSE usable for signed flow | — | LSE (held) + Databento `trades` (20 days) | Report-only | DESIGNED |
| **F1 (E1)** | Passive buyers (sellers) absorbing aggressive selling (buying) at a prior-day value boundary make the failed auction hold (trader's Model B core) | Within each BV2-VA long signal's touch window (first trade ≤ VAL−1 tick → signal decision): sell-aggressor volume executed at ≤ VAL ÷ median displayed best-bid size at those trades **≥ 5**, max penetration ≤ 2.00 pts, and buy-aggressor ≥ sell-aggressor volume in the last minute before decision. Short mirror at VAH | Absorption-confirmed entries have **higher mean net R** than BV2-VA entries without absorption, and beat C-rand | (1) BV2-VA entries without absorption (filter-vs-base); (2) C-rand; (3) **executed-volume-only control**: same volume threshold without the displayed-size ratio (tests "displayed vs executed") | Databento `tbbo` NQ front month, event windows only | DEV 2017-05→2021 / VAL 2022–2023; G1–G3; Holm; exits = BV2-VA-4R (frozen); sensitivity AR 3/10 report-only | **NEXT EXPERIMENT** (spec frozen here) |
| F2 | Exhaustion: diminishing aggressive volume into a new extreme precedes reversal | Ratio of aggressor volume per point in the final push vs the prior push at a 60-min extreme, < 0.5 | Reversal entries with exhaustion > without | B-A base entries (v1); C-rand | `tbbo` | DEV/VAL | DESIGNED (after F1) |
| F3 | Positive control for the pipeline: signed flow and price move together contemporaneously (Cont et al. 2014) | 1-min aggressor imbalance vs same-minute return | Strongly positive correlation (a data-validity check, **not** a trading edge) | Shuffled-minute control | `trades` | Report-only; failure invalidates F1 data | DESIGNED (runs with F1) |
| O1 | Negative dealer gamma → hedging amplifies moves → stronger intraday momentum (Baltussen et al. 2021) | Prior-day naive-sign QQQ GEX < 0 → trade last 30 min in the direction of 09:30–15:30 return | Momentum mean R higher on GEX < 0 days | Same rule on GEX > 0 days; GEX sign permuted across days | OPRA OI + EOD IV/prices | Only 2023-04→12 affordable → **exploratory**, no confirmatory claim | BLOCKED for confirmation (needs 2010–2022 OI purchase) |
| O2 | Long-gamma pinning at OI concentrations near expiry (Ni–Pearson–Poteshman 2005) | Distance of NQ close to the mapped max-OI QQQ strike of the expiring series | Smaller distance on high-expiring-OI days | Matched random listed strikes; non-expiry days | OPRA OI | as O1 | BLOCKED (as O1) |
| O3 | Trader's Model A: a swept high just below a large call-OI concentration fails (resistance from dealer hedging) | AV2-S short entries where a top-3 call-OI strike (expiries ≤ 7 DTE) maps to 0–41 NQ pts above the swept high | Higher mean R than AV2-S entries without such a strike | **Arbitrary-strike control**: listed strike at a matched distance chosen at random; AV2-S without filter | OPRA OI + NQ/QQQ ratio | as O1 | BLOCKED (as O1) |

## 6. Decision

### 6.1 Is there a credible, affordable path?

| Mechanism | Credible? | Affordable? | Verdict |
|---|---|---|---|
| Order-flow absorption | **Yes**: exchange-reported aggressor side and pre-trade displayed size measure "executed vs displayed" directly, over the full DEV/VAL span, with an existing preregistered base entry set | **Likely within the $125 free credits** (cost to be confirmed before download, §6.3) | **Proceed (E1)**, subject to the owner's account decision |
| QQQ options positioning | Partly: OI is observable, but GEX/dealer sign/zero-gamma are assumptions; QQQ is only part of NQ-relevant gamma; 0DTE is invisible in OI | Only ~9 months pre-holdout within credits; a multi-year test needs a purchase (price unverified) | **Exploratory only** without purchase; no confirmatory test possible now |

### 6.2 Single highest-information next experiment: **E1 = F1 (+ F0 and F3 as validity checks)**

Why E1 first:
1. It targets the component the trader explicitly credits for his funded payouts (Model B), which Aurum has never
   been able to measure.
2. It is a **pure ablation**: the base entries (BV2-VA, ~1,230 DEV / ~670 VAL trades) and their exits are already
   frozen and known to be edge-less. Any improvement is attributable to the absorption condition alone, with no new
   exit or entry tuning.
3. It covers the full DEV/VAL period, keeps the holdout locked, and allows the "displayed vs executed" distinction
   the brief requires, via a dedicated executed-only control.
4. It is likely to be decisive either way: a null result with ~1,900 conditioned entries closes the most plausible
   mechanical version of Model B. A positive result earns one confirmatory holdout test (owner decision).

### 6.3 Preconditions and procedure (nothing below has been done)

1. **Owner decision:** create a Databento account (card required; credits are used first, so nothing is billed
   within $125), and set a monthly spend limit of $0 above credits in its portal.
2. **Environment:** add the Databento historical API host to this environment's allowlist and store the API key as a
   network secret (I would request it through the secure form; never in chat).
3. **Free cost check:** call `metadata.get_cost` for `GLBX.MDP3` `tbbo`, NQ front month, restricted to the ±30-min
   event windows of the DEV/VAL BV2-VA signals (~1,900 one-hour windows ≈ 1,900 hours, vs ~9,200 RTH hours in the
   1,419 DEV+VAL sessions).
   **Abort if the quote exceeds the remaining credits**; report instead.
4. Download only those windows, plus `trades` for the 20 F0 sessions.
5. Run F3 (pipeline positive control) → F0 → F1 exactly as frozen in §5; record in EXPERIMENT_REGISTRY.csv.

Rough size check (estimate, not a quote): NQ at ~0.47M trades per session (LSE's count for NQZ6, Oct 2026; earlier
years are lower) × ~80 bytes per tbbo record ≈ 40 MB per full session. Event windows (~1,900 h ≈ 290
session-equivalents) ≈ 12 GB, i.e. **≈ $6–$23 at $0.50–$2/GB**, inside the credits. Full DEV/VAL coverage would be
≈ 55 GB (≈ $28–$110). The real figure is whatever `get_cost` returns.

### 6.4 What will not be done

* No options level will be constructed from an arbitrary strike, and no GEX sign will be presented as observed.
* No holdout-period data (including LSE OPRA 2025-10+ and CME L3 2026-02+) will be joined to NQ outcomes.
* No new tuning of v1/N1/V2 rules; E1 thresholds (AR ≥ 5, penetration ≤ 2 pts) are frozen in this document.
* No claim of an edge: none has been found.

## Sources (accessed via search 2026-11-08; vendor terms to be re-verified before use)

* Databento — [CME Globex MDP 3.0 dataset](https://databento.com/docs/datasets/glbx-mdp3), [CME history extended to 2010](https://databento.com/blog/CME-history-extended-to-2010), [TBBO schema](https://databento.com/docs/schemas/tbbo.md), [schemas overview](https://databento.com/docs/schemas-and-data-formats), [OPRA launch (history from 2023-03-28)](https://databento.com/blog/opra-data), [equity options open interest example](https://databento.com/docs/examples/options/equity-open-interest), [usage pricing and credits](https://databento.com/docs/faqs/usage-pricing-and-data-credits), [pricing](https://databento.com/pricing)
* Cboe DataShop — [Open-Close volume summary](https://datashop.cboe.com/volume-summary-data), [academic discount](https://datashop.cboe.com/academic-discount)
* FirstRate Data — [historical options data](https://firstratedata.com/b/46/historical-options-data)
* SqueezeMetrics — [GEX white paper (third-party copy)](https://slopeofhope.com/wp-content/uploads/2020/11/GEX-white_paper.pdf)
* Baltussen, Da, Lammers & Martens (2021), *Hedging demand and market intraday momentum*, JFE — [working paper](https://www3.nd.edu/~zda/intramom.pdf)
* Cont, Kukanov & Stoikov (2014), *The price impact of order book events*, J. Financial Econometrics — [arXiv:1011.6402](https://arxiv.org/abs/1011.6402)
* Zotikov & Antonov (2021), *CME iceberg order detection and prediction*, Quantitative Finance — [arXiv:1909.09495](https://ar5iv.labs.arxiv.org/html/1909.09495)
* Ni, Pearson & Poteshman (2005), *Stock price clustering on option expiration dates*, JFE (cited from knowledge; not re-fetched)

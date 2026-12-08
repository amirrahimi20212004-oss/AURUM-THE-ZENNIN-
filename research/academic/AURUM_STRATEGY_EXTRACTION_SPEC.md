# Aurum Academic Research Engine — Strategy Extraction Specification (2026-11-11)

**Status: DESIGN ONLY.** This defines what is extracted from a paper, how each field must be supported, and how a
paper is classified. **Nothing may be invented.**

## 1. Units of extraction
* **Work:** one paper, linking all its versions (working paper, revisions, journal article).
* **Version:** the specific text the extraction was made from (DOI or source id, retrieval date, SHA-256 of the
  file). Extractions from different versions are kept separate; differences between versions are recorded (§6).
* **Claim:** one independently testable hypothesis. A paper can contain several, for example a main effect, a
  cross-market claim and a mechanism test. Each claim gets its own record and, if tested, its own ledger row.

## 2. Provenance rule (applies to every field)

Each field holds exactly one of:

| Kind | Meaning | Required support |
|---|---|---|
| `STATED` | The paper states it | A verbatim span: version id, page, section, quote of at most 50 words |
| `DERIVED` | It follows mechanically from stated items | The stated spans used and the derivation, written as a rule (e.g. "the 'last half hour' is 15:30–16:00 ET because the paper uses NYSE hours, p. 4") |
| `ASSUMED` | Needed to implement, but the paper is silent | Why it is needed, the alternatives considered, and the choice. The assumption is fixed **before** any outcome and is listed as a deviation |
| `MISSING` | Needed, not stated, and not safely assumable | Nothing. The paper cannot be "directly reproducible" while a required field is `MISSING` |

* A quote that cannot be found in the stored text, by exact string match after whitespace normalisation, invalidates
  the field, which is then set to `MISSING`.
* Language-model drafts are accepted only if their quotes pass this check.

## 3. Fields per claim

| Group | Field | Notes |
|---|---|---|
| Economics | Economic hypothesis | In one sentence, as the authors state it |
| | Market mechanism | Risk premium, behavioural, institutional flow, liquidity provision, information diffusion, hedging demand, microstructure, other |
| | Why it should persist | As argued in the paper. "None given" is a valid value |
| Scope | Instrument(s) and asset class | Exact contracts or indices |
| | Venue and session | E.g. NYSE regular hours or CME Globex |
| | Trading horizon | Intraday, overnight, daily, weekly, monthly |
| | Frequency of signals | Per day, per month, event-driven |
| Signal | Signal construction | A formula or algorithm, with every input and its timestamp |
| | Information timing | When each input is known. If the paper does not say, the field is `ASSUMED` or `MISSING`, never presumed |
| | Entry conditions | Exact trigger and time |
| | Exit conditions | Time, target, stop, signal reversal |
| | Position sizing | Equal, volatility-scaled, signal-weighted, leverage limits |
| | Universe and filters | Liquidity filters, exclusions |
| Data | Data sources | Vendor, frequency, fields |
| | Sample period | Start and end; any split |
| | Data adjustments | Rolls, dividends, survivorship, stale prices |
| Results | Reported performance | Mean return, Sharpe, t-statistic, R², hit rate, with table and page references; gross or net |
| | Transaction cost assumptions | Stated costs, or "none" |
| | Robustness reported | Sub-periods, other markets, parameter variations |
| | Number of specifications tried | If reported, a key input for fragility (protocol §8) |
| Limits | Known limitations | As stated by the authors |
| Dates | First public date, revisions, journal publication | From the registry |
| Code and data | Public code or data | URL and licence |

## 4. Classification (per claim)

| Class | Rule |
|---|---|
| **Directly reproducible** | Every signal, entry, exit, sizing and timing field is `STATED` or `DERIVED`, and the data exists or can be bought within an approved plan |
| **Reproducible with documented assumptions** | At most 3 `ASSUMED` fields. None of them concerns information timing or the direction of the signal. Every assumption has a stated alternative that is run as a sensitivity check |
| **Requires unavailable data** | Rules are complete, but the data is not held, not purchasable within policy, or licensed beyond reach (e.g. options open interest, proprietary order flow, the stock cross-section) |
| **Insufficient methodological detail** | A required field is `MISSING`, or more than 3 assumptions would be needed |
| **Theoretical or not a trading strategy** | Equilibrium model, measurement method, or a forecasting tool without a trading rule. It may still be used as an input or a methodology (e.g. HAR volatility, the deflated Sharpe ratio) |
| **Duplicate or previously tested** | Same mechanism, signal family and market as a registered Aurum test or an earlier extraction. It links to that ledger row and counts in the **same** multiplicity family |
| **Requires unavailable text** | No legally accessible full text. Metadata only |

Classes are mutually exclusive per claim. The order of precedence is: unavailable text → theoretical → duplicate →
insufficient detail → unavailable data → assumptions → direct.

## 5. Duplicate and relationship detection
* **Within the literature:** the same signal family is mapped to one *mechanism family* (e.g. "intraday momentum").
  Papers in a family share multiplicity accounting.
* **Against Aurum's history:** every claim is checked against `EXPERIMENT_REGISTRY.csv` (63 rows) and the knowledge
  base. Pilot examples:
  * Cont, Kukanov & Stoikov (order-flow imbalance) → MD-F1, MD-F2, E-ECON-0 (closed: economically non-viable);
  * Lo, Mamaysky & Wang (chart patterns) → related to SDZ and ONZ (no incremental edge);
  * Gao et al. (intraday momentum) → related to EX1 strategy S2 (intraday momentum; no survivor, Holm p = 1.00, on the
    same 2017–2021 NQ data).
* A related prior test does not block a reproduction. It means the new test is **not** independent evidence on data
  the earlier test already used.

## 6. Versions and revisions
* Extract from the latest legally available version; record the version.
* If versions differ in rules, sample or results, record each difference. The journal version is primary unless only
  a working paper is open.
* Differences in reported results across versions are evidence about fragility (protocol §8).

## 7. Extraction workflow and quality control
1. Store the open-access text (PDF and extracted text) in a **local, non-redistributed** cache with SHA-256.
2. Make two independent drafts: two model passes through `ai_gateway`, or one manual and one model pass.
3. Reconcile deterministically, field by field: the quote must verify, and the kind and value must agree.
4. Resolve disagreements manually. Every manual decision is logged.
5. A second reviewer checks a random 20% of fields (spot audit).
6. The record is frozen; changes are new records.

**Quality targets for the pilot:**
* 100% of `STATED` fields carry a verifiable quote;
* at least 90% agreement between drafts before reconciliation;
* zero invented rules in the spot audit. A single invented rule fails the extraction batch.

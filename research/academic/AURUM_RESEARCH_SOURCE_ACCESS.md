# Aurum Academic Research Engine — Source Access (2026-11-11)

**What was verified, and how.**
* In this session: a reachability probe of each source, and the source's own robots or terms pages where reachable.
* Evidence: `pilot_evidence/source_probe.json`.
* Seven hosts were added to the environment's network allowlist with the owner's approval, to make this check possible:
  api.crossref.org, api.openalex.org, export.arxiv.org, info.arxiv.org, www.ssrn.com, ideas.repec.org, www.nber.org.
* Licensing statements marked *(published terms)* were read today. Those marked *(to confirm)* could not be read
  from here and must be checked by a person before an adapter is built.

**Rules for every source.**
* Use the documented API or bulk channel.
* Respect the published rate limit, with a 2× safety margin.
* Identify the client honestly. The library's default user agent is used: the proxy drops custom headers, and no
  personal email is sent.
* Never retry around a block.
* Cache raw responses locally with a hash.
* Redistribute only metadata, and only where the licence allows. Full texts are never redistributed.

| Source | Status from this environment | Access route | Terms and licence | Automation verdict |
|---|---|---|---|---|
| **Crossref** (all DOIs, incl. SSRN `10.2139/ssrn.*`, NBER `10.3386/w*`, journals) | **Reachable** | REST API, anonymous pool | Metadata free to use *(published policy; to confirm current rate limits)*. A "polite pool" needs a contact email; **none is sent without owner approval** | **Allowed**: the primary metadata spine. Verified on 34 lookups today |
| **arXiv** (q-fin.*, econ.*) | **Reachable** (export.arxiv.org) | API and OAI-PMH on export.arxiv.org; bulk full text via Kaggle or Amazon S3 | *(published terms)* Metadata is CC0 (public domain). Full texts stay under copyright and cannot be redistributed; indexes built on them must link back to arXiv. Rate limits apply across all machines; harvesting must use export.arxiv.org | **Allowed** for metadata and individual open-access full text, rate-limited (≥ 3 s between requests) |
| **SSRN** | **Blocked**: `www.ssrn.com/robots.txt` returns 403 "Content Blocked" (bot protection) | **No automated access.** Metadata through Crossref DOIs. Full text: the owner downloads individually through a browser, within SSRN's terms | SSRN terms restrict automated access *(to confirm by a person; the page itself is blocked to us)* | **Not automatable. Not circumvented.** The SSRN ID and abstract come from Crossref where available |
| **RePEc / IDEAS** | **Reachable** | RePEc metadata (ReDIF archives; IDEAS pages) | *(published robots)* All paths allowed except `/cgi-bin/`. RePEc metadata is openly provided by contributing archives; full texts sit at the publisher | **Allowed** for metadata, rate-limited; follow links to open versions only |
| **NBER** | **Reachable** | Working-paper pages | *(published robots)* `/search/` and admin paths disallowed; paper pages allowed. NBER working papers are free to download *(to confirm current policy)* | **Allowed**, individually and rate-limited; no use of disallowed search paths |
| **Federal Reserve** (FEDS, IFDP, Fed bank working papers) | **Reachable** (www.federalreserve.gov; already used for FOMC calendars) | Public pages and PDFs | US government works are generally public domain *(to confirm per series)* | **Allowed** |
| **OpenAlex** | Reachable, but **429: the anonymous daily budget is exhausted**; an API key is now required | REST API with a free key | Data CC0 *(published policy; to confirm)* | **Allowed with a free API key**, supplied through the secure credential form (never in chat) |
| **Semantic Scholar** | Blocked by network policy (not requested) | API; key optional | Licence restrictions on some fields *(to confirm)* | Optional; not needed for the pilot |
| **Unpaywall** (open-access locations) | Blocked by network policy (not requested) | API requires an **email parameter** | *(to confirm)* | Needs an owner decision on a contact address; Aurum never sends a personal email without approval |
| **CORE, DOAJ, Zenodo** | Blocked by network policy (not requested) | APIs (CORE needs a key) | Open-access aggregators *(to confirm)* | Optional later sources |
| **Journals** (JF, JFE, RFS, JFQA, JPM, Econometrica, JFEc, JFM) | Not requested | Publisher sites; paywalled | Subscription terms; text and data mining only under licence | **Metadata only** (via Crossref). Full text only from author-posted open versions, or if the owner holds a licence |
| **Author code and data** | **GitHub API reachable** | GitHub API; author pages | Per-repository licence | Allowed per licence; code is run only after review, in an isolated directory |

## What the pilot needs and does not need
* **Needs (now available):** Crossref; the arXiv API; RePEc and NBER pages; Federal Reserve pages.
* **Needs a decision:**
  * an OpenAlex free API key, which improves deduplication and citation links (optional for 27 papers);
  * whether to supply a project contact email for the Crossref polite pool and Unpaywall. A role address, not a
    personal one, is recommended.
* **Full text:**
  * Of the 27 pilot papers, 26 have a journal version (verified DOIs). One, Cliff, Cooper & Gulen (2008), was found
    only as an SSRN working paper.
  * Whether each paper has a **legally open full text** (author site, NBER, Fed, arXiv) has **not yet been checked**.
    That is pilot step P1.
  * A paper whose only full text is paywalled or SSRN-only is classified `requires_unavailable_text` unless the owner
    supplies a copy they are entitled to use. It is never reconstructed from memory or secondary descriptions.

## Data sources for reproduction (separate from paper sources)
| Data | Status | Cost |
|---|---|---|
| CME NQ 1-min, full session 2017-04 → 2021-12 | Held (explored DEV) | $0 |
| CME NQ hourly 2010-06 → 2016-12 (all contracts) | Quoted, not bought | $0.739 (M-R2 quote) |
| CME NQ 1-min 2010-06 → 2016-12 | Quoted 2026-11-11 | $9.05 (all contracts) / $7.69 (volume-roll continuous) |
| Cross-asset futures (ES, ZN, ZB, 6E, GC, CL…) | Not held; earlier quotes | Daily 2010–2021 ≈ $0.26; hourly ≈ $4.51 (re-quote before use) |
| CME NQ 1-min VAL 2022–2023 | Protected; earlier quote | ≈ $2.56; **one use only**, for a frozen batch (protocol §5) |
| FOMC, BLS calendars 2010–2021 | Held (free sources) | $0 |
| VIX and options-implied variance | Not reachable (CBOE not on the allowlist); licence *(to confirm)* | Unknown |
| Individual stocks, cross-sections | Not held | Out of pilot scope |

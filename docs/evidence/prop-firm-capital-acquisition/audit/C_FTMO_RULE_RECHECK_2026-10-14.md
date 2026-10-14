# C · FTMO rule recheck against current official sources (2026-10-14)

**How the recheck was done:**
- Read-only fetch of public ftmo.com pages and the **FTMO Challenge Terms and Conditions (GTC), last updated 12 October 2026** (PDF on cdn.ftmo.com, Last-Modified 11 Oct 2026). No login, sign-up, form or referral.
- Every requested URL returned HTTP 200.
- Raw downloads were kept in the session scratchpad, not in the repository.

**Sources** (abbreviations used in the table):
- **TO:** /en/trading-objectives/
- **WD:** /en/faq/how-do-i-withdraw-my-profits/
- **FTP:** /en/forbidden-trading-practices/
- **ACC:** /en/faq/how-many-accounts-can-i-have/
- **NEWS:** /en/faq/can-i-trade-news/
- **SYM:** /en/symbols/ and its public feed /wp-json/ftmo/symbols
- **HOME:** /en/ (embedded pricing JSON)
- **LEGAL:** /en/faq/what-is-the-legal-relationship-…

## Rule-by-rule: official text vs. the model

| Rule | Official (verbatim extract) | Status | Engine (`pcae`) | Audit verdict |
|---|---|---|---|---|
| **Targets** | 1-Step 10%. 2-Step 10% then 5%. Instant none (TO) | VERIFIED | Same | ✔ correct |
| **Min trading days** | 2-Step 4 per phase. 1-Step none, but Consistency makes 2 the practical minimum (TO, LONG) | VERIFIED | Same | ✔ |
| **Daily loss** | "account equity (Balance + Open Positions P/L ± Swaps – Commissions) cannot drop… balance recorded at 00:00 CE(S)T… [minus] 3% / 5%" of initial; hard breach (TO, TOF) | VERIFIED | Start-of-day balance minus floating low; hard breach; touching counts as a breach | ✔ (touching = breach is conservative) |
| **Max loss, 1-Step** | "end-of-day trailing limit… highest account balance achieved at 00:00 CE(S)T… or, if higher… Initial… can only increase… when a Reward is withdrawn and a new FTMO Account is provided, the Maximum Loss Limit fully resets" (TO) | VERIFIED | EOD trailing; `reset_trail` after a Reward | ✔ |
| **Max loss, 2-Step** | "static limit… Initial Simulated Capital [minus] 10%" (TO) | VERIFIED | Static | ✔ |
| **Max loss, Instant** | "intraday, balance-based trailing limit… updates the moment a trade closes at a new balance high… does not reset when you withdraw a Reward… once your balance exceeds 110%… a Reward withdrawal would breach the Limit" (TO) | VERIFIED | `closed_trailing`, never reset | ✔ |
| **Floating losses count** | Yes, for both limits (TO) | VERIFIED | Trade MAE path tested against both limits | ✔ |
| **Consistency, 1-Step** | "Best Day does not represent more than 50% of your total profit… cumulative sum of closed profits and losses across all trading days… not treated as a rule breach" (TO; orders from 12 Oct 2026) | VERIFIED | Evaluation: best ≤ 0.5 × cumulative P/L. Rewards: best ≤ 0.5 × cycle P/L | ✔. Reset after a Reward: UNKNOWN wording (implied by the new account) |
| **Consistency, Instant** | 30% of total profit; "total profit starts again from zero" after a Reward (TO) | VERIFIED | Same | ✔ |
| **First Reward** | "on the 14th or any following day after the first trade is placed on the specific account. All open positions… closed" (WD). Instant: KYC first | VERIFIED | 10 funded trading days ≈ 14 calendar days | ✔ |
| **Later Reward cadence** | Not stated. Inferred to be 14 days per new account | UNKNOWN | 10 trading days | ⚠ inferred |
| **Minimum / caps** | $20 minimum closed profit (bank / card); no overall cap; per-method limits (WD) | VERIFIED | £15 minimum; no cap | ✔ |
| **Split / refund** | 90% (1-Step, Instant); 80% (2-Step; 90% via Scaling). 2-Step fee refunded with the first Reward; others "not refundable" (WD, REF) | VERIFIED | Same | ✔ |
| **Processing** | "notify you within 1–2 business days… typically sent within 1–2 business days after the invoice is approved" (WD) | VERIFIED (typical, not guaranteed) | 2 trading days | ⚠ optimistic by ~1–3 days. E13/F show a 21-day delay is minor |
| **Withdrawal amount** | A Reward is the split of the account's profit, and "a new FTMO Account is provided". **No partial-withdrawal option is described.** | Partial withdrawal UNKNOWN / not supported | Policy withdraws min(profit, room above limit − 0.25 D) and keeps the rest (`keep_room`) | ✘ **Not supported by the text.** The audit's corrected model withdraws the whole profit. Instant: −4% EV (exact DP); 1-Step: +0.6% |
| **Currency adjustment** | "where the profit or loss of a position is denominated in a currency different from the simulated account's denomination currency, a flat adjustment fee of 0.7% from the realised profit and loss… will be applied" (GTC 5.3.4). US100.cash P/L is in USD, so it applies to GBP accounts | VERIFIED | **Not modelled** | ✘ **Missing cost.** About −0.007 R per trade. Included in the corrected model |
| **Inactivity / loss-band termination** | No trade for 30 consecutive days, or "a loss… between 8% and 10%… longer than thirty (30) calendar days" (GTC 13.2.3) | VERIFIED | Not modelled | ✔ Non-binding: at 1.25% daily risk the balance cannot stay inside a 2% band for 30 days |
| **Termination without cause** | "Either party may terminate the Agreement without cause… five (5) business days" (GTC 13.2.4) | VERIFIED | Not modelled | ⚠ **Unpriceable discretionary risk** |
| **Forbidden practices** | FTP forbids trades that "contradict how trading is actually performed… (e.g., overleveraging, overexposure, one-sided bets, **account rolling**)". GTC 7.4: "activities we deem analogous to gambling… at our sole discretion". GTC 7.5: inconsistent sizing / "higher Risk per Trade Idea". GTC 7.6.4: "cancellation of all of your FTMO Accounts or rewards thereunder". FTP: "forfeiture of any potential Rewards" | VERIFIED | Modelled only as a denial probability | ⚠ **Material.** A no-edge strategy, re-bought after every failure, is close to the plain meaning of "account rolling" / "analogous to gambling" |
| **News / gap trading** | Instant and FTMO Account: no execution ±2 min of restricted US events (CPI, NFP, FOMC…); US100.cash affected. FTP "gap trading": no opening trades "when major global news, macroeconomic events… are scheduled and they might affect the relevant financial market" | VERIFIED | Not modelled | ⚠ The strategy cards enter from 10:00 ET, when US data are often released. Conflict risk on some days |
| **Copying across own accounts** | Allowed but aggregated: "identical or substantially similar trading… total fictitious capital exceeds… $400,000… [FTMO may] suspend" (ACC) | VERIFIED | Not binding below £280K | ✔ |
| **Funded-account contract** | "If you are interested in a sample of the contract, please contact us" (LEGAL). **The FTMO Account T&C is not published** | **UNKNOWN** | — | ⚠ **Material UNKNOWN:** the grounds for refusing or reducing a Reward cannot be read |
| **Prices** | EUR list prices exactly as modelled: 1-Step 79/199/319/499/999; 2-Step 89/250/345/540/1,080; Instant 169/339/749/1,499/2,999. Promos: £70K-tier 1-Step €399, 2-Step €439. "The Fee is stated in EUR" (GTC 3.7) | VERIFIED (EUR) | EUR × 0.8446 | GBP checkout price UNKNOWN (ASSUMED conversion) |
| **US100.cash costs** | Commission 0 (SYM feed); **spread not published** | Commission VERIFIED; spread UNKNOWN | 0.025 R assumed | ⚠ **Material UNKNOWN** (the measurement gate) |

## Consequences for the rankings

1. **No FTMO product is removed.** Every material contract rule needed to *simulate* the products is VERIFIED.
2. **Every FTMO product carries two material UNKNOWNs**, besides the unmeasured spread:
   - the **unpublished funded-account contract**, i.e. the grounds for refusing a Reward;
   - a **discretionary conduct regime** that names "account rolling" and "analogous to gambling".
   
   Under the directive's own rule (§4), **no FTMO product may receive an unconditional recommendation.**
3. **Not re-checked in this audit,** and they stay out of the verified commercial rankings as before:
   - the futures firms;
   - Lucid (price UNKNOWN);
   - QT Instant (rules CONFLICTING);
   - FundedNext Rapid (availability CONFLICTING).
   
   The audit makes no new claim about them.
4. **Model corrections adopted in the audit's "corrected" model:**
   - whole-profit withdrawal (no `keep_room`);
   - the 0.7% currency adjustment;
   - the $20 minimum (already present).

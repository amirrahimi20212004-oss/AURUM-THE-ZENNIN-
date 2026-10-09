# ruff: noqa: RUF001
"""P903 — generate the evidence document from mechanisms.py and design.py."""
import sys
from pathlib import Path

sys.path.insert(0, "apps/core/scripts/research/p903")
import design as D  # noqa: N812
import mechanisms as M  # noqa: N812

OUT = Path("docs/evidence/p903/00-forced-flow.md")
DISCRIMINATING = ("P2_asymmetry", "P1_cycle", "P2_incremental",
                  "P2_cross_index", "P3_timing", "P6_pressure")

HEAD = """# P903 — Dealer Flow & Leveraged-ETF Rebalancing Investigation

**Question.** Which forced-flow mechanism is the single highest-value
research direction for a validated edge that can eventually generate
funded-account payouts?

**Answer. Leveraged and inverse ETF daily rebalancing, measured where
it lands: the last 30 minutes of the US equity session in ES, NQ, SPY,
QQQ, IWM and DIA.**

- **Research value:** 0.0705, about three times the next mechanism.
- **Why it ranks first:**
  - It is the only mechanism whose forced trade is exact arithmetic:
    AUM × L(L−1) × the day's return.
  - It trades into the close, so it fits the intraday-only futures firms.
  - Every primary prediction can be tested on data Aurum already owns.
- **Required discipline:** dealer-gamma hedging and vol-control
  rebalancing predict the *same* price pattern, so the three are
  pre-registered as **one study with mechanism-discriminating
  predictions**. A positive result that cannot say *which* forced
  participant paid would not be a validated edge.

**What this milestone did and did not do.** Nothing was measured,
backtested or optimised, and no entry was designed. It produced:

1. an inventory of 16 mechanisms;
2. a tradeability filter;
3. falsifiable predictions;
4. a pre-registration (`p903/design.py`), **committed before any
   measurement** at `c6e6cc3`;
5. a research-value ranking computed by `p903/mechanisms.py`.

**What Aurum's data can test, checked in this milestone.**

| Data | Coverage | Volume |
|---|---|---|
| ES, NQ, GC, SI futures, 5-minute | 2008–2026 | — |
| ES, NQ, GC, SI futures, 1-minute | 2016–2026 | yes |
| SPY, QQQ, IWM, DIA, TQQQ, SOXL, TLT, GLD, SLV + 7 ETFs, 5-minute | 2008–2026 | **yes** |
| US2000/USD, US30/USD (RTY, YM exposure) CFDs | 2016–2026 | — |
| One-second tape | 2025–2026, 09:25–12:15 and 11:00–16:00 ET subsets | — |

**Not held:**

- options open interest;
- LETF shares outstanding / AUM;
- closing-auction imbalance feeds;
- fund-flow data;
- earnings calendars;
- VIX futures;
- RTY / YM futures (IWM and DIA stand in).

*Citations are from the literature as recalled and are flagged
"to verify" where uncertain. None is relied on for a number.*

---

## Deliverable 1 — Mechanism inventory
"""

COVER = """**Coverage of the brief's categories:**

| Brief category | Mechanism(s) |
|---|---|
| A — leveraged ETF rebalancing | A1 |
| B — dealer gamma hedging | B1, B2 |
| C — dealer delta hedging | C1 |
| D — volatility-control funds | D1 |
| E — risk-parity rebalancing | E1 |
| F — CTA trend-following flows | F1 |
| G — index reconstitution | G1 |
| H — quarter-end rebalancing | H1, H2 |
| I — option expiration | I1 |
| J — other forced flows | J1–J5 |

**Asset coverage:**

| Instrument | How it is tested |
|---|---|
| ES, NQ | owned futures |
| SPY, QQQ | owned ETFs |
| RTY | IWM (2008+) and US2000/USD CFD (2016+) |
| YM | DIA (2008+) and US30/USD CFD (2016+) |

---

## Deliverable 2 — Tradeability filter

| Removed | Reason |
|---|---|"""

SHORT = """
B2 (0DTE gamma) is **folded into B1** as a regime prediction: four years
of history cannot stand alone.

**Shortlist (8 mechanisms, plus E1 tracked below the cut):**

| # | Mechanism | Futures prop firms (intraday only) | FTMO | FundedNext | Retail |
|---|---|---|---|---|---|
| A1 | LETF rebalancing | **yes** — trades into the close | yes (index CFDs) | yes (MES/MNQ) | yes |
| B1 | Dealer gamma | **yes** | yes | yes | yes |
| D1 | Vol-control | **yes** at the close; multi-day part no | yes | partly | yes |
| H2 | Month-end liquidity | partly (close window) | yes | partly | yes |
| I1 | Option expiration | partly (volatility, not direction) | yes | partly | yes |
| F1 | CTA flows | next-session only | yes | partly | yes |
| H1 | Balanced-fund rebalancing | no (two-asset, multi-day) | partly | no | yes |
| G1 | Index reconstitution | close only, ~5 days a year | yes | partly | yes |

---

## Deliverable 3 — Testable predictions

Each prediction is falsifiable and pre-registered with its direction in
`design.py`. Predictions marked **discriminating** tell this mechanism
apart from the others that share its price signature.
"""

DISC_TABLE = """**How the three close-window mechanisms are told apart:**

| Observation | A1 (LETF) predicts | B1 (gamma) predicts | D1 (vol-control) predicts |
|---|---|---|---|
| Up days vs down days | symmetric | stronger on down days | depends on Δσ, not on the day's sign |
| Days before vs after monthly expiry | no difference | weaker before expiry (pinning) | no difference |
| Yesterday's volatility change, holding today's move fixed | no effect | no effect | negative effect |
| Nasdaq vs S&P intensity | Nasdaq stronger (larger LETF complex relative to index) | depends on option open interest | S&P stronger (vol-control funds hold mostly S&P) |
| Next morning | partial reversal (price pressure) | partial reversal | continuation over days |
| Gold and silver | none | none | none |

---

## Deliverable 4 — Validation design (pre-registered)

**Common to every mechanism:**

| Element | Registration |
|---|---|"""

ROW = {
    "A1": ("6", "quintiles of trailing \\|r(day)\\|; AUM form once acquired", "midday window; date permutation", "GC, SI, GLD, SLV, TLT", "CFDs 2016+", "validation + holdout, CFD transfer"),
    "B1": ("6 contrasts", "expiry-cycle position; open interest (deferred)", "date permutation", "GC, SI", "Nasdaq ↔ S&P complex", "validation + holdout"),
    "D1": ("6", "quintiles of trailing \\|Δσ\\|", "date permutation", "GC, SI, TLT", "CFDs 2016+", "validation + holdout"),
    "H2": ("12", "quarter- and year-end vs other months", "date permutation (months)", "GC, SI", "CFDs", "validation + holdout"),
    "I1": ("12", "quarterly vs monthly expiry", "matched non-expiry weekdays", "GC, SI", "CFDs", "validation + holdout"),
    "F1": ("6", "number of signals flipping", "date-shifted flips", "—", "GC, SI (CTAs trade them)", "validation + holdout"),
    "H1": ("2", "quarter vs month", "GLD−TLT", "—", "QQQ−TLT", "validation + holdout"),
    "G1": ("0 (informational)", "—", "—", "—", "—", "unpowered: ~18 events"),
}

WHY = """
**Why the scores fall where they do.**

* **Validation probability is governed by event count.**
  - A1, B1 and D1 produce a signal every session: about 2,250 discovery
    days.
  - H2 and I1 produce one a month: about 108 discovery clusters, barely
    above the guard.
  - H1's quarterly form and G1 fall below the guard entirely.
  - Frequency is not a preference here; it is the arithmetic of power
    (P902: years needed = (t ÷ Sharpe)²).
* **Repeat-payout probability is governed by frequency and venue.** A
  daily, intraday mechanism fits the P900 futures-firm playbook. A
  monthly one cannot keep a funded account alive between events.
* **A1's edge probability is the highest because its forced trade is
  the most certain.** The trade's size is arithmetic, not an estimate.
  The open question is only whether it moves price after offsetting
  flows (the Ivanov & Lenkey criticism).

---

## Deliverable 6 — Final decision
"""

DEC = {
    "A1": ("The forced trade is exact arithmetic, every session, into the close. All primary predictions are testable on owned data. It discriminates itself from gamma and vol-control by symmetry, the expiry cycle and the cross-index ordering. It fits the futures-firm playbook (MES/MNQ, flat at the close).",
           "No positive slope in ES/NQ on discovery. Or the slope is asymmetric (stronger on down days: gamma, not LETF). Or it is absorbed by Δσ (vol-control). Or GC/SI show the same slope (generic close momentum, no forced participant). Or the close-window effect does not exceed one measured round trip.",
           "Owned: ES/NQ 5m + 1m, SPY/QQQ/IWM/DIA 5m with volume, GC/SI/GLD/SLV/TLT controls. To acquire: daily LETF shares outstanding × NAV (public issuer data) for P2 confirmation and P5's AUM form.",
           "1–2 weeks: pipeline placebo first (2–3 days), primary and discriminating cells (3–4 days), AUM acquisition and P5 (2–4 days)."),
    "B1": ("Strong peer-reviewed evidence that hedging demand drives intraday momentum. Shares A1's harness, so it costs little extra. The asymmetry and expiry-cycle contrasts are cheap and decisive.",
           "Without open-interest data the gamma sign is unobserved, so only contrasts are testable. If the contrasts are null, B1 cannot be told apart from noise. 0DTE history is too short to stand alone.",
           "Owned for P1–P3 (calendar from dates); CBOE open interest (paid) for P4.",
           "+1 week on top of A1; +2–3 weeks if open-interest data is bought."),
    "D1": ("Mechanical rule (exposure ∝ 1/σ), signal computable from owned prices, daily. P2 (incremental to A1) is the cleanest separation test in the programme.",
           "AUM unobserved and practitioner-sourced. If Δσ adds nothing once r(day) is held fixed, D1 is not separately real. The multi-day part does not fit intraday-only firms.",
           "Owned.", "~1 week, sharing the A1 harness."),
    "H2": ("Peer-reviewed mechanism (institutional cash needs) and owned data.",
           "~108 discovery clusters, barely above the guard. Turn-of-month is among the most-mined calendar effects. A multi-day window fits futures firms only through the close window.",
           "Owned.", "~1 week."),
    "I1": ("Calendar computable; pinning is documented for single stocks.",
           "Index-level pinning is weak. Its cleanest prediction is about volatility, not direction, which is hard to monetise at a futures firm.",
           "Owned.", "~1 week."),
}

TAIL = """**Execution note.** A1, B1 and D1 share one predictor window, one
target window and one harness. They are run as **one study** of about
three weeks, so that a positive close-window result is attributed to a
forced participant rather than reported as "close momentum".

**Relation to P902.** P902 put this direction's payout-engine
probability at about 0.08. With the venue fit now set at 0.95 and repeat
payouts at 0.55 it is 0.071. It remains the largest on the list, and
it remains small: the honest expectation is that the study ends in a
clean, informative negative. A clean negative is still worth having:
it closes the forced-flow family with the same rigour P834 closed ORB.

---

## Reproduction

```
apps/core/scripts/research/p903/mechanisms.py   inventory, filter, scores, research value, ranking
apps/core/scripts/research/p903/design.py       the pre-registration (committed c6e6cc3, before any measurement)
apps/core/scripts/research/p903/writeup.py      generates this document
```
"""


def main():
    out = [HEAD]
    w = out.append
    for k, v in M.INVENTORY.items():
        n, desc, rat, who, assets, dirn, timing, ev, crit, refs = v
        w(f"### {k}. {n}\n\n| | |\n|---|---|")
        for lab, val in (("Description", desc), ("Economic rationale", rat),
                         ("Forced participant", who),
                         ("Assets affected", assets),
                         ("Direction of flow", dirn), ("Timing", timing),
                         ("Evidence quality", ev), ("Known criticisms", crit),
                         ("Key references", refs)):
            w(f"| {lab} | {val} |")
        w("")
    w(COVER)
    for k, r in M.FILTERED.items():
        w(f"| {k}. {M.INVENTORY[k][0]} | {r} |")
    w(SHORT)
    for k in (*D.ORDER, "G1"):
        m = D.MECHANISMS[k]
        w(f"### {k}. {m['name']}\n\n*Primary:* {m['primary']}\n")
        for pk, pv in m.get("predictions", {}).items():
            tag = " **(discriminating)**" if pk in DISCRIMINATING else ""
            w(f"* **{pk}**{tag}: {pv}")
        if "negative_controls" in m:
            w(f"* **Negative controls:** {m['negative_controls']}")
        w("")
    w(DISC_TABLE)
    s = D.SPLITS
    w(f"| Splits | discovery {s['discovery'][0]}–{s['discovery'][1]}; "
      f"validation {s['validation'][0]}–{s['validation'][1]}; holdout "
      f"{s['holdout'][0]}+. {D.SPLIT_RULE} |")
    i = D.INSTRUMENTS
    w(f"| Instruments | primary {', '.join(i['primary'])}. {i['note']} |")
    w(f"| Transfer | {', '.join(i['transfer'])} — {i['transfer_note']} |")
    w(f"| Negative controls | {', '.join(i['negative_controls'])} — "
      f"{i['negative_note']} |")
    w(f"| Resolution check | {i['resolution_note']} |")
    w(f"| Leakage | {D.SEPARATION}; trailing percentiles only; early-close "
      "days detected from the tape and windows shifted to the actual "
      "close |")
    n = D.NULL
    w(f"| Null | {n['method']}; {n['replicates']} replicates, seed "
      f"{n['seed']}; statistic: {n['statistic']} |")
    w(f"| Cluster guard | at least {n['min_clusters']} session dates per "
      "cell |")
    w(f"| Pipeline placebo | {D.PIPELINE_PLACEBO['rule']} |")
    w(f"| Friction | {D.FRICTION['source']}. Hurdle: "
      f"{D.FRICTION['hurdle']} |")
    w(f"| Global family | {D.GLOBAL_FAMILY} — **{D.GLOBAL_FAMILY_SIZE} "
      "primary cells** |")
    w("\n**Pass criteria — all seven required for a mechanism to be "
      "called validated:**\n")
    for p in D.PASS:
        w(p)
    w("\n**Per mechanism:**\n\n| Mechanism | Primary cells (family) | "
      "Dose-response test | Placebo | Negative control | Transfer | "
      "Out-of-sample |\n|---|---|---|---|---|---|---|")
    for k, r in ROW.items():
        w(f"| {k}. {D.MECHANISMS[k]['name']} | " + " | ".join(r) + " |")
    w("\n---\n\n## Deliverable 5 — Capital-acquisition score\n\n"
      "Research value = P(edge) × P(validation) × P(tradeability) × "
      "P(capital-acquisition fit), where:\n\n"
      "- P(tradeability) = P(survives friction) × P(fits futures prop "
      "firms);\n"
      "- P(capital-acquisition fit) = P(repeat payouts | validated).\n\n"
      "\"Now\" multiplies by P(testable immediately with owned data). "
      "Every input is a judgement; the products and ranking are "
      "computed.\n\n| Rank | Mechanism | P(edge) | P(friction) | "
      "P(validation) | P(prop fit) | P(repeat payouts) | P(test now) | "
      "**Research value** | Value now |\n"
      "|---|---|---|---|---|---|---|---|---|---|")
    for r, k in enumerate(M.RANKED, 1):
        e, f, v, pf, rep, imm = M.P[k]
        w(f"| {r} | {k}. {M.INVENTORY[k][0]} | {e:.2f} | {f:.2f} | "
          f"{v:.2f} | {pf:.2f} | {rep:.2f} | {imm:.2f} | "
          f"**{M.research_value(k):.4f}** | {M.research_value_now(k):.4f} |")
    w(WHY)
    for title, ks in (("TOP 1", M.RANKED[:1]), ("TOP 3", M.RANKED[:3]),
                      ("TOP 5", M.RANKED[:5])):
        w(f"**{title}:** " + ", ".join(f"{k}. {M.INVENTORY[k][0]}"
                                     for k in ks) + "\n")
    for r, k in enumerate(M.RANKED[:5], 1):
        a, b, c, d = DEC[k]
        e, f, v, pf, rep, _ = M.P[k]
        w(f"### {r}. {k} — {M.INVENTORY[k][0]}\n")
        w(f"* **Why it ranks here:** {a}")
        w(f"* **What could invalidate it:** {b}")
        w(f"* **Required datasets:** {c}")
        w(f"* **Estimated research duration:** {d}")
        w(f"* **P(becomes a genuine payout engine):** "
          f"{e * f * v * pf * rep:.3f} = {e:.2f} × {f:.2f} × {v:.2f} × "
          f"{pf:.2f} × {rep:.2f} (edge × friction × validation × prop fit "
          "× repeat payouts)\n")
    w(TAIL)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("\n".join(out))
    print(OUT, len("\n".join(out)) // 1024, "KB")


if __name__ == "__main__":
    main()

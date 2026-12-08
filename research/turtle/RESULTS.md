# Original Turtle Trading Rules — Results

**Verdict: NOT SUPPORTED for System 1 and System 2.**
Research only; nothing here is a recommendation to trade.

## What was tested

The original 1983 Turtle rules (Faith's write-up), frozen in `PREREGISTRATION.md` before any
market return was computed:

- System 1 (20-day breakout, 10-day exit, skip-after-winner with 55-day failsafe);
- System 2 (55-day breakout, 20-day exit);
- 2N stops, ½N pyramiding to 4 units, 1% of equity per N per unit, portfolio unit limits.

Universe: 25 near-24-hour futures (equity index, Treasury, metal, energy, currency), daily
LSE data 2016-12 → 2026-12 (the free plan's full history). DEV 2017–2021, HOLDOUT 2022–2026,
costs C1 = 0.03N and C2 = 0.10N per side.

## Amendments (all disclosed in `PREREGISTRATION.md`)

- **A1, before any data:** a realistic same-day order rule replaced one that stopped out almost
  every entry. It was found by the synthetic tests.
- **A2, after DEV, before the holdout:**
  - When the stop and the channel exit were both hit on the same day, the as-registered rule
    filled at the *worse* level. That fill is impossible, because a falling price reaches the
    exit first. Found by tracing DOW.F on 2018-02-05.
  - A2 fills at the level reached first.
  - Safeguard: a system must pass under both engines. Both are kept (`turtle_bt.py` and
    `turtle_bt_asregistered.py`, the latter byte-identical to the frozen hash `8fc0536e…`).

## Decision table (PRIMARY universe, C1 costs)

| System | DEV Sharpe (A2 / as-reg) | DEV gate | HOLDOUT monthly t (A2 / as-reg) | one-sided p (A2 / as-reg) | HOLDOUT CAGR C2 | Verdict |
|---|---|---|---|---|---|---|
| S1 | +0.23 / +0.04 | pass | +0.13 / −0.29 | 0.447 / 0.612 | −67.5% | NOT SUPPORTED |
| S2 | −0.06 / −0.23 | **fail** | −0.32 / −0.54 | 0.624 / 0.705 | −72.5% | NOT SUPPORTED |

Required for SUPPORTED: p < 0.025 (Bonferroni), C2 CAGR > 0 and DEV Sharpe > 0, under both
engines. Nothing comes close.

## Descriptive figures (A2 engine, C1)

| Run | CAGR | Ann. vol | Sharpe | Max DD | Trades | Win rate |
|---|---|---|---|---|---|---|
| S1 DEV | −24.2% | 100% | +0.23 | −92% | 620 | 25% |
| S1 HOLDOUT | −34.2% | 113% | +0.24 | −94% | 640 | 24% |
| S2 DEV | −50.7% | 110% | −0.06 | −97% | 423 | 21% |
| S2 HOLDOUT | −51.2% | 118% | +0.03 | −99.5% | 453 | 19% |
| S1 full 2017–2026 | −29.8% | 107% | +0.23 | −99.3% | 1263 | 24% |
| S2 full 2017–2026 | −50.8% | 114% | −0.01 | −99.9% | 875 | 20% |

Per-year returns:

| System | 2017 | 2018 | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|---|---|---|---|
| S1 | −14% | +70% | +11% | −65% | −53% | −35% | −35% | +196% | −79% | −52% |
| S2 | −69% | −26% | −14% | −53% | −64% | −8% | −63% | −18% | −67% | −69% |

(Holdout years start from a fresh book in 2022, so S1 2022 is −35% there; it is −39% inside the
continuous full run.)

## Why it fails: leverage, not only edge

- **Exposure.** The original rule risks 1% of equity per N per unit, allows up to 12 units, and
  never trails the 2N stop. A position's real exposure is therefore its distance to the channel
  exit, often 4–8N. The result is about **100–120% annualized volatility**.
- **Volatility drag.** At that volatility a near-zero edge compounds to ruin: CAGR ≈ Sharpe·σ − σ²/2.
  At σ = 1.1 and Sharpe 0.23 that is about −35% a year, which is what we see.
- **2022 example.** System 2 caught the 2022 trends: equity went 1.0 → **4.1 by 2022-05-06**. It then
  gave everything back and ended the year at 0.92. System 1 went 1.0 → 1.54 (March 2022) → 0.65.
- **Win rate.** 19–25% of trades are winners, as is typical for trend following. That needs large
  winners to pay for many small losses, and over 2017–2026 the winners were not large enough.
- **Edge size.** The underlying daily Sharpe is about +0.2 for S1 and about 0 for S2, before
  leverage drag. Even at a sane 15% volatility, a Sharpe of 0.2 would be worth only about
  +2% a year, and it is not statistically distinguishable from zero here.

Group P&L (in equity units, summed over trades; comparable only within one run):
- Rates and yen were the consistent contributors.
- Equity indices, European currencies and (in the holdout) precious metals and commodity
  currencies lost most.

## Sensitivity (descriptive, run after the holdout)

| Variant | S1 full Sharpe / CAGR | S2 full Sharpe / CAGR |
|---|---|---|
| Primary (roll threshold 0.25 ATR) | +0.23 / −29.8% | −0.01 / −50.8% |
| Roll threshold 0.5 ATR | +0.33 / −21.5% | −0.03 / −52.0% |
| No roll adjustment | +0.32 / −21.7% | +0.09 / −40.2% |
| + grains & livestock (30 markets) | +0.05 / −45.2% | −0.32 / −70.1% |
| C2 costs (0.10N per side) | −0.28 / −64.0% | −0.39 / −73.1% |

No variant changes the conclusion.

## Validity caveats

- **Roll handling.** LSE futures are unadjusted front-month chains with no contract IDs.
  - Rolls were inferred from open-vs-previous-close gaps.
  - Detected rolls per year are roughly right for indices, rates and FX (5–9 against about
    4 expected, so some real gaps are removed). They are low for energy (crude 7.7 against 12)
    and high for natural gas (25).
  - Results are similar with no adjustment at all, so this is not what drives the verdict.
- **Only 10 years of data.** The free plan starts 2016-12. Classic Turtle results came from the
  1970s–80s, a regime with much stronger and longer commodity trends.
  - Testing 2009–2016 (including the earlier FX follow-up I suggested) needs the paid LSE plan.
    It was not purchased.
- **Daily bars only.** Intraday order is inferred (amendment A1).
- **Modelling simplifications.** Fractional contracts, no margin or interest, and daily
  mark-to-market sizing instead of the original notional-equity drawdown cuts (which would have
  reduced position sizes during drawdowns).

## Files

| File | Contents |
|---|---|
| `PREREGISTRATION.md` | Pre-registration with amendments A1 and A2; hash chain in `FREEZE_SHA256SUMS*` |
| `DATA_SHA256SUMS` | Hashes of the 30 raw daily files (kept outside the repository) |
| `turtle_bt.py` | A2 engine |
| `turtle_bt_asregistered.py` | As-registered engine |
| `test_turtle.py` | 9 synthetic tests |
| `results_*.json`, `curve_*.csv` | DEV, holdout (both engines), sensitivity and full-period equity curves |

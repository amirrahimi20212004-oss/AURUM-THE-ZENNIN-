# Aurum Research 03 — evidence map

Every figure the episode shows or speaks, with its source: BARAR-ZENIN at `e6dded9dd3cd1d7c5a5b2a855aa38317a0bf295b`. `scripts/evidence.py --check` re-reads them all (QA check 12). A row is matched by its content, never its line number, and milestone 001 must state the same drawdowns.

| claim | shown | what | source / derivation |
|---|---|---|---|
| `crypto_days` | 2,785 | crypto daily bars | e6dded9dd3cd1d7c5a5b2a855aa38317a0bf295b:research-notes/findings.md#L18 |
| `crypto_years` | 2019–2026 | crypto period | e6dded9dd3cd1d7c5a5b2a855aa38317a0bf295b:research-notes/findings.md#L18 |
| `crypto_first` | 2019 | first crypto year | e6dded9dd3cd1d7c5a5b2a855aa38317a0bf295b:research-notes/findings.md#L18 |
| `crypto_last` | 2026 | last crypto year | e6dded9dd3cd1d7c5a5b2a855aa38317a0bf295b:research-notes/findings.md#L18 |
| `fx_days` | 2,974 | FX daily bars | e6dded9dd3cd1d7c5a5b2a855aa38317a0bf295b:research-notes/findings.md#L27 |
| `fx_years` | 2015–2026 | FX period | e6dded9dd3cd1d7c5a5b2a855aa38317a0bf295b:research-notes/findings.md#L27 |
| `cost_low` | 5¢ | trading cost, basis points (5 bp of $100 is 5 cents) | e6dded9dd3cd1d7c5a5b2a855aa38317a0bf295b:research-notes/findings.md#L20 |
| `cost_high` | 20¢ | trading cost, basis points (20 bp of $100 is 20 cents) | e6dded9dd3cd1d7c5a5b2a855aa38317a0bf295b:research-notes/findings.md#L20 |
| `usd_100` | $100 | the $100 that cents are quoted against | derived: unit: 1 bp of $100 is 1 cent |
| `c_null_lo` | 0.57 | crypto Sharpe, random-walk (null), at 5 bp | e6dded9dd3cd1d7c5a5b2a855aa38317a0bf295b:research-notes/findings.md#L22 |
| `c_null_hi` | 0.57 | crypto Sharpe, random-walk (null), at 20 bp | e6dded9dd3cd1d7c5a5b2a855aa38317a0bf295b:research-notes/findings.md#L22 |
| `c_ewma_lo` | 0.57 | crypto Sharpe, EWMA, at 5 bp | e6dded9dd3cd1d7c5a5b2a855aa38317a0bf295b:research-notes/findings.md#L23 |
| `c_ewma_hi` | 0.57 | crypto Sharpe, EWMA, at 20 bp | e6dded9dd3cd1d7c5a5b2a855aa38317a0bf295b:research-notes/findings.md#L23 |
| `c_mom_lo` | 0.63 | crypto Sharpe, ts-momentum, at 5 bp | e6dded9dd3cd1d7c5a5b2a855aa38317a0bf295b:research-notes/findings.md#L24 |
| `c_mom_hi` | 0.57 | crypto Sharpe, ts-momentum, at 20 bp | e6dded9dd3cd1d7c5a5b2a855aa38317a0bf295b:research-notes/findings.md#L24 |
| `c_bh_lo` | 0.75 | crypto Sharpe, buy & hold, at 5 bp | e6dded9dd3cd1d7c5a5b2a855aa38317a0bf295b:research-notes/findings.md#L25 |
| `c_bh_hi` | 0.75 | crypto Sharpe, buy & hold, at 20 bp | e6dded9dd3cd1d7c5a5b2a855aa38317a0bf295b:research-notes/findings.md#L25 |
| `f_null_hi` | −0.44 | FX Sharpe, random-walk (null), at 20 bp | e6dded9dd3cd1d7c5a5b2a855aa38317a0bf295b:research-notes/findings.md#L31 |
| `f_ewma_hi` | −0.41 | FX Sharpe, EWMA, at 20 bp | e6dded9dd3cd1d7c5a5b2a855aa38317a0bf295b:research-notes/findings.md#L32 |
| `f_mom_hi` | −0.41 | FX Sharpe, ts-momentum, at 20 bp | e6dded9dd3cd1d7c5a5b2a855aa38317a0bf295b:research-notes/findings.md#L33 |
| `f_carry_hi` | −0.39 | FX Sharpe, carry, at 20 bp | e6dded9dd3cd1d7c5a5b2a855aa38317a0bf295b:research-notes/findings.md#L34 |
| `f_bh_hi` | −0.25 | FX Sharpe, buy & hold, at 20 bp | e6dded9dd3cd1d7c5a5b2a855aa38317a0bf295b:research-notes/findings.md#L35 |
| `n_ideas` | 3 | return signals tested against the null (EWMA, momentum, carry) | derived: EWMA, ts-momentum and carry rows of the two scoreboards |
| `verdict` | NOTHING HAS BEATEN BUY-AND-HOLD | the scoreboard's verdict | e6dded9dd3cd1d7c5a5b2a855aa38317a0bf295b:research-notes/findings.md#L39 |
| `w1_years` | 2019–2022 | window 1 | e6dded9dd3cd1d7c5a5b2a855aa38317a0bf295b:research-notes/findings.md#L56<br>e6dded9dd3cd1d7c5a5b2a855aa38317a0bf295b:research-notes/findings.md#L51 |
| `w1_s_none` | 0.53 | Sharpe without volatility targeting, 2019–2022 | e6dded9dd3cd1d7c5a5b2a855aa38317a0bf295b:research-notes/findings.md#L56 |
| `w1_s_vt` | 0.57 | Sharpe with volatility targeting (EWMA), 2019–2022 | e6dded9dd3cd1d7c5a5b2a855aa38317a0bf295b:research-notes/findings.md#L56 |
| `w1_dd_none` | 79% | max drawdown without volatility targeting, 2019–2022 | e6dded9dd3cd1d7c5a5b2a855aa38317a0bf295b:research-notes/findings.md#L56 |
| `w1_dd_vt` | 30% | max drawdown with volatility targeting (EWMA), 2019–2022 | e6dded9dd3cd1d7c5a5b2a855aa38317a0bf295b:research-notes/findings.md#L56<br>e6dded9dd3cd1d7c5a5b2a855aa38317a0bf295b:docs/milestones/001-foundation-and-first-evidence.md#L90 |
| `w2_years` | 2022–2026 | window 2 | e6dded9dd3cd1d7c5a5b2a855aa38317a0bf295b:research-notes/findings.md#L57<br>e6dded9dd3cd1d7c5a5b2a855aa38317a0bf295b:research-notes/findings.md#L51 |
| `w2_s_none` | 0.49 | Sharpe without volatility targeting, 2022–2026 | e6dded9dd3cd1d7c5a5b2a855aa38317a0bf295b:research-notes/findings.md#L57 |
| `w2_s_vt` | 0.36 | Sharpe with volatility targeting (EWMA), 2022–2026 | e6dded9dd3cd1d7c5a5b2a855aa38317a0bf295b:research-notes/findings.md#L57 |
| `w2_dd_none` | 60% | max drawdown without volatility targeting, 2022–2026 | e6dded9dd3cd1d7c5a5b2a855aa38317a0bf295b:research-notes/findings.md#L57 |
| `w2_dd_vt` | 34% | max drawdown with volatility targeting (EWMA), 2022–2026 | e6dded9dd3cd1d7c5a5b2a855aa38317a0bf295b:research-notes/findings.md#L57<br>e6dded9dd3cd1d7c5a5b2a855aa38317a0bf295b:docs/milestones/001-foundation-and-first-evidence.md#L90 |

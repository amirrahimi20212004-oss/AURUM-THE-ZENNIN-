# Aurum Research 08 — evidence map

Every figure the episode shows or speaks, with its source at `e6dded9dd3cd1d7c5a5b2a855aa38317a0bf295b`. `scripts/evidence.py --check` re-reads them all (QA check 12). Tables are matched by row content, JSON by pointer.

| claim | shown | what | source / derivation |
|---|---|---|---|
| `fx_years` | 2015–2026 | FX period | e6dded9dd3cd1d7c5a5b2a855aa38317a0bf295b:research-notes/findings.md#L27 |
| `f_null_hi` | −0.44 | FX Sharpe, random-walk (null), at 20 bp | e6dded9dd3cd1d7c5a5b2a855aa38317a0bf295b:research-notes/findings.md#L31 |
| `f_carry_hi` | −0.39 | FX Sharpe, carry, at 20 bp | e6dded9dd3cd1d7c5a5b2a855aa38317a0bf295b:research-notes/findings.md#L34 |
| `f_bh_hi` | −0.25 | FX Sharpe, buy & hold, at 20 bp | e6dded9dd3cd1d7c5a5b2a855aa38317a0bf295b:research-notes/findings.md#L35 |
| `carry_edge` | +0.046 | carry's edge over the random-walk null, FX, 20 bp | e6dded9dd3cd1d7c5a5b2a855aa38317a0bf295b:research-notes/findings.md#L34 |
| `n_pairs` | 6 | FX pairs in the carry test, all quoted against USD | e6dded9dd3cd1d7c5a5b2a855aa38317a0bf295b:research-notes/findings.md#L76 |
| `real_books` | 20+ | instruments a real carry book runs | e6dded9dd3cd1d7c5a5b2a855aa38317a0bf295b:research-notes/findings.md#L79 |
| `diff_range` | 0–2.5% | interest-rate differentials, annualised | e6dded9dd3cd1d7c5a5b2a855aa38317a0bf295b:research-notes/findings.md#L82 |
| `vol_range` | 8–10% | FX volatility, annualised | e6dded9dd3cd1d7c5a5b2a855aa38317a0bf295b:research-notes/findings.md#L83 |
| `next_pairs` | 24 | pairs in the open (not yet run) carry experiment, crosses included | e6dded9dd3cd1d7c5a5b2a855aa38317a0bf295b:research-notes/findings.md#L86 |

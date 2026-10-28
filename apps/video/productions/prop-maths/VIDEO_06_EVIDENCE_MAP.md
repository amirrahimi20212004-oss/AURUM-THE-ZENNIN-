# Aurum Research 06 — evidence map

Every figure the episode shows or speaks, with its source at `db00d8cc47cb192cf2f742b93d3718bfaebe4394`. `scripts/evidence.py --check` re-reads them all (QA check 12). Tables are matched by row content, JSON by pointer.

| claim | shown | what | source / derivation |
|---|---|---|---|
| `n_sims` | 5,000 | simulated traders per setting | db00d8cc47cb192cf2f742b93d3718bfaebe4394:docs/evidence/p910/risk_audit.json#/config/N |
| `fee` | $579 | challenge fee, US dollars | db00d8cc47cb192cf2f742b93d3718bfaebe4394:docs/evidence/p910/risk_audit.json#/config/fee |
| `account` | $100,000 | the challenge simulated (named in the evidence, not on screen) | db00d8cc47cb192cf2f742b93d3718bfaebe4394:docs/evidence/p910/06-account-rule-and-risk-audit.md#L1 |
| `target` | 10% | profit target, % of the account | db00d8cc47cb192cf2f742b93d3718bfaebe4394:docs/evidence/p910/06-account-rule-and-risk-audit.md#L99 |
| `max_loss` | 10% | maximum loss limit, % of the account | db00d8cc47cb192cf2f742b93d3718bfaebe4394:docs/evidence/p910/06-account-rule-and-risk-audit.md#L28 |
| `daily_loss` | 3% | daily loss limit, % of the account | db00d8cc47cb192cf2f742b93d3718bfaebe4394:docs/evidence/p910/06-account-rule-and-risk-audit.md#L41 |
| `r025_risk` | 0.25% | risk per trade, 0.25% | db00d8cc47cb192cf2f742b93d3718bfaebe4394:docs/evidence/p910/risk_audit.json#/rows/3 |
| `r025_ev` | −$574 | expected net $ per ticket after fees, zero edge, 0.25% | db00d8cc47cb192cf2f742b93d3718bfaebe4394:docs/evidence/p910/risk_audit.json#/rows/3 |
| `r025_loss` | 100% | share of traders who lose money, zero edge, 0.25% | db00d8cc47cb192cf2f742b93d3718bfaebe4394:docs/evidence/p910/risk_audit.json#/rows/3 |
| `r025_open` | 97% | share still short of the target after 12 months, zero edge, 0.25% | db00d8cc47cb192cf2f742b93d3718bfaebe4394:docs/evidence/p910/risk_audit.json#/rows/3 |
| `r025_pass` | 1% | share passing the first evaluation, zero edge, 0.25% | db00d8cc47cb192cf2f742b93d3718bfaebe4394:docs/evidence/p910/risk_audit.json#/rows/3 |
| `r025_paid` | 1% | share with a first payout within 12 months, zero edge, 0.25% | db00d8cc47cb192cf2f742b93d3718bfaebe4394:docs/evidence/p910/risk_audit.json#/rows/3 |
| `r025_p90` | −$579 | the luckiest tenth's net result (p90), zero edge, 0.25% | db00d8cc47cb192cf2f742b93d3718bfaebe4394:docs/evidence/p910/risk_audit.json#/rows/3 |
| `r050_risk` | 0.5% | risk per trade, 0.50% | db00d8cc47cb192cf2f742b93d3718bfaebe4394:docs/evidence/p910/risk_audit.json#/rows/10 |
| `r050_ev` | −$85 | expected net $ per ticket after fees, zero edge, 0.50% | db00d8cc47cb192cf2f742b93d3718bfaebe4394:docs/evidence/p910/risk_audit.json#/rows/10 |
| `r050_loss` | 87% | share of traders who lose money, zero edge, 0.50% | db00d8cc47cb192cf2f742b93d3718bfaebe4394:docs/evidence/p910/risk_audit.json#/rows/10 |
| `r050_open` | 42% | share still short of the target after 12 months, zero edge, 0.50% | db00d8cc47cb192cf2f742b93d3718bfaebe4394:docs/evidence/p910/risk_audit.json#/rows/10 |
| `r050_pass` | 21% | share passing the first evaluation, zero edge, 0.50% | db00d8cc47cb192cf2f742b93d3718bfaebe4394:docs/evidence/p910/risk_audit.json#/rows/10 |
| `r050_paid` | 16% | share with a first payout within 12 months, zero edge, 0.50% | db00d8cc47cb192cf2f742b93d3718bfaebe4394:docs/evidence/p910/risk_audit.json#/rows/10 |
| `r050_p90` | +$1,221 | the luckiest tenth's net result (p90), zero edge, 0.50% | db00d8cc47cb192cf2f742b93d3718bfaebe4394:docs/evidence/p910/risk_audit.json#/rows/10 |
| `r100_risk` | 1% | risk per trade, 1.00% | db00d8cc47cb192cf2f742b93d3718bfaebe4394:docs/evidence/p910/risk_audit.json#/rows/17 |
| `r100_ev` | +$1,861 | expected net $ per ticket after fees, zero edge, 1.00% | db00d8cc47cb192cf2f742b93d3718bfaebe4394:docs/evidence/p910/risk_audit.json#/rows/17 |
| `r100_loss` | 70% | share of traders who lose money, zero edge, 1.00% | db00d8cc47cb192cf2f742b93d3718bfaebe4394:docs/evidence/p910/risk_audit.json#/rows/17 |
| `r100_open` | 0% | share still short of the target after 12 months, zero edge, 1.00% | db00d8cc47cb192cf2f742b93d3718bfaebe4394:docs/evidence/p910/risk_audit.json#/rows/17 |
| `r100_pass` | 38% | share passing the first evaluation, zero edge, 1.00% | db00d8cc47cb192cf2f742b93d3718bfaebe4394:docs/evidence/p910/risk_audit.json#/rows/17 |
| `r100_paid` | 32% | share with a first payout within 12 months, zero edge, 1.00% | db00d8cc47cb192cf2f742b93d3718bfaebe4394:docs/evidence/p910/risk_audit.json#/rows/17 |
| `r100_p90` | +$8,421 | the luckiest tenth's net result (p90), zero edge, 1.00% | db00d8cc47cb192cf2f742b93d3718bfaebe4394:docs/evidence/p910/risk_audit.json#/rows/17 |
| `r140_risk` | 1.4% | risk per trade, 1.40% | db00d8cc47cb192cf2f742b93d3718bfaebe4394:docs/evidence/p910/risk_audit.json#/rows/24 |
| `r140_ev` | +$1,981 | expected net $ per ticket after fees, zero edge, 1.40% | db00d8cc47cb192cf2f742b93d3718bfaebe4394:docs/evidence/p910/risk_audit.json#/rows/24 |
| `r140_loss` | 74% | share of traders who lose money, zero edge, 1.40% | db00d8cc47cb192cf2f742b93d3718bfaebe4394:docs/evidence/p910/risk_audit.json#/rows/24 |
| `r140_open` | 0% | share still short of the target after 12 months, zero edge, 1.40% | db00d8cc47cb192cf2f742b93d3718bfaebe4394:docs/evidence/p910/risk_audit.json#/rows/24 |
| `r140_pass` | 34% | share passing the first evaluation, zero edge, 1.40% | db00d8cc47cb192cf2f742b93d3718bfaebe4394:docs/evidence/p910/risk_audit.json#/rows/24 |
| `r140_paid` | 26% | share with a first payout within 12 months, zero edge, 1.40% | db00d8cc47cb192cf2f742b93d3718bfaebe4394:docs/evidence/p910/risk_audit.json#/rows/24 |
| `r140_p90` | +$9,501 | the luckiest tenth's net result (p90), zero edge, 1.40% | db00d8cc47cb192cf2f742b93d3718bfaebe4394:docs/evidence/p910/risk_audit.json#/rows/24 |
| `r140_lose_n` | 74 | the same, of every 100 traders | derived: round(r140_loss × 100) |
| `r140_neg_ev` | −$301 | expected net $ at 1.4% risk and an edge of −0.10R (a losing trader) | db00d8cc47cb192cf2f742b93d3718bfaebe4394:docs/evidence/p910/risk_audit.json#/rows/21 |
| `ind_pass` | 14% | industry: share of challenge traders who pass (FPFX, 2024) | db00d8cc47cb192cf2f742b93d3718bfaebe4394:docs/evidence/p909/00-capital-acquisition-reality-check.md#L15 |
| `ind_paid` | 7% | industry: share of traders ever paid (FPFX, 2024) | db00d8cc47cb192cf2f742b93d3718bfaebe4394:docs/evidence/p909/00-capital-acquisition-reality-check.md#L15 |
| `no_edge` | NONE MEASURED ABOVE ZERO | no measured net edge above zero in P800-P910 | db00d8cc47cb192cf2f742b93d3718bfaebe4394:docs/evidence/p910/06-account-rule-and-risk-audit.md#L170 |

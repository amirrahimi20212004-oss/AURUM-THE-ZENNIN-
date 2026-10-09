# P911 — Funded-Account Compatibility (secondary gate)

## Status: NOT EVALUATED

The preregistration (section 10) and the brief (§9) allow this
evaluation **only after a strategy survives its research gates**. **No
candidate is a VALIDATED RESEARCH CANDIDATE.**
- H1 is INCONCLUSIVE.
- H2 and H3 are REJECTED.

Running H1's trades through the account simulator would treat an
unestablished edge as known. That is the P906–P910 failure mode: account
geometry dressed as edge. So it is not run.

## What would be required, and what is already known to matter

**1. Account rules.**
- Use the official FTMO 1-Step rules as re-verified in P910:
  - 3% daily loss on equity;
  - 10% end-of-day trailing maximum loss;
  - the Best Day rule;
  - first reward from day 14.
- The later payout cycle is still **UNKNOWN**.

**2. Inputs.**
- Use the strategy's own trade sequence and its correlated losses, not
  an i.i.d. Bernoulli stream.
- H1 trades US500 and US100 on the same days, so the two positions are
  one bet. They must be risk-budgeted together.

**3. Gap-through losses.**
- H1's worst trade lost 3.49 R. At 1% risk per trade, two correlated
  positions both gapping through would cost about 7% in one session.
  That breaches the 3% daily limit.
- A compliant sizing would have to cap joint risk well below the daily
  limit divided by the worst observed loss.

**4. Each probability modelled separately.** Daily breach, maximum-loss
breach, target before failure, Best Day, first payout, repeat payout,
and net EV after fees and retries.

**No paid challenge is recommended, whatever the outcome**, per the
brief and P910's gate.

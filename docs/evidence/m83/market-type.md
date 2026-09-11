# M83 PHASE 3 — MARKET-TYPE PARTITION

The pre-registered question: does the effect survive removing market
structure as an explanation? Two categories exist in Aurum's certified data:

- **24h OTC**, quoted by dealers against no central book: XAU/USD, EUR/USD
- **Exchange-traded**, centrally matched, session-limited: NAS100

Pooling two instruments whose prices differ by four orders of magnitude
(EUR 1.08, NAS100 15,000) cannot be done on the raw feature, because ranks
would encode the instrument rather than the state. The pooled column
therefore uses `distance_from_prev_low / atr`, which is scale-free.
This is the **same feature with the volatility scale divided out**, not a
new one; the per-instrument unpooled ICs in Phase 2 are already scale-free
within instrument and agree with it.

| feature | h | 24h OTC (XAU+EUR) | n | exchange (NAS100) | n | verdict |
|---|---|---|---|---|---|---|
| `distance_from_prev_low` | 3 | **−0.01501** | 506,626 | **+0.00621** | 67,056 | **SIGN-REVERSAL** |
| `distance_from_prev_low` | 12 | **−0.01334** | 506,626 | **+0.00942** | 67,056 | **SIGN-REVERSAL** |
| `distance_from_prev_high` | 3 | −0.01668 | 506,626 | +0.00053 | 67,056 | SIGN-REVERSAL |
| `distance_from_prev_high` | 12 | −0.01486 | 506,626 | +0.00592 | 67,056 | SIGN-REVERSAL |
| `candle_return` | 3 | −0.01268 | 506,626 | +0.00015 | 67,056 | SIGN-REVERSAL |
| `candle_return` | 12 | −0.01017 | 506,626 | +0.00430 | 67,056 | SIGN-REVERSAL |

## The finding that removes the alternative reading

NAS100's **raw** IC is negative (−0.00349 at h=3, −0.00705 at h=12), which
in Phase 2 looked like weak-but-preserved replication. Dividing the same
feature by ATR on the same rows flips it positive (+0.00621, +0.00942).

| instrument | raw IC h=3 | ATR-norm h=3 | raw IC h=12 | ATR-norm h=12 | flips? |
|---|---|---|---|---|---|
| XAU/USD | −0.01359 | −0.01502 | −0.01124 | −0.01218 | no |
| EUR/USD | −0.01365 | −0.01383 | −0.01351 | −0.01287 | no |
| **NAS100** | **−0.00349** | **+0.00621** | **−0.00705** | **+0.00942** | **yes, both** |

On the two OTC instruments the sign is invariant to the volatility scale and
the magnitude *increases* slightly when scale is removed — the relationship
is a property of the state. On NAS100 the sign is a property of the
divisor. NAS100's apparent sign preservation at the full-corpus level was
therefore carried by the price/volatility scale, not by the state, and
cannot be counted as replication.

## Verdict

Market-type removal: **FAILED**, and failed categorically rather than
marginally. Removing exactly one dependency — the OTC quote process —
does not weaken the effect, it **reverses** it at both pre-registered
horizons. Under the pre-registered scale this is the Grade F condition
("disappears after removing one dependency"), not merely the Grade D
condition.

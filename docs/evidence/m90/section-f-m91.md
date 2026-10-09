# SECTION F — M91 RECOMMENDATION

> ## **M91 — The Two-State Cost Model, and What Drives the Wide Regime**

## What M90 established that changes the question

M90 set out to replace a constant with a distribution. It did — and found that
**a distribution is also the wrong object**. XAU/USD spread is bimodal:

```
median 0.60   p75 0.64   p90 0.90   |   p95 2.75   p99 2.95   max 3.01
                                    ^
                     the distribution has a gap here, not a tail
```

Between p90 and p95 the cost triples. That is two regimes, and the entire wide
regime fell inside one month of a four-month sample.

**So the deliverable is not a number and not a percentile table. It is a
two-state model plus a rule for which state you are in.** M90 measured the
states; M91 should measure what predicts occupancy.

## The study

**Question.** What determines whether the market is quoting in the normal
regime (~0.60) or the wide regime (~2.75)?

**This is a participant-behaviour question, and it is the first one Aurum can
ask with a clean measurement on both sides.** Dealers choose the spread. Wide
quoting is the observable trace of a dealer deciding that inventory or
adverse-selection risk has risen. M90 shows that decision is discrete rather
than continuous, which is itself a finding about how dealers behave.

**Candidate drivers, all already measurable:**

| driver | source | status |
|---|---|---|
| time of day / session | `classify_session` | measured in M90 — NY p90 is 2.10 vs London 0.769 |
| realised volatility | tick series | available |
| tick arrival intensity | commodity `volume` | available (XAU only; FX has no volume column) |
| scheduled events | LSE `economic_calendar`, 2015→ | **available, never used** |
| cross-market stress | VIX, DXY | available |

**The scheduled-event driver is the most promising and the least explored.**
LSE publishes an `economic_calendar` (139,578 rows, 2015-01 → 2026-12) with
`actual`, `previous`, `consensus` and a `datetime`. M87 catalogued it; nothing
has ever used it. If the wide regime clusters around scheduled releases, the
cost model becomes *predictable in advance* rather than merely descriptive —
which is the difference between knowing costs and managing them.

## Why this and not the alternatives

- **Extending the EUR/USD history** — worth finishing (it is already running),
  but EUR/USD shows almost no second mode (p99/median 1.28). More years of a
  stable series answers a question that is already answered.
- **Slippage measurement** — the remaining unmeasured half of friction, and
  genuinely important. But it needs execution records Aurum does not have and
  cannot obtain without trading. **Blocked, not deprioritised.**
- **Order flow / options recorders** — still the right long-horizon bet, still
  accruing at one day per day. Unaffected by this recommendation; they should
  already be running.

## Pre-registration requirements

- **Regime membership defined on the realised distribution**, not a round
  number: wide ≡ spread above the trailing p90, fixed before the drivers are
  examined.
- **The June 2026 episode is one event, not 2.7 million independent
  observations.** Any test of what drives the wide regime must treat contiguous
  wide periods as the unit, or n is inflated by six orders of magnitude. This is
  the single largest trap in the study and it must be fixed in advance.
- **Volatility control mandatory.** Spread and realised volatility are
  mechanically coupled; a driver that survives only in one volatility tercile is
  a volatility effect, as H-M76-1 was.
- **Out-of-sample**: identify drivers on XAU 2026-05/06, test on 2026-07/08.
- Report **occupancy and duration** of the wide regime, not only its magnitude.

## Success criterion

M91 succeeds if Aurum can state, in advance and out of sample, **when the wide
regime is more likely** — even weakly. It succeeds trivially if it finds the
wide regime is unpredictable, because that is also a cost-model input: an
unpredictable 4.5× cost spike must be carried as a permanent risk rather than
modelled away.

As with M90, **the study cannot fail to produce a usable answer.** That is the
property worth selecting for at this stage of the programme.

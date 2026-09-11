# M83 — Survivor Stress Test

Whether the sole survivor of M80–M82 —
`distance_from_prev_low` → negative forward return — is a genuine market
property, a New York-session property, or an artifact of instrument
structure. No new discovery was permitted: M83 could only *subtract*
explanations from an existing effect.

**Verdict: Grade F.** The effect reproduces across two independent
dealer-quoted instruments and four years, and is regime-independent — and
it reverses sign on the one exchange-traded instrument, is non-monotone in
its own tails, and is 7×–12× short of measured friction where friction has
actually been measured.

Read [`final-classification.md`](final-classification.md) first.

## Contents

| file | phase | what it establishes |
|---|---|---|
| [`prereg.md`](prereg.md) | — | Pre-registration, timestamped 2026-09-11 13:58:56Z, written before the M82 cross-asset result was opened |
| [`session-dependency.md`](session-dependency.md) | 1 | A sign reversal exists inside XAU/USD alone (`london_ny_overlap`, n=38,084) |
| [`cross-asset.md`](cross-asset.md) | 2 | EUR/USD reproduces XAU/USD to 3 d.p.; NAS100 does not |
| [`market-type.md`](market-type.md) | 3 | OTC vs exchange-traded: sign reversal at both horizons |
| [`directional-symmetry.md`](directional-symmetry.md) | 4 | `_low`, `_high` and `candle_return` are one relationship, not three |
| [`regime-independence.md`](regime-independence.md) | 5 | The one dependency the effect does **not** have |
| [`out-of-time.md`](out-of-time.md) | 6 | h=3 holds in all four years; h=12 fails 2022 |
| [`mechanism.md`](mechanism.md) | — | Two post-hoc integrity probes: the effect is non-monotone, and it tracks the Roll (1984) bid–ask bounce |
| [`economics.md`](economics.md) | 7 | Friction-to-edge against M77's *measured* cost model |
| [`final-classification.md`](final-classification.md) | 8 | The classification table and the four closing questions |

## Reproducing

`apps/core/scripts/research/m83/` regenerates every number here from the certified L2
candles. Set `AURUM_M83_WORKDIR` to a scratch directory and run in order:

```
python apps/core/scripts/research/m83/gen_corpus.py    # EUR/USD + NAS100 state corpora
python apps/core/scripts/research/m83/phases_xau.py    # phases 1, 4, 5, 6
python apps/core/scripts/research/m83/phases_cross.py  # phases 2, 3, 7
python apps/core/scripts/research/m83/probe_monotonicity.py
python apps/core/scripts/research/m83/probe_bounce.py
python apps/core/scripts/research/m83/economics_decomposition.py
```

`phases_xau.py` additionally needs `regimes.json` (the EDC-02 regime
reconstruction) and `economics_decomposition.py` needs `m82_sess.json`
(the M82 cross-asset session run) in the same working directory.

The XAU/USD corpus is the M81 contamination-free corpus (`label_start_offset=1`);
`gen_corpus.py` rebuilds the other two on the same basis. All sampling stops at
the 2024-07-01 holdout boundary, applied to the furthest **labelled** instant.

## Scope limits

- The holdout (2024-07-01 onward) has never been read.
- Friction was measured on XAU/USD fills only. EUR/USD and NAS100 economics
  are reported in native units with no ratio.
- The exchange-traded category rests on a single instrument, n = 67,056,
  with only two sessions.

# M86 Tier 0 — Market Participant Intelligence, immediate work

Tier 0 is the part of M86 that needs no acquisition: resolve volume semantics,
build volume-based participant studies, build the transition framework. All of
it runs on data already in the database.

**Headline: the most consequential result is about Aurum's own measurement, not
about the market.**

## Contents

| file | what it establishes |
|---|---|
| [`volume-semantics.md`](volume-semantics.md) | Notional ruled out; tick count favoured but unconfirmed. **NAS100 volume is unusable** (median 0 in 2023–24). XAU/USD volume is non-stationary by 14× across adjacent quarters, forcing trailing normalisation. |
| [`volume-studies.md`](volume-studies.md) | V-1, V-2, V-3 against their pre-registered predictions. V-1 fails to discriminate; V-2 produces the cleanest decile profile in the programme's history and it still isn't tradeable; V-3 finds no directional content at all. |
| [`atr-normalisation-artifact.md`](atr-normalisation-artifact.md) | **Four of four cells flip sign.** `forward_return_atr` was inverting volatility clustering — the strongest relationship in the data — into a weak negative. |
| [`transitions.md`](transitions.md) | R-2 finds `transition` is a connector, not a regime. R-1 hits its pre-registered abandonment condition. |

## The four results

**1. The ATR-normalisation artifact (confirmed, class E).** Volume and ATR
percentiles correlate with |forward return| at **+0.29 to +0.33** against raw
returns, and at **−0.02 to −0.14** against `forward_return_atr`. The denominator
was inverting the sign. An IC of +0.32 is ~25× larger than any directional
effect nine milestones produced — it is volatility clustering, recovered
cleanly, which doubles as a positive control that the pipeline works.

*No directional finding is affected*: a positive denominator cannot flip a
signed return's sign. Every magnitude statement is.

**2. Volume carries no directional information.** IC of +0.004 (h=3) and
−0.0002 (h=12) against a required 0.047. Not a small effect — the absence of one.

**3. V-1 failed to discriminate.** The M83 effect does weaken with participation
(Q5/Q1 = 0.11× at h=12), but the ATR control reproduces the decline at the same
magnitude, and neither is monotone. Partitioning on volume is largely
partitioning on volatility — the H-M76-1 pattern. Classified **I (Unknown)**,
which expires after one milestone.

**4. The transition pillar is abandoned per its own stopping rule.** All four
outside-the-classifier features give |Cohen's d| ≤ 0.05. The rule was fixed in
advance in commit `b393fcf` and it fired.

## One result that came close

V-2's low-volume h=12 partition reaches **7 of 9 descending decile steps** —
the first time in nine milestones that any partition has met M85's
pre-registered S-2 monotonicity criterion. It still peaks at decile 2 rather
than decile 1, and its decile spread is 4.5× short of configured friction, so
it is not an edge. It is the closest the programme has come to one.

## Governance note

Every study here ran the formula and dependency audits *before* measurement.
The dependency audit is what caught the volume/volatility confound, and the
non-stationarity probe is what prevented a `close_price`-style Simpson's
paradox from being rebuilt on the volume series.

## Reproducing

```
export AURUM_M83_WORKDIR=<dir with m81_corpus.json and regimes.json>
export AURUM_M86_WORKDIR=<output dir>
python apps/core/scripts/research/m86/vol_semantics.py
python apps/core/scripts/research/m86/vol_studies.py
python apps/core/scripts/research/m86/artifact_test.py
python apps/core/scripts/research/m86/transitions.py
```

## Verification

Every M86 script was re-run after porting and formatting, and compared against
the run that produced the numbers in these reports.

| script | status |
|---|---|
| `vol_semantics.py` | produced the reported values directly |
| `vol_studies.py` | produced the reported values directly |
| `artifact_test.py` | produced the reported values directly |
| `transitions.py` | **re-run after a closure fix — R-1, R-2 and the session lift all identical** |

`transitions.py` carried a latent bug: `window_stat()` read the loop variable
from the enclosing scope instead of its own parameter. It was correct by
construction — the enclosing binding happened to be the intended value — but it
would have silently produced wrong answers if called any other way. Fixed, and
the re-run confirms no reported number changed.

## Scope limits

- XAU/USD only. NAS100 volume is absent after 2022; EUR/USD has none.
- `volume_semantics` is still formally unresolved — narrowed, not confirmed.
- The 2024-07-01 holdout has still never been read.

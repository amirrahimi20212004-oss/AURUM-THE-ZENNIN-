# M85 PHASE 5 — COUNTERFACTUAL REVIEWER

A reviewer with no prior investment, no relationship to Aurum, and no reason to
be kind. Attacks are ordered by expected damage, not by sophistication — a good
reviewer starts where the cost of checking is lowest.

---

## Attack 1 — "Most of your evidence does not exist."

**The attack.** 41 evidence reports and ~130 analysis scripts live in a session
scratchpad that is deleted when the container is reclaimed. All of M76, M77,
EDC-01, EDC-02, M80, M81 and most of M82 produced **zero commits**. A reviewer
cannot re-run a single analysis from those milestones.

**Damage: severe, and it lands.** Five claims fail outright (Phase 4), including
the ~46% stop overshoot — the programme's most-replicated finding — and the
0-of-1,020 conditional null, its most carefully pre-registered one.

**What survives it.** The *inputs* are committed and tested: the sampler
(36 tests pass), the feature formulas, the regime classifier. M83 and M84 are
committed, and all twelve of their scripts have been re-run and verified to
reproduce their published numbers. The programme's central prediction — 10 of 10
IC signs from source formulas — is checkable from committed code **with no data
at all**.

**Reviewer's verdict:** the conclusion is auditable; much of the supporting
history is not.

---

## Attack 2 — "Your friction number is not measured, and your own scripts say it is."

**The attack, and it is the best one available.** Every economic claim rests on
round-trip friction of 0.25 price units. Three committed files describe this as
*"M77 measured: spread 0.15 + 2 × slippage 0.05"*.

**That description is wrong, and this audit finds it.** `research/execution.py`
defines `CostModel` with **no defaults** on spread or slippage — both are
caller-supplied inputs. DOC-11 §5 and §11 are explicit: *"it does not set
concrete spread/slippage/commission magnitudes (no real bid/ask series exists
yet, B-03) — it fixes the mechanism those magnitudes plug into"*, and *"the
actual numeric spread/slippage values for XAU/USD … remain explicitly deferred,
not fabricated."*

So **the entire 0.25 is a configured assumption**, not 0.15 assumed plus 0.10
measured as M84 stated. What M77 genuinely measured is *stop overshoot* — how
far past the modelled stop a fill landed, a property of the intra-bar path in
OHLC data, not of broker execution.

**How much damage?** The effect reaches break-even if true round-trip friction
is below:

| horizon | break-even friction |
|---|---|
| 15 min | **0.0346** price units |
| 60 min | **0.0604** |
| 6 h | **0.1164** |

Six cents round-trip on gold, against DOC-16 §5's "tens of cents". Implausible
— but *assessed*, not measured. **M84's economic leg is weaker than M84 claimed**,
and this audit records that as a correction against itself.

**What survives it.** The conclusion does not rest on friction. Two legs are
friction-independent:

1. **At h=3 — the best-replicating horizon — the extreme deciles are ordered
   the wrong way.** Bottom decile +0.00348 ATR, top decile +0.00626. A position
   taken on the feature's own sign loses 0.00296 price units **before any
   friction is applied at all.** Zero-cost execution does not rescue a signal
   pointing the wrong way.
2. **The sign reverses between OTC and exchange-traded instruments.** No cost
   assumption enters that comparison.

**Reviewer's verdict:** the economic argument is compromised; the conclusion
survives on other grounds, and those grounds are stronger than the ones the
programme emphasised.

---

## Attack 3 — "You marked your own homework."

**The attack.** Every falsification was found by the same party that made the
original claim. Every pre-registration was written by the author who then ran
the tests. No external party has checked anything. Thirteen self-falsifications
could equally be read as thirteen opportunities to have stopped and not.

**What survives it.** Three specific pieces of evidence a purely
self-serving process would not generate:

- **Negative Controls C/D falsified the author's own scoring criterion** —
  random data produced 3–6 sign-consistent features against 4 in the real
  screen — and the criterion was reported as invalid rather than quietly
  dropped.
- **A retraction of a *false negative*** (the N/h ceiling claim). A researcher
  seeking a negative result has no incentive to re-examine an argument that
  kills a finding. It was re-examined anyway.
- **The M83 median-ATR correction (0.969 → 1.0629) made the economics look
  better**, which is the direction it would have been convenient to leave alone.

**Reviewer's verdict:** the objection is formally correct and unanswerable
without an external replication. The behavioural evidence runs against it.

---

## Attack 4 — "You have no out-of-sample result whatsoever."

**The attack.** The 2024-07-01 holdout has never been read — stated proudly in
every milestone. But that means **every number in the programme is in-sample.**
Nothing has ever been validated on data the researcher had not already seen.

**What survives it.** Partially answered by cross-instrument replication:
EUR/USD's 262,950 states are independent of XAU/USD and reproduce the IC to
three decimal places; NAS100 is a genuine out-of-sample failure that was
reported as such. Year-by-year partitioning (2021–2024, no pooling) is a weak
substitute for a holdout.

**Reviewer's verdict:** legitimate and unresolved. The holdout was preserved so
carefully that it was never used — a discipline that becomes a defect at the
programme's end, because the conclusion is now being drawn without it.

---

## Attack 5 — "Your market-type finding rests on one instrument."

**The attack.** The OTC-versus-exchange sign reversal — load-bearing for the
Grade F verdict and for the quote-process interpretation — rests on NAS100
alone: n=67,056, two sessions, no `asia`/`london`/`none` states, and a sign that
itself flips under ATR normalisation.

**What survives it.** The flip-under-normalisation is not a weakness of the
finding; it *is* the finding — it shows NAS100's sign is carried by the
volatility scale rather than the state. And the Roll prediction was categorical
and stated in advance: bounce present → effect negative; bounce absent → effect
reversed. NAS100 has positive lag-1 autocorrelation and reverses.

**Reviewer's verdict:** the mechanism is well-argued; the sample supporting it
is one instrument. Phase 3 scores this durability 4 for exactly this reason.

---

## Attack 6 — "A negative result is unfalsifiable. You have proved nothing."

**The attack.** "No exploitable edge exists" cannot be disproven by any amount
of searching, so it is not a scientific claim.

**What survives it.** The claim is not stated that way. It is stated as a
**quantified gap**: break-even requires an IC of 0.047 at 60 minutes against a
measured 0.011, and 0.22% of explained variance against 0.0125%. That is
falsifiable in one step — produce an IC of 0.05 on this corpus. The programme
also names exactly what would overturn it (Phase 3 durability 4–5) rather than
retreating into unfalsifiability.

**Reviewer's verdict:** the attack fails.

---

## Attack 7 — "Volume was in your database the whole time and you never looked."

**The attack.** 247,737 populated volume values, used in zero analyses across
nine milestones. A programme that concluded "no edge exists" while never opening
a column it already had is not in a position to conclude anything.

**What survives it.** Nothing — the attack is simply correct, and M84 found it
against itself. The mitigation is narrow: `volume_semantics = 'unknown'` means
the column is uninterpretable without vendor confirmation, so using it would
have required an assumption of exactly the kind the programme spent M80–M81
learning not to make. That explains the omission; it does not excuse never
having checked.

**Reviewer's verdict:** a genuine process failure, conceded.

---

## Attack 8 — "Your criteria changed mid-flight."

**The attack.** M82's adjudication standard was changed partway through —
significance statistics were abandoned in favour of replication — after results
were already visible. Changing the standard after seeing data is the classic
route to a foregone conclusion.

**What survives it.** The change made the standard **stricter**, not looser, and
it promptly killed two of the three survivors (`distance_from_prev_high` and
`candle_return`, on NAS100 sign flips). M83 was then pre-registered *before* the
outstanding M82 result was opened, with the horizon fixed in advance
specifically to prevent selecting h=3 because it was strongest.

**Reviewer's verdict:** the objection is proper in form; the change ran against
the author's interest.

---

## After all attacks, what remains standing?

**Standing, essentially untouched:**

- The arithmetic (Phase 3 durability 1): the shared-price mechanism, the 10/10
  formula prediction, the break-even arithmetic, the sample-size scaling, the
  20–244-year history requirement.
- **Non-monotonicity** — the hump-shaped decile profile, and the wrong-way
  ordering of the extreme deciles at h=3. Survives every attack because it needs
  no cost assumption, no significance test, and no out-of-sample data.
- **The relabelling delta** — 78% destroyed, baseline moved <0.3% — because it
  is a difference between two measurements on the same corpus.
- **Cross-instrument replication** on XAU/USD and EUR/USD.

**Standing but wounded:**

- The **economic verdict**, now known to rest on a fully assumed friction rather
  than a partly measured one.
- The **market-type reversal** and the quote-process interpretation, resting on
  one exchange-traded instrument.
- The **five unauditable claims** from Phase 4.

**Fallen:**

- M84's characterisation of friction as partly measured. **Corrected by this
  audit.**

**The reviewer's position at the end:** the final conclusion survives, but not
for all the reasons the programme gave. Its strongest support is the
friction-independent evidence — a relationship whose extreme deciles point the
wrong way cannot be traded at any cost level — and its weakest is the economic
argument the programme led with.

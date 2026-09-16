"""Records for measuring how information reaches prices.

M107 answered "what information exists that price does not already hold".
The answer was: macro surprises are novel and carry nothing measurable at
five days. M108 asks the different question that leaves open — not whether
a source predicts returns, but **how information propagates**: when it
arrives, how fast each market absorbs it, and whether one market
consistently moves before another.

**The trap this package is built around.** Lead/lag is the easiest thing in
finance to find by accident. Three mechanisms manufacture it with no
information flow at all:

1. **Asynchronous trading hours.** US equities trade 13:30-20:00 UTC; FX
   and crypto trade continuously. Measured on daily bars, or on intraday
   bars where a closed market's missing minutes are treated as zero
   returns, FX will always appear to "lead" equities. It is not leading; it
   is open.
2. **Autocorrelation.** Two persistent series cross-correlate at non-zero
   lags whether or not either causes the other.
3. **Multiplicity.** Five markets give twenty ordered pairs, times however
   many lags are scanned. Something always wins.

Every one is handled explicitly: `SynchronisedWindow` refuses a pair
without genuine overlap; every statistic is read against a null that holds
fixed whatever the measurement must not be credited for — whole-day shifts
for an event study, so time of day is controlled, and rotation within the
shared sequence for lead/lag, where both series are already observed at the
same moments; and the family is the whole scan.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal
from typing import Literal

EventCategory = Literal[
    "ECONOMIC_RELEASE",
    "YIELD_SHOCK",
    "CREDIT_SHOCK",
    "OPTIONS_FLOW_SPIKE",
    "INSIDER_CLUSTER",
    "REGIME_TRANSITION",
]

DiffusionStatus = Literal["LEADING", "COINCIDENT", "LAGGING", "UNDETERMINED"]
"""`LEADING` requires passing every gate in `governance`. A relationship
that fails any of them is `COINCIDENT` or `LAGGING` according to the sign of
its measured lag, and `UNDETERMINED` when there is not enough overlap to
judge — which is a different statement from "no lead" and is kept separate.
"""

EVENT_ID_PREFIX = "ev1_"


class DiffusionError(ValueError):
    """Raised when a record or measurement is not well posed."""


@dataclass(frozen=True, slots=True)
class InformationEvent:
    """One moment at which information became knowable. Immutable.

    `event_time` is when the information became **public**, never when the
    period it describes ended. M107 found a dataset where those differ by a
    median of 1,499 days, and the distinction is the difference between an
    event study and a look-ahead leak.

    `surprise` is the unexpected component where a prior expectation exists
    — `actual - consensus`, standardised. It is `None` when no consensus was
    published, because a release with no prior expectation has a magnitude
    but no surprise, and treating the whole release as surprise would make
    every routine number look like news.
    """

    event_id: str
    source: str
    event_time: datetime
    instrument: str
    category: EventCategory
    magnitude: Decimal
    surprise: Decimal | None
    confidence: Decimal
    description: str = ""

    def __post_init__(self) -> None:
        if not self.source.strip() or not self.instrument.strip():
            raise DiffusionError("an event needs a source and an instrument")
        if self.confidence < 0 or self.confidence > 1:
            raise DiffusionError(f"confidence {self.confidence} is outside [0, 1]")
        expected = compute_event_id(
            source=self.source,
            event_time=self.event_time,
            instrument=self.instrument,
            category=self.category,
        )
        if self.event_id != expected:
            raise DiffusionError(
                f"event_id {self.event_id} does not match its content "
                f"(expected {expected}); two records for the same moment must "
                "collide rather than double-count as independent evidence"
            )


def compute_event_id(
    *, source: str, event_time: datetime, instrument: str, category: str
) -> str:
    """Content-addressed over what makes an event the same event.

    Magnitude and surprise are excluded: a revised figure for the same
    release at the same moment is the same event, and giving it a new id
    would let one release enter a study twice.
    """
    parts = [
        f"source={source}",
        f"event_time={event_time.isoformat()}",
        f"instrument={instrument}",
        f"category={category}",
    ]
    digest = hashlib.sha256("\n".join(parts).encode("utf-8")).hexdigest()
    return EVENT_ID_PREFIX + digest[:32]


@dataclass(frozen=True, slots=True)
class ReactionPoint:
    """The measured response at one horizon after an event."""

    horizon: str
    horizon_minutes: int
    mean_abs_move_bps: Decimal
    mean_signed_move_bps: Decimal
    baseline_abs_move_bps: Decimal
    """The same measurement **at the same clock time on other days** — the
    mean over every usable whole-day shift, excluding days that carry an
    event of their own.

    Not an all-hours average, which is the reading that breaks the whole
    measurement: scheduled releases land at busy minutes, so an all-hours
    baseline makes every one of them look enormous on time-of-day alone.
    An event horizon is only informative relative to a comparable one, and
    comparable means the same minute of the same kind of day."""

    baseline_signed_move_bps: Decimal
    """The ordinary-moment *drift* over the same horizon. Subtracting it is
    what separates the event's signed effect from the market's own tendency
    to rise. Over five days the raw signed mean is mostly drift: a synthetic
    series carrying a one-off +100 bp event jump reported a signed response
    of 1,184 bp at that horizon, of which the event contributed 100."""

    excess_ratio: Decimal
    """`mean_abs / baseline_abs`. 1.0 means the event window is
    indistinguishable from an arbitrary window."""

    @property
    def signed_excess_bps(self) -> Decimal:
        """The event's own signed contribution, net of drift."""
        return self.mean_signed_move_bps - self.baseline_signed_move_bps

    n: int

    empirical_p: Decimal | None
    """This horizon's own null p, **uncorrected for the other six**. It
    exists to describe the curve's shape — `decay` uses it to say where the
    response stops being detectable — and it is not a gate. The gate is
    `ReactionCurve.empirical_p`, which pays for the whole scan."""


@dataclass(frozen=True, slots=True)
class ReactionCurve:
    """How one instrument responded to one class of event, over horizons."""

    source: str
    instrument: str
    category: EventCategory
    event_count: int
    """Events measurable at **every** horizon. A curve built from a
    different sample at each horizon is not a curve — the shape would
    reflect which events survived the longest lookahead, not decay."""

    dropped_events: int
    """Events discarded because the instrument was not trading when the
    information arrived, or because the series ended before the longest
    horizon. Reported because a curve built from 12 of 300 events is a
    different claim from one built from 290."""

    bar_spacing_minutes: int
    """The series' own modal bar gap, measured rather than assumed. A
    1-minute horizon on a 60-minute series is not measurable, and this is
    the number that says so."""

    points: tuple[ReactionPoint, ...]
    empirical_p: Decimal | None
    """From shifting the event times by whole days against the price
    series, so the comparison holds time of day fixed."""

    rotations_used: int
    """Day-shift placements that actually relocated enough events onto
    event-free tradeable days. **This, not the number requested, sets the
    floor `1/(used+1)` on the p-value** — and therefore how large a family
    the study may test and still be able to reject anything."""

    relocation_fraction: Decimal
    """Mean share of events that relocated per usable placement. A low value
    is the signature of a source that fires on most days: there are few
    ordinary moments left to compare it against, and the honest consequence
    is a weak test rather than a strong one built from other release days."""

    def point(self, horizon: str) -> ReactionPoint | None:
        for p in self.points:
            if p.horizon == horizon:
                return p
        return None


@dataclass(frozen=True, slots=True)
class DecayProfile:
    """How long information takes to be absorbed."""

    source: str
    instrument: str
    half_life_minutes: Decimal | None
    """Minutes until the excess response falls to half its peak. `None` when
    the curve never rises above baseline — there is no half-life for
    something that was never elevated."""

    absorption_minutes: Decimal | None
    """Minutes until the excess response returns to baseline."""

    peak_horizon_minutes: int
    peak_excess: Decimal
    decay_curve: tuple[tuple[int, Decimal], ...]
    absorbed_instantly: bool
    """Peak at the shortest horizon measured and back to baseline by the
    next — the signature of information already in the price by the time
    anyone could act."""

    peak_empirical_p: Decimal | None
    """The peak horizon's own null p. **This decides whether the rest of
    the profile means anything.** A curve whose best horizon the null
    explains has no decay to describe, and `half_life_minutes` and
    `absorption_minutes` are `None` rather than a reading of noise — an
    earlier draft returned a half-life of 7.12 minutes for a placebo whose
    peak sat at p = 0.085."""

    signed_at_peak_bps: Decimal
    signed_at_longest_bps: Decimal
    """Signed response **net of drift** at the peak horizon and at the
    longest one — `ReactionPoint.signed_excess_bps`, not the raw mean, which
    over five days is mostly the market's own tendency to rise.

    **Read these two together with `absorption_minutes` or the profile will
    be read backwards.** Absorption is measured on *absolute* moves, and an
    absolute excess ratio falls toward 1 as the horizon grows even when the
    price jumped and stayed there — the baseline window grows around a fixed
    displacement until the two are indistinguishable. So "absorbed by 15
    minutes" means *no further detectable movement*, not *the move went
    away*. These two numbers separate the cases: a signed response that
    holds its size and sign from peak to the longest horizon is a permanent
    repricing; one that decays toward zero or flips is a reversal."""

    @property
    def reverted(self) -> bool:
        """True when the drift-adjusted signed response lost its sign or over
        half its size between the peak horizon and the longest one."""
        if self.signed_at_peak_bps == 0:
            return False
        ratio = self.signed_at_longest_bps / self.signed_at_peak_bps
        return ratio < Decimal("0.5")


@dataclass(frozen=True, slots=True)
class SynchronisedWindow:
    """The bars two instruments genuinely share.

    **This is the guard against the biggest false-lead mechanism.** Two
    markets can only be compared where both were open. A missing bar in a
    closed market is not a zero return, and filling it as one makes the
    open market appear to lead.
    """

    left: str
    right: str
    shared_timestamps: int
    left_total: int
    right_total: int

    @property
    def overlap_fraction(self) -> Decimal:
        smaller = min(self.left_total, self.right_total)
        if smaller == 0:
            return Decimal(0)
        return Decimal(self.shared_timestamps) / Decimal(smaller)


@dataclass(frozen=True, slots=True)
class LeadLagResult:
    """Whether one market moves before another, and by how much."""

    leader: str
    follower: str
    best_lag_minutes: int
    """Positive means `leader` moves first. Zero means simultaneous."""

    correlation_at_best_lag: Decimal
    correlation_at_zero: Decimal
    null_median: Decimal
    null_max: Decimal
    empirical_p: Decimal
    n_shared: int
    overlap_fraction: Decimal
    lags_scanned: int
    family_size: int
    stability: Decimal
    """Fraction of independent sub-periods whose best lag shares the sign of
    the aggregate. A lead that appears in one month of five is not a lead."""

    status: DiffusionStatus
    failures: tuple[str, ...] = field(default_factory=tuple)


@dataclass(frozen=True, slots=True)
class InformationSourceReliability:
    """What the record says one source is worth as an information channel."""

    source: str
    events: int
    predictive_value: Decimal
    reaction_speed_minutes: Decimal | None
    """Horizon at which the response peaks. Faster is not better — it means
    the information was absorbed before it could be used."""

    cross_market_impact: int
    """How many instruments showed an excess response above their null."""

    stability: Decimal
    novelty: Decimal
    status: DiffusionStatus
    notes: str = ""

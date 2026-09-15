"""What information exists, what it can support, and what it is worth.

M105 ended with "no measurable edge currently exists" and a recommendation
to acquire new information. M106 audited the vendor before acting on that
and found the recommendation aimed at the wrong problem: the information is
already bought and reachable under the existing key, and has never been
used. This package is the register that makes that state visible and keeps
it visible.

**Every score here is ex ante and says so.** A `forecast_value_score` is a
prior about whether a source *could* carry information, derived from
measurable properties — does it resolve, is it independent of the price
series Aurum already has, how much history and coverage does it carry. It
is not a claim that the source contains alpha, and it is not evidence.
`ResolutionPath` is the field that matters: a source that cannot produce a
forecast which later resolves cannot be scored, and a source that cannot be
scored must never be integrated, whatever its prior.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Literal

Category = Literal[
    "PRICE",
    "VOLUME",
    "VOLATILITY",
    "OPTIONS",
    "FUND_FLOWS",
    "ETF_FLOWS",
    "YIELD_CURVES",
    "REAL_RATES",
    "CREDIT",
    "MACRO",
    "EARNINGS",
    "ANALYST_REVISIONS",
    "POSITIONING",
    "SENTIMENT",
    "PARTICIPANT",
    "ORDER_FLOW",
    "ALTERNATIVE_DATA",
]
"""The seventeen categories of the information taxonomy."""

Availability = Literal["AVAILABLE", "PARTIAL", "MISSING", "SYNTHETIC", "UNOBSERVABLE"]
"""* `AVAILABLE` — reachable now, verified by a successful call.
* `PARTIAL` — reachable but materially limited (short history, thin coverage).
* `MISSING` — not offered by this vendor; another vendor could supply it.
* `SYNTHETIC` — derivable from data already held, so it carries no new
  information. M105 measured what that is worth: nothing.
* `UNOBSERVABLE` — no data source can supply it, because the thing named is
  an interpretation rather than an observation.
"""


class InformationRegistryError(ValueError):
    """Raised when a register entry would be unfalsifiable or malformed."""


@dataclass(frozen=True, slots=True)
class ResolutionPath:
    """How a forecast built on this source would later be scored.

    **A source without one cannot be integrated.** This is the governance
    rule that does the work: it is easy to justify acquiring data on the
    grounds that it "should" help, and impossible to justify it once you
    have to name the forecast, the resolving observation and the baseline
    in advance.
    """

    forecast_question: str
    resolving_observation: str
    baseline: str
    horizon: str

    def __post_init__(self) -> None:
        for attribute in (
            "forecast_question",
            "resolving_observation",
            "baseline",
            "horizon",
        ):
            if not getattr(self, attribute).strip():
                raise InformationRegistryError(
                    f"{attribute} must be non-empty; a source whose forecasts "
                    "cannot be resolved must not enter the register"
                )


@dataclass(frozen=True, slots=True)
class InformationSource:
    """One dataset, as measured rather than as described."""

    source_id: str
    name: str
    vendor: str
    category: Category
    asset_classes: tuple[str, ...]
    history_available: str
    """Earliest observation, or `"none"` where the vendor reports none."""

    history_days: int
    live_available: bool
    rows: int
    """Observation count reported by the vendor. `0` where unknown."""

    coverage: int
    """Distinct instruments or series the source spans."""

    latency: str
    cost: str
    endpoint: str
    """The verified call that returns it, or `""` when unreachable."""

    verified: bool
    """Whether a real call to `endpoint` succeeded during the audit. An
    unverified source is a claim from documentation, which this programme
    has already been caught trusting once."""

    def __post_init__(self) -> None:
        if not self.source_id.strip() or not self.name.strip():
            raise InformationRegistryError("a source needs an id and a name")
        if self.verified and not self.endpoint.strip():
            raise InformationRegistryError(
                f"{self.source_id!r} is marked verified with no endpoint; "
                "verification means a call succeeded, so the call must be named"
            )


@dataclass(frozen=True, slots=True)
class InformationObservation:
    """One datum from a source, reduced to what scoring needs."""

    source_id: str
    symbol: str
    observed_at: str
    value: Decimal | None
    payload_keys: tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class InformationCapability:
    """Which parts of the platform a source could feed.

    Capabilities are claims about *fit*, not about value. A source may
    support forecasting and still carry nothing.
    """

    source_id: str
    supports_forecasting: bool
    supports_regime_detection: bool
    supports_participant_analysis: bool
    supports_execution: bool
    supports_portfolio: bool

    @property
    def breadth(self) -> int:
        return sum(
            (
                self.supports_forecasting,
                self.supports_regime_detection,
                self.supports_participant_analysis,
                self.supports_execution,
                self.supports_portfolio,
            )
        )


@dataclass(frozen=True, slots=True)
class InformationAssessment:
    """An ex-ante ranking, with every component derived from a measurement.

    **This is a queue, not a finding.** The scores order what to test first;
    they do not predict what will survive testing. M105 tested 145 signals
    whose priors were all "plausible" and 143 died.
    """

    source_id: str
    novelty_score: Decimal
    """`1` when nothing in the repository references the source, `0` when it
    is already in use. Measured by grep, not judged."""

    availability_score: Decimal
    """Derived from `verified`, history length and coverage."""

    quality_score: Decimal
    """Derived from row count and history depth."""

    forecast_value_score: Decimal
    """A PRIOR. Derived from whether the source resolves, and whether it is
    independent of the OHLC series M105 already exhausted. Not evidence."""

    implementation_cost: Decimal
    """`0` = one API call away, `1` = requires a new vendor relationship."""

    validation_speed: Decimal
    """How quickly a first verdict could be reached, from history length and
    observation frequency. A source needing years to accumulate a testable
    sample is worth less than one testable today, whatever its prior."""

    priority_rank: int = 0

    @property
    def priority_score(self) -> Decimal:
        """Gain over effort.

        Deliberately a simple ratio of two averaged groups rather than a
        weighted sum with tuned coefficients: every weight would be a number
        chosen to produce a preferred ordering, which is the parameter
        search this programme forbids. Equal weights are disclosed as equal.
        """
        gain = (
            self.novelty_score
            + self.availability_score
            + self.quality_score
            + self.forecast_value_score
            + self.validation_speed
        ) / Decimal(5)
        effort = (self.implementation_cost + Decimal(1)) / Decimal(2)
        return gain / effort


@dataclass(frozen=True, slots=True)
class InformationGap:
    """A category the platform cannot currently serve, and why."""

    category: Category
    status: Availability
    reason: str
    best_available_source: str = ""
    substitutes: tuple[str, ...] = field(default_factory=tuple)

    def __post_init__(self) -> None:
        if not self.reason.strip():
            raise InformationRegistryError(
                f"the gap for {self.category} must state a reason; a status "
                "without one cannot be challenged by new evidence"
            )

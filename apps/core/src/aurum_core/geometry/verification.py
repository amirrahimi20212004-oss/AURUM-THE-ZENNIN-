"""Primary-source verification, and refusing to price without it.

P400 introduced `Sourced[T]`, which records where a number came from. It
was not enough: nothing stopped a model being built entirely from `ASSUMED`
values, and P400's own top-ranked firm was exactly that. A grade that only
decorates the input does not constrain the conclusion.

**This module makes the constraint structural.** A `PrimarySource`
requires a URL on the firm's own domain, the date it was retrieved, and
the quoted rule text. A `Claim` that carries one is `VERIFIED`; a claim
that does not is `UNVERIFIED` and cannot be silently upgraded. `price_
verified` refuses to return a number when any input it depends on is
unverified, and names the missing ones instead of substituting a guess.

**The second thing this module does is let reality answer back.** Some
firms publish their own outcome statistics - what fraction of evaluations
pass, what fraction of funded accounts take a payout. Those are the only
external check any of these milestones has ever had on its barrier model,
and `compare_to_disclosure` performs it. A model that cannot reproduce a
firm's published pass rate is wrong about that firm, whatever its internal
consistency.

**What a comparison can and cannot establish.** The model has two free
parameters a disclosure does not pin down - position size and per-trade
edge - so a single disclosed rate cannot separate "traders size larger
than assumed" from "traders have a small negative edge". What it can do is
bound: if the disclosed rate sits at or below the zero-edge curve across
the whole plausible sizing range, the population's results are consistent
with having no edge at all. That is a real finding and it is not the same
as proving they have none.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from typing import Literal
from urllib.parse import urlparse

from aurum_core.geometry.models import GeometryError

VerificationStatus = Literal["VERIFIED", "UNVERIFIED"]
"""Deliberately binary. P400 used a four-grade scale and the middle grades
did all the damage: a parameter graded `ASSUMED` still flowed into a
headline number exactly as an audited one would. Two states force the
question a scale lets you avoid - did someone read this on the firm's own
page, or not."""

PayoutEvidence = Literal["STRONG", "MODERATE", "WEAK", "NONE"]
"""How much evidence exists that a firm actually pays.

* `STRONG` - totals attested by an named independent third party.
* `MODERATE` - the firm publishes outcome statistics about itself that are
  specific enough to be checked against a model, even though unaudited.
* `WEAK` - a marketing total with no methodology and no attestation.
* `NONE` - nothing located.

A headline figure like "$1B+ paid" is `WEAK` however large it is: an
unauditable number is not stronger for being bigger.
"""


@dataclass(frozen=True, slots=True)
class PrimarySource:
    """A rule read on the firm's own site, with the words it was read in.

    `quote` is required and is the part that makes this expensive to fake.
    A URL alone proves a page was visited; the quoted rule text is what
    lets a later reader check that the number in the model is the number on
    the page, which is the specific failure P400 could not rule out.
    """

    url: str
    retrieved: date
    quote: str
    domain_must_contain: str = ""

    def __post_init__(self) -> None:
        parsed = urlparse(self.url)
        if parsed.scheme not in ("http", "https") or not parsed.netloc:
            raise GeometryError(f"{self.url!r} is not a usable source URL")
        if not self.quote.strip():
            raise GeometryError(
                f"{self.url}: a primary source must carry the quoted rule text"
            )
        if self.domain_must_contain and self.domain_must_contain not in parsed.netloc:
            raise GeometryError(
                f"{parsed.netloc} is not on the firm's own domain "
                f"({self.domain_must_contain}); a third party restating a "
                "rule is not a primary source"
            )


@dataclass(frozen=True, slots=True)
class Claim[T]:
    """One parameter, and whether anybody actually checked it."""

    name: str
    value: T
    source: PrimarySource | None = None
    note: str = ""

    @property
    def status(self) -> VerificationStatus:
        return "VERIFIED" if self.source is not None else "UNVERIFIED"

    @property
    def verified(self) -> bool:
        return self.source is not None


@dataclass(frozen=True, slots=True)
class OutcomeDisclosure:
    """A firm's own published statistics about what happens to its traders.

    Unaudited and self-reported, and still the most valuable evidence in
    this milestone: it is the only number that can contradict the model.
    Everything else here is a rule the model consumes; this is an outcome
    the model has to predict.
    """

    firm: str
    period: str
    source: PrimarySource
    evaluations_passed: Decimal | None = None
    """Share of evaluations initiated that were completed."""

    participants_funded: Decimal | None = None
    """Share of people who reached the funded stage at least once. Not
    comparable to a per-attempt model probability - people retry."""

    funded_taking_payout: Decimal | None = None
    """Share of funded participants who received a payout in the period.
    Spans multiple cycles, so it is an upper bound on a single-cycle
    probability rather than an equal."""

    notes: str = ""


@dataclass(frozen=True, slots=True)
class DisclosureComparison:
    """What the model predicts against what the firm reports."""

    firm: str
    disclosed: Decimal
    modelled_low: Decimal
    modelled_high: Decimal
    consistent: bool
    """Whether the disclosed figure falls inside the modelled range."""

    reading: str


def compare_to_disclosure(
    firm: str,
    disclosed: Decimal,
    modelled: list[Decimal],
) -> DisclosureComparison:
    """Check a disclosed outcome against the model's range over sizings.

    The range, not a point. A single modelled probability assumes one
    position size, and the disclosure aggregates a population trading many
    different sizes - so comparing a point to it invites a false precision
    that the next sizing assumption would overturn.
    """
    if not modelled:
        raise GeometryError("nothing modelled to compare against")
    low, high = min(modelled), max(modelled)
    inside = low <= disclosed <= high
    if inside:
        reading = (
            f"Disclosed {disclosed} sits inside the zero-edge range "
            f"[{low}, {high}]. The population's outcome is consistent with "
            "having no edge at all; this does not establish that it has none."
        )
    elif disclosed < low:
        reading = (
            f"Disclosed {disclosed} is BELOW the whole zero-edge range "
            f"[{low}, {high}]. Real participants do worse than a disciplined "
            "trader with no edge, at any modelled size - a behavioural or "
            "cost deficit the barrier model does not contain."
        )
    else:
        reading = (
            f"Disclosed {disclosed} is ABOVE the whole zero-edge range "
            f"[{low}, {high}]. Either the population has a real edge, or the "
            "model is harsher than the published rules."
        )
    return DisclosureComparison(
        firm=firm,
        disclosed=disclosed,
        modelled_low=low,
        modelled_high=high,
        consistent=inside,
        reading=reading,
    )


@dataclass(frozen=True, slots=True)
class VerificationReport:
    """What is known about one firm, and what is merely believed."""

    firm: str
    claims: tuple[Claim[object], ...]
    payout_evidence: PayoutEvidence
    payout_evidence_basis: str
    disclosure: OutcomeDisclosure | None = None

    @property
    def verified_claims(self) -> tuple[Claim[object], ...]:
        return tuple(c for c in self.claims if c.verified)

    @property
    def unverified_claims(self) -> tuple[Claim[object], ...]:
        return tuple(c for c in self.claims if not c.verified)

    @property
    def verified_fraction(self) -> Decimal:
        if not self.claims:
            return Decimal(0)
        return Decimal(len(self.verified_claims)) / Decimal(len(self.claims))

    @property
    def priceable(self) -> bool:
        """Whether every economic parameter needed to price this firm has a
        primary source. False means any ELCE figure is an illustration."""
        return not self.unverified_claims


def require_verified(report: VerificationReport) -> None:
    """Raise unless every claim in the report carries a primary source.

    The gate P400 did not have. Calling it before pricing turns "some
    inputs are assumed" from a footnote into a failure, which is the only
    way a footnote survives contact with a deadline.
    """
    missing = report.unverified_claims
    if missing:
        names = ", ".join(c.name for c in missing)
        raise GeometryError(
            f"{report.firm}: cannot price from unverified inputs - {names}. "
            "Verify them against the firm's own documentation or report the "
            "result as an illustration rather than a valuation."
        )

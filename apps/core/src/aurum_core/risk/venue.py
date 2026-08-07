"""Execution venue constraint evaluation (Milestone 67, `docs/09` §11).

Aurum's own account/instrument/portfolio/cost model (`docs/08`, `risk.
account`) was never actually named "Broker" anywhere in code — every type
is already a caller-supplied, venue-neutral snapshot. What genuinely does
not exist anywhere in this platform is a way to express a **constraint
type** that does not fit the fixed RSK-01..12 threshold set `docs/09` §4
already defines: a funded-evaluation account's trailing drawdown (a
high-water-mark concept, not a fixed daily/weekly reset), a consistency
rule, a scaling plan, a minimum-trading-days requirement, a weekend- or
news-trading restriction specific to one venue. "Maximum position size"
needs no new plumbing at all — it is already `InstrumentMetadata.max_size`
(`docs/08` §4), just constructed differently per venue.

This module is a **Protocol-typed extension point** — the same pattern
`ARCHITECTURE.md` §5 already names for every other seam in this platform
(`StateHandler`, `VerificationCheck`, `ResearchProvider`, ...): a narrow
interface, zero concrete implementations shipped alongside it. **No real
venue's rules are implemented here or anywhere else in this milestone** —
`docs/09` §11's own instruction is explicit: never invent a funded firm's
actual thresholds. A future milestone with a real, confirmed venue's
rules in hand implements `VenueConstraintCheck` for that venue and
supplies a `VenueProfile`; `risk.sizing`'s arithmetic and every existing
`RiskProfile`/`AccountState`/`InstrumentMetadata`/`PortfolioState`/
`CostAssumptions` field are completely unaffected either way.
"""

from dataclasses import dataclass
from datetime import datetime
from typing import Protocol

from aurum_core.risk.account import AccountState, PortfolioState
from aurum_core.risk.types import CandidateLike


class VenueConstraintCheck(Protocol):
    """One deterministic, venue-specific rule. Returns a short,
    code-like violation identifier (mirroring `risk.reasons`'s own
    `DAILY_LOSS_LIMIT_DETAIL_*` short-code convention — never a prose
    sentence, P-04) if the candidate would violate this venue's rule
    given the current account/portfolio state, or `None` if it does
    not. Pure and stateless: same inputs, same output, always (P-01) —
    exactly the same discipline `RiskEvaluator.evaluate` itself already
    follows."""

    def check(
        self,
        candidate: CandidateLike,
        *,
        account_state: AccountState,
        portfolio_state: PortfolioState,
        evaluation_time: datetime,
    ) -> str | None: ...


@dataclass(frozen=True, slots=True, kw_only=True)
class VenueProfile:
    """A named, auditable bundle of venue-specific constraint checks —
    e.g. "this decision was evaluated against the 'apex-eval-phase1'
    venue profile," recorded directly on the resulting `RiskApproval`/
    `RiskVeto` (`venue_profile_id`), the same audit-trail discipline
    `RiskProfile.version`/`risk_profile_version` already established.
    `constraints=()` (the default) is a legal, real state — a named
    venue with no additional constraints beyond `docs/09`'s own RSK-01..12
    set, never an error."""

    venue_profile_id: str
    constraints: tuple[VenueConstraintCheck, ...] = ()

    def __post_init__(self) -> None:
        if not self.venue_profile_id.strip():
            raise ValueError("venue_profile_id must be a non-empty string")

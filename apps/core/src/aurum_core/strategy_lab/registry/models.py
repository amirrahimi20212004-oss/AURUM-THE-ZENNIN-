"""The canonical strategy-registry record (directive §3).

A `StrategySpec` is static, source-linked metadata. What *changes* over
time — research status, experiment lineage — lives in the append-only
research memory (`orchestration.memory`) and is joined in at read time,
so the catalogue itself never has to be edited to record a result.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Literal

from aurum_core.strategy_lab.vocabulary import (
    ContentType,
    DataLevel,
    DataReadiness,
    Family,
    ImplementationStatus,
    ProvenanceClass,
    ReproducibilityStatus,
    ResearchStatus,
    SourceVerification,
)

DuplicateKind = Literal["exact", "variant", "conceptual_overlap", "name_collision"]


@dataclass(frozen=True, slots=True, kw_only=True)
class Source:
    source_id: str
    name: str
    url: str | None
    kind: Literal[
        "website",
        "trader",
        "influencer",
        "academic",
        "repository",
        "directive",
        "general",
    ]
    verification: SourceVerification
    verification_note: str
    """What was attempted, when, and the outcome — e.g. the exact
    network-policy refusal. Never empty."""


@dataclass(frozen=True, slots=True, kw_only=True)
class StrategySpec:
    strategy_id: str
    original_name: str
    family: Family
    source_id: str
    source_url: str | None
    original_description: str
    """What the *source* says (or, for an unverified candidate, what the
    directive says the source is). Never Aurum's reconstruction."""
    provenance_class: ProvenanceClass | None
    """`None` means *unclassifiable until the source is read*: an unread
    candidate's rules are unknown, so calling them "partially specified"
    (B) would itself be an invented claim."""
    rule_provenance: str
    """Where each rule below came from, rule by rule where it matters."""
    content_type: ContentType
    source_verification: SourceVerification
    required_instruments: tuple[str, ...]
    min_data_level: DataLevel
    required_market_data: str
    timeframe: str
    entry_logic: str
    exit_logic: str
    stop_logic: str
    position_sizing: str
    session_requirements: str
    implementation_status: ImplementationStatus
    implementation_ref: str | None = None
    """Generator id in `strategy_lab.strategies` (or an existing Aurum
    module path for `existing_aurum_module`)."""
    data_readiness: DataReadiness = "unknown"
    reproducibility_status: ReproducibilityStatus = "not_applicable"
    initial_research_status: ResearchStatus = "UNTESTED"
    reconstruction_of: str | None = None
    """For a class-C entry: the candidate whose name inspired it. The
    reconstruction is never presented as that source's rules."""
    duplicate_group: str | None = None
    duplicate_kind: DuplicateKind | None = None
    blockers: tuple[str, ...] = ()
    missing_rules: tuple[str, ...] = ()
    """Rules the source does not specify (or that could not be read).
    A reconstruction must name every one it had to fill in."""
    notes: str = ""
    tags: tuple[str, ...] = field(default_factory=tuple)

    def __post_init__(self) -> None:
        if not self.strategy_id.strip():
            raise ValueError("strategy_id must be non-empty")
        if (
            self.provenance_class == "C"
            and self.reconstruction_of is None
            and (self.family != "baseline_control")
        ):
            # A reconstruction with nothing it reconstructs is really an
            # original hypothesis (class D) and must say so.
            raise ValueError(
                f"{self.strategy_id}: class C requires reconstruction_of; use class D "
                "for an original Aurum hypothesis"
            )
        if self.provenance_class == "A" and self.source_verification != "VERIFIED":
            raise ValueError(
                f"{self.strategy_id}: class A (exact source rules) requires a VERIFIED "
                f"source, got {self.source_verification}"
            )
        if (
            self.implementation_status == "implemented"
            and self.implementation_ref is None
        ):
            raise ValueError(
                f"{self.strategy_id}: implemented without implementation_ref"
            )
        if (self.duplicate_group is None) != (self.duplicate_kind is None):
            raise ValueError(
                f"{self.strategy_id}: duplicate_group and duplicate_kind go together"
            )
        if self.provenance_class == "C" and not self.missing_rules:
            raise ValueError(
                f"{self.strategy_id}: a reconstruction must list the rules it filled in"
            )
        if (
            self.provenance_class is None
            and self.implementation_status == "implemented"
        ):
            raise ValueError(
                f"{self.strategy_id}: an unclassified (unread) candidate cannot be "
                "implemented; implement a labelled reconstruction instead"
            )

"""Top-level research-unit reporting (Milestone 20). Assembles an
already-registered `ResearchUnit`, its lifecycle history, and whichever
already-computed `EvidenceReport`/`DiscoveryValidationReport` the caller
supplies into one dossier for presentation -- never recomputes any of
them itself. `EvidenceReport`/`DiscoveryValidationReport` are
deliberately not their own persisted database rows (mirrors `research.
reports.generate_family_validation_report`'s own "not persisted as its
own row" precedent) -- only the research unit's definition and its
discrete lifecycle/evidence-grade/promotion-recommendation *events* are
ever written to the `discovery` schema.
"""

from __future__ import annotations

from dataclasses import dataclass

from aurum_core.discovery.evidence import EvidenceReport, GradedEvidenceReport
from aurum_core.discovery.lifecycle import list_status_history
from aurum_core.discovery.research_unit import ResearchUnit, get_research_unit
from aurum_core.discovery.validation import DiscoveryValidationReport


@dataclass(frozen=True, slots=True, kw_only=True)
class ResearchUnitDossier:
    research_unit: ResearchUnit
    status_history: tuple[dict[str, str], ...]
    evidence_report: EvidenceReport | None
    graded_evidence: GradedEvidenceReport | None
    validation_report: DiscoveryValidationReport | None


def generate_research_unit_dossier(
    unit_id: str,
    *,
    evidence_report: EvidenceReport | None = None,
    graded_evidence: GradedEvidenceReport | None = None,
    validation_report: DiscoveryValidationReport | None = None,
) -> ResearchUnitDossier:
    return ResearchUnitDossier(
        research_unit=get_research_unit(unit_id),
        status_history=list_status_history(unit_id),
        evidence_report=evidence_report,
        graded_evidence=graded_evidence,
        validation_report=validation_report,
    )

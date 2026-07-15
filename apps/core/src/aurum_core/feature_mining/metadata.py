"""`FeatureMetadata` (Milestone 21 task brief "Feature Metadata") — the
twelve mandatory fields every registered feature exposes, plus the
definition-level reproducibility fingerprint (distinct from
`FeatureResult`'s own per-computation fingerprint, which additionally
incorporates the actual bars supplied — see `engine.py`).
"""

from __future__ import annotations

from dataclasses import dataclass
from hashlib import sha256
from json import dumps

from aurum_core.feature_mining.categories import ALL_FEATURE_CATEGORIES, FeatureCategory
from aurum_core.feature_mining.feature import ALL_REQUIRED_INPUTS


class MetadataError(ValueError):
    """A `FeatureMetadata` construction violated this module's rules."""


def compute_feature_definition_fingerprint(
    *,
    feature_id: str,
    version: str,
    description: str,
    required_inputs: tuple[str, ...],
) -> str:
    """Content-addressed hash over a feature *definition* (never the
    data it computes over) — mirrors `challenger.champions.
    compute_champion_fingerprint`/`discovery.research_unit.
    compute_research_unit_fingerprint`'s own "sha256 over sorted JSON"
    pattern exactly. Two features declaring an identical definition
    always fingerprint identically, regardless of registration order."""
    payload = {
        "feature_id": feature_id,
        "version": version,
        "description": description,
        "required_inputs": sorted(required_inputs),
    }
    return sha256(dumps(payload, sort_keys=True).encode("utf-8")).hexdigest()


@dataclass(frozen=True, slots=True, kw_only=True)
class FeatureMetadata:
    feature_id: str
    version: str
    category: FeatureCategory
    description: str
    deterministic: bool
    warmup_length: int
    required_inputs: tuple[str, ...]
    supported_instruments: tuple[str, ...]
    supported_timeframes: tuple[str, ...]
    reproducibility_fingerprint: str
    computational_complexity: str
    evidence_grade: str | None

    def __post_init__(self) -> None:
        if not self.feature_id.strip():
            raise MetadataError("feature_id must be a non-empty string")
        if not self.version.strip():
            raise MetadataError("version must be a non-empty string")
        if self.category not in ALL_FEATURE_CATEGORIES:
            raise MetadataError(
                f"category must be one of {sorted(ALL_FEATURE_CATEGORIES)}, "
                f"got {self.category!r}"
            )
        if not self.description.strip():
            raise MetadataError("description must be a non-empty string")
        if self.warmup_length < 1:
            raise MetadataError("warmup_length must be >= 1")
        if any(i not in ALL_REQUIRED_INPUTS for i in self.required_inputs):
            raise MetadataError(
                f"required_inputs entries must be a subset of "
                f"{sorted(ALL_REQUIRED_INPUTS)}, got {self.required_inputs}"
            )
        if len(self.supported_instruments) == 0:
            raise MetadataError("supported_instruments must contain at least one entry")
        if len(self.supported_timeframes) == 0:
            raise MetadataError("supported_timeframes must contain at least one entry")
        if not self.computational_complexity.strip():
            raise MetadataError("computational_complexity must be a non-empty string")


def build_feature_metadata(
    *,
    feature_id: str,
    version: str,
    category: FeatureCategory,
    description: str,
    warmup_length: int,
    required_inputs: tuple[str, ...],
    supported_instruments: tuple[str, ...] = ("*",),
    supported_timeframes: tuple[str, ...] = ("*",),
    computational_complexity: str = "O(n)",
    evidence_grade: str | None = None,
) -> FeatureMetadata:
    """Convenience constructor computing the definition fingerprint
    itself, so every registration site (`volatility.py`, `momentum.py`,
    ...) states its own fields once, never a separately-computed,
    possibly-drifting fingerprint. `supported_instruments`/
    `supported_timeframes` default to `("*",)` — "any" — since this
    module registers no closed instrument/timeframe vocabulary of its
    own (that scope lives one layer up, in `discovery.vocabulary`, which
    this module has no import path to)."""
    fingerprint = compute_feature_definition_fingerprint(
        feature_id=feature_id,
        version=version,
        description=description,
        required_inputs=required_inputs,
    )
    return FeatureMetadata(
        feature_id=feature_id,
        version=version,
        category=category,
        description=description,
        deterministic=True,
        warmup_length=warmup_length,
        required_inputs=required_inputs,
        supported_instruments=supported_instruments,
        supported_timeframes=supported_timeframes,
        reproducibility_fingerprint=fingerprint,
        computational_complexity=computational_complexity,
        evidence_grade=evidence_grade,
    )

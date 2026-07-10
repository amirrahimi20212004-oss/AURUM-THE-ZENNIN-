"""Reproducibility fingerprint (docs/04 §9). Persisted for every
completed pipeline run before the run may close (P-07).

Milestone 1 honesty note: strategies, the risk engine, the feature
engine, and calendar ingestion do not exist yet (all excluded from this
milestone's scope). Their fingerprint fields
(`strategy_version`, `risk_profile_version`, the five `feature_*_version`
fields, `news_calendar_version`) are `None` for every run in this phase
— not a placeholder value, an honest absence, because no such version
was evaluated. `configuration_version`, `dataset_versions`,
`evaluation_time`, `source_candle_ids`, `application_commit_hash`,
`correlation_id`, and `clock_mode` are always populated: these are the
fields a Phase 1 walking-skeleton run genuinely has.
"""

from dataclasses import dataclass
from datetime import datetime

from aurum_core.common.time import require_utc

_VALID_CLOCK_MODES = frozenset({"real", "simulated"})


def _require_nonempty(value: str, *, field_name: str) -> str:
    if not value.strip():
        raise ValueError(f"{field_name} must be a non-empty string")
    return value


@dataclass(frozen=True, slots=True, kw_only=True)
class ReproducibilityFingerprint:
    correlation_id: str
    clock_mode: str
    evaluation_time: datetime
    source_candle_ids: tuple[str, ...]
    configuration_version: str
    dataset_versions: str
    application_commit_hash: str
    strategy_version: str | None = None
    risk_profile_version: str | None = None
    feature_definition_version: str | None = None
    feature_engine_version: str | None = None
    feature_schema_version: str | None = None
    feature_vector_schema_version: str | None = None
    feature_configuration_version: str | None = None
    news_calendar_version: str | None = None
    rng_seed: int | None = None

    def __post_init__(self) -> None:
        _require_nonempty(self.correlation_id, field_name="correlation_id")
        if self.clock_mode not in _VALID_CLOCK_MODES:
            raise ValueError(
                f"clock_mode must be one of {sorted(_VALID_CLOCK_MODES)}, "
                f"got {self.clock_mode!r}"
            )
        require_utc(self.evaluation_time, field_name="evaluation_time")
        if len(self.source_candle_ids) == 0:
            raise ValueError("source_candle_ids must contain at least one entry")
        _require_nonempty(
            self.configuration_version, field_name="configuration_version"
        )
        _require_nonempty(self.dataset_versions, field_name="dataset_versions")
        _require_nonempty(
            self.application_commit_hash, field_name="application_commit_hash"
        )

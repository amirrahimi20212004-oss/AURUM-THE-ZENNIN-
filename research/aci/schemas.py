"""ACI record schemas and contracts (WS-A §1–§4; consolidated review §6).

Every fact carries source_event_time / source_available_time / received_at / effective_available_at (UTC ns;
TIMESTAMP_SPEC.md) and an epistemic label. recorded_time is METADATA and is
never part of a content hash. GMI-3 record types (prediction, outcome, forecast evaluation, decision) are RESERVED:
they are deliberately not defined here (owner AR-4).
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, field, replace
from typing import Any

from .canon import chash

LABELS = ("OBSERVED", "PROXY", "INFERRED", "INTERPRETED", "RETROSPECTIVE", "METADATA")
EVIDENCE_MODES = ("REPLAY", "LIVE_OBSERVATION", "FORWARD_INDEPENDENT")        # GR-31 (draft addendum, not ratified)
IGNORANCE = ("UNAVAILABLE", "UNCALIBRATED", "NO_COMPARABLE_HISTORY", "NOT_ASSESSABLE", "INSUFFICIENT_EVIDENCE",
             "insufficient_data")                                                 # GR-35 (draft)
FACT_KINDS = ("MEASUREMENT", "SCHEDULE", "STATUS")
QUALITY = ("OK", "DEGRADED", "UNAVAILABLE", "DELAYED_RECEIPT", "LATE_AFTER_FRONTIER")
RECEIPT_BASIS = ("OBSERVED_RECEIPT", "ASSUMED_AT_SOURCE_AVAILABILITY")
RESERVED_GMI3 = ("PredictionRecord", "OutcomeRecord", "ForecastEvaluationRecord", "DecisionRecord")
FORBIDDEN_PREDICTIVE_KEYS = ("forecast", "prediction", "predicted", "p_up", "signal", "direction_call", "trade",
                             "buy", "sell", "expected_return")


class SchemaError(ValueError):
    pass


def _need(cond, msg):
    if not cond:
        raise SchemaError(msg)


@dataclass(frozen=True)
class Fact:
    """ObservationRecord (OBS). Identity = (source, series, key, source_event_time, vintage).

    Four times, kept distinct (ACI timestamp spec v1.1, `TIMESTAMP_SPEC.md`):
    * source_event_time      what the datum describes (from the source; never changed);
    * source_available_time  when the source's documented availability rule says it could first be known (never
                             changed);
    * received_at            when Aurum received it (set once at ingestion; None until then);
    * effective_available_at the only time used for visibility, computed once at ingestion (§2 of the spec) and
                             stored. It is never earlier than source_available_time or received_at.
    A correction is a new vintage with revision_of = the content id of the version it corrects.
    """
    source: str
    series: str
    key: str
    source_event_time: int
    source_available_time: int
    vintage: int
    kind: str
    payload: dict
    label: str = "OBSERVED"
    quality: str = "OK"
    received_at: int | None = None
    effective_available_at: int | None = None
    receipt_basis: str | None = None   # OBSERVED_RECEIPT | ASSUMED_AT_SOURCE_AVAILABILITY (replay of held data)
    revision_of: str | None = None

    def identity(self) -> tuple:
        return (self.source, self.series, self.key, self.source_event_time, self.vintage)

    def base_identity(self) -> tuple:
        return (self.source, self.series, self.key, self.source_event_time)

    def content_id(self) -> str:
        """Hash of the delivered content. Excludes received_at, effective_available_at, receipt_basis and quality,
        which describe delivery, not content."""
        return chash(dict(source=self.source, series=self.series, key=self.key, source_event_time=self.source_event_time,
                          source_available_time=self.source_available_time, vintage=self.vintage, kind=self.kind,
                          payload=self.payload, label=self.label, revision_of=self.revision_of))

    def validate(self) -> "Fact":
        for t in (self.source_event_time, self.source_available_time, self.vintage):
            _need(isinstance(t, int) and not isinstance(t, bool), "times and vintage must be integers")
        _need(self.kind in FACT_KINDS, f"unknown fact kind {self.kind}")
        _need(self.label in LABELS and self.label != "INTERPRETED", "a Fact cannot be INTERPRETED (GR-34)")
        _need(self.quality in QUALITY, f"unknown quality {self.quality}")
        if self.kind == "MEASUREMENT":
            _need(self.source_available_time >= self.source_event_time,
                  "a measurement cannot be available before it happened")
        _need(isinstance(self.payload, dict), "payload must be a dict")
        _need((self.received_at is None) == (self.effective_available_at is None),
              "received_at and effective_available_at are set together, at ingestion")
        if self.effective_available_at is not None:
            _need(self.effective_available_at >= self.received_at, "effective availability before receipt (backdating)")
            _need(self.effective_available_at >= self.source_available_time,
                  "effective availability before source availability (backdating)")
            _need(self.receipt_basis in RECEIPT_BASIS, "receipt_basis required once ingested")
        _need(self.vintage == 1 or self.revision_of is not None, "a correction (vintage > 1) must cite revision_of")
        return self

    def to_json(self) -> dict:
        return asdict(self)


@dataclass(frozen=True)
class DerivedRecord:
    """Output of a derived stream (BRE / MSE / XMR-type context). Hash excludes recorded_time (not stored)."""
    stream: str
    version: str
    eval_time: int
    payload: dict
    inputs_hash: str
    label: str = "OBSERVED"
    evidence_mode: str = "REPLAY"

    def validate(self) -> "DerivedRecord":
        _need(self.label in LABELS, "bad label")
        _need(self.evidence_mode in EVIDENCE_MODES, "bad evidence mode")
        _need(not any(k in FORBIDDEN_PREDICTIVE_KEYS for k in self.payload), "predictive field in a derived record")
        return self

    def record_hash(self) -> str:
        return chash(asdict(self))


@dataclass(frozen=True)
class WatermarkRecord:
    stream: str
    version: str
    watermark: int
    segments: tuple
    state_hash: str
    label: str = "METADATA"


@dataclass(frozen=True)
class HealthRecord:
    stream: str
    t: int
    counts: dict
    label: str = "METADATA"


@dataclass(frozen=True)
class FindingRecord:
    """EME research memory. Cites ledger / repository rows only (GR-34); never an AI interpretation."""
    finding_id: str
    source_kind: str                  # REGISTRY_ROW | FINDINGS_MAP_ROW | KNOWLEDGE_BASE
    experiment_id: str
    family: str
    finding_class: str
    status: str
    verdict: str
    hypothesis: str
    mechanism: str
    data_exposure: str
    learned_at: int
    learned_at_basis: str
    evidence_refs: tuple
    label: str = "METADATA"
    evidence_mode: str = "REPLAY"

    def validate(self) -> "FindingRecord":
        _need(self.source_kind in ("REGISTRY_ROW", "FINDINGS_MAP_ROW", "KNOWLEDGE_BASE"), "bad source kind")
        _need(len(self.evidence_refs) > 0, "a finding must cite at least one repository record")
        _need(not any(str(r).startswith("interpretation:") for r in self.evidence_refs),
              "findings cannot cite InterpretationRecords (GR-34)")
        return self

    def content_hash(self) -> str:
        return chash(asdict(self))


@dataclass(frozen=True)
class EpisodeIndexEntry:
    """EME episode index: signature known at anchor_time; each outcome visible only from its own available_time."""
    episode_id: str
    anchor_time: int
    signature_cat: dict
    signature_num: dict
    outcomes: tuple                   # ({"name", "value", "available_time"}, ...)
    source: str
    label: str = "OBSERVED"

    def validate(self) -> "EpisodeIndexEntry":
        for o in self.outcomes:
            _need(o["available_time"] >= self.anchor_time, "an outcome cannot be available before its anchor")
        return self


@dataclass(frozen=True)
class AnalogueResult:
    """Descriptive retrieval result. predictive_status is always NOT_ESTABLISHED in AR-5 (no forecaster exists)."""
    query_time: int
    status: str                       # OK or an IGNORANCE value
    neighbours: tuple
    effective_n: float
    outcome_summary: dict
    base_summary: dict
    ood: bool
    nearest_distance: float | None
    ood_threshold: float | None
    n_visible: int
    predictive_status: str = "NOT_ESTABLISHED"
    label: str = "OBSERVED"

    def validate(self) -> "AnalogueResult":
        _need(self.predictive_status == "NOT_ESTABLISHED", "analogue retrieval is descriptive only (AR-5)")
        _need(self.status == "OK" or self.status in IGNORANCE, "bad status")
        return self


@dataclass(frozen=True)
class InterpretationRecord:
    """AI-plane output schema (text + enums only). Defined for contract checks; ai_gateway is a stub; no AI is called."""
    text: str
    enums: dict
    model_id: str
    prompt_hash: str
    contamination: str                # CONTAMINATED_HISTORICAL | FORWARD
    label: str = "INTERPRETED"

    def validate(self) -> "InterpretationRecord":
        _need(self.label == "INTERPRETED", "interpretations are always INTERPRETED")
        _need(self.contamination in ("CONTAMINATED_HISTORICAL", "FORWARD"), "contamination flag required")
        for v in self.enums.values():
            _need(isinstance(v, str), "interpretation enums must be strings; numbers are forbidden (GR-01, GR-34)")
        return self


__all__ = ["Fact", "DerivedRecord", "WatermarkRecord", "HealthRecord", "FindingRecord", "EpisodeIndexEntry",
           "AnalogueResult", "InterpretationRecord", "SchemaError", "LABELS", "EVIDENCE_MODES", "IGNORANCE",
           "RESERVED_GMI3", "FORBIDDEN_PREDICTIVE_KEYS", "replace", "field", "Any"]

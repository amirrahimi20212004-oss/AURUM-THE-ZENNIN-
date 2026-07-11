"""`EvaluatedSetupCandidate` — the pipeline-enriched candidate record
(Milestone 5 task's "Canonical SetupCandidate" field list).

A strategy's `evaluate()` returns only the framework's minimal
`SetupCandidate` (`strategies/framework/outputs.py`, unchanged since
Milestone 4): `strategy_id`, `strategy_version`, `direction`,
`entry_type`/`entry_price`, `stop_price`, `target_price`,
`entry_valid_until`, `trigger_candle_id`, `source_candle_ids`,
`rule_trace`, `regime_record_ref`, `feature_vector_ref`,
`evaluation_time`. A strategy never attaches identity/lineage
references beyond that — doing so would mean the strategy is
publishing or self-referencing outside `MarketView`, both explicitly
forbidden ("Strategies never: publish, rank themselves...").

Attaching the remaining canonical fields (`setup_id`,
`fingerprint_reference`, `market_snapshot_reference`,
`evidence_references`, `explanation_reference`) is therefore the
pipeline's job, done once, right after a strategy returns a candidate
and before validation/ranking ever see it. This module is that one
enrichment step — every field below maps onto the task's canonical
list:

| Task field                  | Source                                                          |
|------------------------------|------------------------------------------------------------------|
| `strategy_id`                | `raw.strategy_id`                                                 |
| `strategy_version`            | `raw.strategy_version`                                            |
| `setup_id`                    | `risk.compute_candidate_params_hash(raw)` — the same deterministic hash already used to key risk decisions (P-05); "same setup" and "same risk decision key" are one notion, not two |
| `direction`                   | `raw.direction`                                                   |
| `entry_model` / `stop_model` / `target_model` | `raw.entry_type`+`raw.entry_price` / `raw.stop_price` / `raw.target_price` — v0.1 models are single scalar price levels, per DOC-14 §9's E-01/S-01/T-01 |
| `expiry`                      | `raw.entry_valid_until`                                           |
| `evaluation_time`             | `raw.evaluation_time`                                             |
| `feature_vector_reference`    | `raw.feature_vector_ref`                                          |
| `regime_reference`            | `raw.regime_record_ref`                                           |
| `fingerprint_reference`       | `correlation_id` of the run that produced this candidate — joins to `decisions.fingerprints` |
| `market_snapshot_reference`   | `None` this milestone — honest absence, not fabrication: `intelligence.create_feature_regime_snapshot` exists for offline/research dataset snapshots (DOC-04 §6) but a live per-evaluation snapshot is not wired into the coordinator loop |
| `evidence_references`         | `raw.source_candle_ids` — the candles the strategy's decision was actually based on |
| `explanation_reference`       | `None` this milestone — no `ai_gateway` narrative-generation is wired (out of scope: "no AI trade generation"); the field exists so a future advisory explanation can be attached without a schema change |
| `deterministic_reason_codes`  | `raw.rule_trace`                                                  |
"""

from dataclasses import dataclass
from datetime import datetime

from aurum_core.risk import compute_candidate_params_hash
from aurum_core.strategies.framework import SetupCandidate


@dataclass(frozen=True, slots=True, kw_only=True)
class EvaluatedSetupCandidate:
    raw: SetupCandidate
    correlation_id: str
    market_snapshot_reference: str | None = None
    explanation_reference: str | None = None

    def __post_init__(self) -> None:
        if not self.correlation_id.strip():
            raise ValueError("correlation_id must be a non-empty string")

    @property
    def setup_id(self) -> str:
        return compute_candidate_params_hash(self.raw)

    @property
    def strategy_id(self) -> str:
        return self.raw.strategy_id

    @property
    def strategy_version(self) -> str:
        return self.raw.strategy_version

    @property
    def direction(self) -> str:
        return self.raw.direction

    @property
    def evaluation_time(self) -> datetime:
        return self.raw.evaluation_time

    @property
    def expiry(self) -> datetime:
        return self.raw.entry_valid_until

    @property
    def regime_reference(self) -> str | None:
        return self.raw.regime_record_ref

    @property
    def feature_vector_reference(self) -> str | None:
        return self.raw.feature_vector_ref

    @property
    def fingerprint_reference(self) -> str:
        return self.correlation_id

    @property
    def evidence_references(self) -> tuple[str, ...]:
        return self.raw.source_candle_ids

    @property
    def deterministic_reason_codes(self) -> tuple[str, ...]:
        return self.raw.rule_trace

    @property
    def leg_key(self) -> tuple[str, str, str] | None:
        """`(strategy_id, first_source_candle_id, second_source_candle_id)`
        — a strategy-agnostic proxy for "same underlying setup opportunity"
        used for duplicate-per-leg suppression (DOC-14 §7 C-08's "one
        attempt per leg", OD-6). `None` when a strategy supplies fewer
        than two source candles (nothing to key on)."""
        if len(self.raw.source_candle_ids) < 2:
            return None
        return (
            self.raw.strategy_id,
            self.raw.source_candle_ids[0],
            self.raw.source_candle_ids[1],
        )


def evaluate_candidate_reference(
    *, candidate: SetupCandidate, correlation_id: str
) -> EvaluatedSetupCandidate:
    return EvaluatedSetupCandidate(raw=candidate, correlation_id=correlation_id)

"""The continuous research loop (directive §14).

    OBSERVE -> FORM HYPOTHESIS -> DEFINE EXPERIMENT -> VERIFY DATA ->
    EXECUTE -> ANALYSE -> DIAGNOSE FAILURE -> GENERATE FOLLOW-UP ->
    PRIORITISE -> REPEAT

Bounded by construction, never open-ended recursion:

* a shared budget (experiments, wall clock) across every cycle;
* each (strategy, instrument) family gets one entry grid, at most one
  exit grid, at most one round of follow-ups, and **exactly one**
  validation look — the loop cannot re-optimise against a window it
  has already used to judge;
* the loop stops when a cycle produces no new experiment (no new
  information), when the budget is spent, or when cancelled;
* it never touches a holdout — opening one needs a named human
  (`data.splits.HoldoutLedger.record_unlock`);
* P836: once a family's development stage concludes, its best variant
  gets one conditional-edge study and one recency study, each in its own
  `COND::` / `RECENCY::` family (so they never dilute or inflate the base
  family's multiple-testing count); a PROMISING conditional filter gets
  exactly one frozen validation look, like any other family.

AI agents may *propose* hypotheses into research memory; nothing here
executes a proposal without it passing the same data, provenance and
budget gates, and no AI output changes a computed number or a verdict.
"""

from __future__ import annotations

import json
import time
from collections.abc import Callable
from dataclasses import asdict, dataclass, field, replace
from pathlib import Path
from typing import Any

from aurum_core.strategy_lab.data.manifest import DatasetManifest, manifest_path
from aurum_core.strategy_lab.orchestration.conditional_runs import (
    CONDITIONAL_PREFIX,
    RECENCY_PREFIX,
)
from aurum_core.strategy_lab.orchestration.config import DatasetEntry, LabConfig
from aurum_core.strategy_lab.orchestration.experiment import (
    CONDITIONAL_GENERATOR,
    ENGINEERING_PREFIX,
    PAIRS_GENERATOR,
    RECENCY_GENERATOR,
    DatasetRef,
    ExperimentSpec,
)
from aurum_core.strategy_lab.orchestration.ledger import ResearchMemory
from aurum_core.strategy_lab.orchestration.plans import PLANS, ExitSpec, Plan
from aurum_core.strategy_lab.orchestration.priorities import PriorityInput, score
from aurum_core.strategy_lab.orchestration.scheduler import (
    ParallelResearchScheduler,
    SessionStats,
)
from aurum_core.strategy_lab.registry.catalog import CATALOG_BY_ID
from aurum_core.strategy_lab.registry.models import StrategySpec
from aurum_core.strategy_lab.strategies import GENERATORS
from aurum_core.strategy_lab.validation.statistics import benjamini_hochberg
from aurum_core.strategy_lab.validation.verdict import FDR_Q, MIN_ECONOMIC_EDGE_R
from aurum_core.strategy_lab.vocabulary import (
    StatusTransitionError,
    data_level_satisfies,
)

FOLLOW_UP_MIN_BUCKET_TRADES = 30


def required_aux(plan: Plan) -> tuple[str, ...]:
    if plan.generator_id == PAIRS_GENERATOR:
        return ("leg_b",)
    return GENERATORS[plan.generator_id].requires_aux


def needs_real_volume(plan: Plan) -> bool:
    return (
        plan.generator_id != PAIRS_GENERATOR
        and GENERATORS[plan.generator_id].requires_real_volume
    )


def supports_signal_exit(plan: Plan) -> bool:
    return (
        plan.generator_id != PAIRS_GENERATOR
        and GENERATORS[plan.generator_id].supports_signal_exit
    )


def normalise_symbol(text: str) -> str:
    return "".join(ch for ch in text.upper() if ch.isalnum())


def instrument_matches(
    spec: StrategySpec, entry: DatasetEntry, manifest: DatasetManifest
) -> bool:
    wanted = {normalise_symbol(i) for i in spec.required_instruments}
    if "ANY" in wanted or "ANYWITHBASESTRATEGYCANDIDATES" in wanted:
        return True
    have = {normalise_symbol(a) for a in entry.aliases} | {
        normalise_symbol(manifest.instrument)
    }
    return bool(wanted & have)


@dataclass(slots=True)
class LoopReport:
    cycles: int = 0
    sessions: list[dict[str, Any]] = field(default_factory=list)
    enqueued: int = 0
    blocked_pairs: list[dict[str, str]] = field(default_factory=list)
    follow_ups: int = 0
    validations_enqueued: int = 0
    conditional_enqueued: int = 0
    stop_reason: str = ""
    cross_family_fdr: dict[str, Any] = field(default_factory=dict)


class ResearchLoop:
    def __init__(
        self,
        config: LabConfig,
        *,
        log: Callable[[str], None] = print,
        mirror: Any | None = None,
    ) -> None:
        self.cfg = config
        self.log = log
        self.state_dir = config.state_dir
        self.state_dir.mkdir(parents=True, exist_ok=True)
        self.memory = ResearchMemory(self.state_dir / "memory.jsonl")
        self.scheduler = ParallelResearchScheduler(
            self.state_dir,
            budget=config.budget,
            on_result=self._on_result,
            mirror=mirror,
            log=log,
        )
        self.store = self.scheduler.store
        self.report = LoopReport()
        self._manifests: dict[str, DatasetManifest] = {}
        self._entries: dict[str, DatasetEntry] = {}
        self._dataset_for_family: dict[str, list[str]] = {}

    def family(self, strategy_id: str, instrument_key: str) -> str:
        base = f"{strategy_id}@{instrument_key}"
        return ENGINEERING_PREFIX + base if self.cfg.engineering_mode else base

    # ------------------------------------------------------------ OBSERVE
    def observe(self) -> None:
        for entry in self.cfg.datasets:
            mpath = manifest_path(entry.file)
            if not entry.file.exists() or not mpath.exists():
                self.memory.limitation(
                    "data",
                    kind="dataset_missing",
                    detail=f"{entry.file} or its manifest is missing",
                )
                continue
            manifest = DatasetManifest.from_json(mpath.read_text(encoding="utf-8"))
            key = f"{entry.instrument_key}@{manifest.timeframe_seconds}"
            if key not in self._manifests:
                self._manifests[key] = manifest
                self._entries[key] = entry
                seen = {
                    r["body"].get("detail")
                    for r in self.memory.records()
                    if r["kind"] == "limitation"
                }
                for kind, detail in self._data_limitations(manifest):
                    text = f"{manifest.dataset_id}: {detail}"
                    if text not in seen:
                        self.memory.limitation(
                            entry.instrument_key, kind=kind, detail=text
                        )

    @staticmethod
    def _data_limitations(m: DatasetManifest) -> list[tuple[str, str]]:
        out: list[tuple[str, str]] = []
        if m.data_level == "L1":
            out.append(
                (
                    "data_level",
                    "L1 only: spread is an assumption; no order-flow, depth or options research",
                )
            )
        if m.volume_type != "real_volume":
            out.append(
                (
                    "volume",
                    f"volume_type={m.volume_type}: volume-based strategies are blocked",
                )
            )
        if m.contract_type == "cfd":
            out.append(
                (
                    "contract_type",
                    "CFD prices: never interchangeable with exchange futures",
                )
            )
        if m.source_origin != "real_market":
            out.append(
                (
                    "provenance",
                    f"source_origin={m.source_origin}: engineering use only, never evidence",
                )
            )
        return out

    # ------------------------------------------------------------ HYPOTHESES
    def candidates(self) -> list[tuple[float, Plan, str, dict[str, Any]]]:
        statuses = self.memory.all_statuses()
        tested_groups = {
            CATALOG_BY_ID[r["strategy_id"]].duplicate_group
            for r in self.store.rows("state='SUCCEEDED'")
            if r["strategy_id"] in CATALOG_BY_ID
        }
        out: list[tuple[float, Plan, str, dict[str, Any]]] = []
        for plan in PLANS.values():
            if (
                self.cfg.strategies is not None
                and plan.strategy_id not in self.cfg.strategies
            ):
                continue
            spec = CATALOG_BY_ID[plan.strategy_id]
            for key, manifest in self._manifests.items():
                entry = self._entries[key]
                if (
                    entry.role != "primary"
                    or manifest.timeframe_seconds not in plan.timeframes_seconds
                ):
                    continue
                if not instrument_matches(spec, entry, manifest):
                    continue
                family = self.family(plan.strategy_id, entry.instrument_key)
                status = statuses[family].status if family in statuses else "UNTESTED"
                blocked = self.verify(plan, spec, entry, manifest)
                pi = PriorityInput(
                    spec=spec,
                    plan=plan,
                    status=status,
                    data_ok=blocked is None,
                    expected_trades=None,
                    duplicate_group_already_tested=spec.duplicate_group
                    in tested_groups,
                    n_variants=len(plan.stage1_variants()),
                )
                total, breakdown = score(pi)
                out.append(
                    (
                        total,
                        plan,
                        key,
                        breakdown | ({"blocked": blocked} if blocked else {}),
                    )
                )
        out.sort(key=lambda x: (-x[0], x[1].strategy_id, x[2]))
        return out

    # ------------------------------------------------------------ VERIFY DATA
    def verify(
        self, plan: Plan, spec: StrategySpec, entry: DatasetEntry, m: DatasetManifest
    ) -> str | None:
        if m.source_origin != "real_market" and not self.cfg.engineering_mode:
            return f"source_origin={m.source_origin} (not real_market)"
        if not data_level_satisfies(m.data_level, spec.min_data_level):
            return f"needs {spec.min_data_level}, dataset is {m.data_level}"
        if needs_real_volume(plan) and m.volume_type != "real_volume":
            return f"needs real exchange volume, dataset has {m.volume_type}"
        aux_names = required_aux(plan)
        if aux_names:
            mapping = self.cfg.aux.get(plan.strategy_id, {})
            aux_key = mapping.get(entry.instrument_key)
            if (
                aux_key is None
                or f"{aux_key}@{m.timeframe_seconds}" not in self._manifests
            ):
                return f"needs aux series {aux_names} (configure 'aux' for {plan.strategy_id})"
        return None

    # ------------------------------------------------------------ DEFINE
    def _ref(self, key: str) -> DatasetRef:
        m = self._manifests[key]
        e = self._entries[key]
        return DatasetRef(
            path=str(e.file),
            fingerprint=m.fingerprint,
            dataset_id=m.dataset_id,
            instrument_key=e.instrument_key,
        )

    def _aux_key(self, plan: Plan, entry: DatasetEntry, tf: int) -> str | None:
        aux_key = self.cfg.aux.get(plan.strategy_id, {}).get(entry.instrument_key)
        key = f"{aux_key}@{tf}"
        return key if aux_key is not None and key in self._manifests else None

    def _aux_for(
        self, plan: Plan, entry: DatasetEntry, tf: int
    ) -> tuple[tuple[str, DatasetRef], ...]:
        names = required_aux(plan)
        if plan.generator_id in GENERATORS:
            names = names + GENERATORS[plan.generator_id].optional_aux
        key = self._aux_key(plan, entry, tf) if names else None
        if key is None:
            return ()
        return tuple((name, self._ref(key)) for name in names)

    def _spec(
        self,
        plan: Plan,
        key: str,
        params: dict[str, Any],
        exit_spec: ExitSpec,
        *,
        partition: str = "development",
        stage: str = "entry_grid",
        parent: str | None = None,
        note: str = "",
        regime_filter: tuple[tuple[str, tuple[str, ...]], ...] = (),
        replication_of: str | None = None,
        replication_reason: str | None = None,
    ) -> ExperimentSpec | None:
        manifest = self._manifests[key]
        entry = self._entries[key]
        policy = exit_spec.to_policy(manifest.timeframe_seconds)
        if policy is None:
            return None
        if policy["signal_exit"] and not supports_signal_exit(plan):
            return None
        aux_cost = None
        if plan.generator_id == PAIRS_GENERATOR:
            aux_key = self._aux_key(plan, entry, manifest.timeframe_seconds)
            if aux_key is None:
                return None
            aux_cost = asdict(self._entries[aux_key].cost)
        return ExperimentSpec(
            strategy_id=plan.strategy_id,
            generator_id=plan.generator_id,
            params=params,
            exit_policy=policy,
            cost=asdict(entry.cost),
            dataset=self._ref(key),
            partition=partition,  # type: ignore[arg-type]
            family_id=self.family(plan.strategy_id, entry.instrument_key),
            n_controls=self.cfg.n_controls,
            aux=self._aux_for(plan, entry, manifest.timeframe_seconds),
            aux_cost=aux_cost,
            engineering_mode=self.cfg.engineering_mode,
            regime_filter=regime_filter,
            replication_of=replication_of,
            replication_reason=replication_reason,
            parent_experiment_id=parent,
            hypothesis_note=note,
            design_stage=stage,
        )

    def enqueue_entry_grid(
        self, plan: Plan, key: str, priority: float, breakdown: dict[str, float]
    ) -> int:
        entry = self._entries[key]
        family = self.family(plan.strategy_id, entry.instrument_key)
        spec = CATALOG_BY_ID[plan.strategy_id]
        if self.memory.status_of(family) is None:
            self.memory.hypothesis(
                family,
                statement=f"{spec.original_name} has positive net expectancy on {entry.instrument_key} after costs",
                rationale=f"{spec.rule_provenance} | priority breakdown {json.dumps(breakdown)}",
                origin="registry",
            )
        n = 0
        for params in plan.stage1_variants():
            es = self._spec(
                plan, key, params, plan.default_exit, note="stage-1 entry grid"
            )
            if es is not None and self.store.enqueue(
                es, priority=priority, enqueued_by="loop:entry_grid"
            ):
                n += 1
        self._dataset_for_family.setdefault(family, []).append(key)
        return n

    # ------------------------------------------------------------ ANALYSE / DIAGNOSE / FOLLOW-UP
    def _family_dev(self, family: str) -> tuple[list[dict[str, Any]], bool]:
        rows = self.store.rows("family_id=? AND partition='development'", (family,))
        pending = any(r["state"] in ("QUEUED", "RUNNING") for r in rows)
        return rows, pending

    def _on_result(self, result: dict[str, Any], spec: ExperimentSpec) -> None:
        family = spec.family_id
        if "blocked" in result:
            self.memory.limitation(family, kind="blocked", detail=result["blocked"])
            self._set_status(
                family,
                "BLOCKED",
                reason=result["blocked"],
                evidence=[result["experiment_id"]],
            )
            return
        if spec.generator_id in (CONDITIONAL_GENERATOR, RECENCY_GENERATOR):
            self._on_p836_result(result, spec)
            return
        if spec.partition == "development":
            self._advance_family(spec)
        elif spec.partition == "validation":
            self._conclude_validation(result, spec)

    def _set_status(
        self, subject: str, status: str, *, reason: str, evidence: list[str]
    ) -> None:
        try:
            self.memory.set_status(subject, status, reason=reason, evidence=evidence)
        except StatusTransitionError as exc:
            self.memory.limitation(
                subject, kind="status_not_changed", detail=f"{status}: {exc}"
            )

    def _advance_family(self, spec: ExperimentSpec) -> None:
        family = spec.family_id
        rows, pending = self._family_dev(family)
        if pending:
            return
        plan = PLANS[spec.strategy_id]
        done = [r for r in rows if r["state"] == "SUCCEEDED"]
        stages = {
            r["experiment_id"]: json.loads(r["spec_json"]).get(
                "design_stage", "entry_grid"
            )
            for r in rows
        }
        if not done:
            self._set_status(
                family,
                "BLOCKED",
                reason="no development experiment completed",
                evidence=[r["experiment_id"] for r in rows],
            )
            return
        results = {
            r["experiment_id"]: self.store.result(r["experiment_id"]) or {}
            for r in done
        }
        ids = sorted(results)
        pvals = [
            ((results[i].get("bootstrap") or {}).get("p_value_le_zero") or 1.0)
            for i in ids
        ]
        qvals = dict(zip(ids, benjamini_hochberg(pvals), strict=True))
        eligible = [
            i
            for i in ids
            if (results[i].get("verdict") or {}).get("eligible_for_next_stage")
            and qvals[i] < FDR_Q
        ]

        def net(i: str) -> float:
            v = results[i].get("summary", {}).get("avg_r")
            return float(v) if v is not None else float("-inf")

        has_exit_grid = any(s == "exit_grid" for s in stages.values())
        has_follow_up = any(s == "follow_up" for s in stages.values())
        if eligible and plan.exit_grid and not has_exit_grid:
            best = max(eligible, key=net)
            best_spec = ExperimentSpec.from_json(
                next(r["spec_json"] for r in done if r["experiment_id"] == best)
            )
            key = self._key_for(best_spec)
            added = 0
            for ex in plan.exit_grid:
                es = self._spec(
                    plan,
                    key,
                    best_spec.params,
                    ex,
                    stage="exit_grid",
                    parent=best,
                    note="stage-2 exit grid on the best stage-1 variant",
                )
                if es is not None and self.store.enqueue(
                    es, priority=0.9, enqueued_by="loop:exit_grid"
                ):
                    added += 1
            if added:
                return
        if eligible:
            self._enqueue_validation(
                family, plan, max(eligible, key=net), results, qvals
            )
            self._enqueue_conditional(max(eligible, key=net))
            return
        # Nothing cleared development. Classify and diagnose.
        n_trades = [results[i].get("summary", {}).get("n_trades") or 0 for i in ids]
        best_id = max(ids, key=net)
        best_net = net(best_id)
        diagnosis = sorted(
            {
                d
                for i in ids
                for d in (results[i].get("verdict") or {}).get("diagnosis", [])
            }
        )
        if max(n_trades) < 30:
            status, reason = (
                "INCONCLUSIVE",
                f"insufficient sample: at most {max(n_trades)} trades per variant",
            )
        elif best_net <= 0:
            status, reason = (
                "FAILED",
                f"no variant has positive net expectancy (best {best_net:+.3f}R over {len(ids)} trials)",
            )
        else:
            status, reason = "INCONCLUSIVE", (
                f"best variant {best_net:+.3f}R did not clear the development rules after "
                f"{len(ids)} trials (min q={min(qvals.values()):.3f})"
            )
        self._set_status(family, status, reason=reason, evidence=ids)
        if status == "FAILED":
            self.memory.failure(
                family, explanation=reason, diagnosis=diagnosis, evidence=ids
            )
        if not has_follow_up:
            self._follow_ups(family, plan, results, best_id, diagnosis)
        if n_trades and max(n_trades) >= 30:
            self._enqueue_conditional(best_id)

    # ---------------------------------------------- P836: conditional edges
    def _enqueue_conditional(self, best: str) -> None:
        """Ask *when* the family's best development variant works. Runs
        whether or not the variant works unconditionally: P836 does not
        require profitability across every regime, only evidence that an
        observable condition predicts outcomes out of sample."""
        if not self.cfg.conditional_research:
            return
        row = self.store.rows("experiment_id=?", (best,))[0]
        base_spec = ExperimentSpec.from_json(row["spec_json"])
        if base_spec.generator_id not in GENERATORS or base_spec.regime_filter:
            return
        base = {
            "generator_id": base_spec.generator_id,
            "params": base_spec.params,
            "exit_policy": base_spec.exit_policy,
        }
        for gen_id, prefix, priority in (
            (CONDITIONAL_GENERATOR, CONDITIONAL_PREFIX, 0.8),
            (RECENCY_GENERATOR, RECENCY_PREFIX, 0.6),
        ):
            spec = ExperimentSpec(
                strategy_id=base_spec.strategy_id,
                generator_id=gen_id,
                params={"base": base, "n_folds": 6, "embargo_minutes": 1440},
                exit_policy=base_spec.exit_policy,
                cost=base_spec.cost,
                dataset=base_spec.dataset,
                partition="development",
                family_id=self.family(
                    prefix + base_spec.strategy_id, base_spec.dataset.instrument_key
                ),
                n_controls=self.cfg.n_controls,
                engineering_mode=self.cfg.engineering_mode,
                parent_experiment_id=best,
                hypothesis_note=(
                    f"P836 {gen_id} on {base_spec.family_id}'s best development variant"
                ),
                design_stage="conditional",
            )
            if self.store.enqueue(
                spec, priority=priority, depends_on=[best], enqueued_by="loop:p836"
            ):
                self.report.conditional_enqueued += 1

    def _on_p836_result(self, result: dict[str, Any], spec: ExperimentSpec) -> None:
        family = spec.family_id
        eid = result["experiment_id"]
        verdict = result.get("verdict") or {}
        status = verdict.get("status", "INCONCLUSIVE")
        reasons = "; ".join(verdict.get("reasons", []))
        if spec.generator_id == RECENCY_GENERATOR:
            study = result.get("recency") or {}
            self.memory.append(
                "recency_study",
                {
                    "subject": family,
                    "experiment_id": eid,
                    "blocked": study.get("blocked"),
                    "n_blocks": study.get("n_blocks"),
                    "nested_choice_counts": study.get("nested_choice_counts"),
                    "beats_long": [
                        name
                        for name, r in (study.get("schemes") or {}).items()
                        if r.get("beats_long")
                    ],
                },
            )
            return
        if spec.partition == "development":
            self._set_status(
                family, status, reason=f"conditional: {reasons}", evidence=[eid]
            )
            if status == "FAILED":
                self.memory.failure(
                    family,
                    explanation=f"no observable condition predicted outcomes: {reasons}",
                    diagnosis=verdict.get("diagnosis", []),
                    evidence=[eid],
                )
            best = (result.get("conditional") or {}).get("best")
            if status != "PROMISING" or not best:
                return
            if self.store.rows("family_id=? AND partition='validation'", (family,)):
                return  # one look per family, ever
            es = replace(
                spec,
                params={**spec.params, "filter": best},
                partition="validation",
                design_stage="validation",
                parent_experiment_id=eid,
                hypothesis_note=f"single frozen validation look for {family}: {best}",
            )
            if self.store.enqueue(
                es, priority=1.0, depends_on=[eid], enqueued_by="loop:validation"
            ):
                self.report.validations_enqueued += 1
                self.memory.append(
                    "candidate_selected",
                    {"subject": family, "experiment_id": eid, "filter": best},
                )
            return
        self._set_status(
            family, status, reason=f"validation: {reasons}", evidence=[eid]
        )
        if status == "FAILED":
            self.memory.failure(
                family,
                explanation=f"conditional filter did not hold on validation: {reasons}",
                diagnosis=verdict.get("diagnosis", []),
                evidence=[eid],
            )
        elif status == "PROMISING":
            self.memory.follow_up(
                family,
                proposal="replicate the frozen filter on another instrument/timeframe",
                reason="a conditional edge must replicate before belief; never re-fit",
                parent_evidence=[eid],
                priority=1.0,
            )

    def _family_has_dev(self, family: str, fingerprint: str) -> bool:
        for row in self.store.rows(
            "family_id=? AND partition='development'", (family,)
        ):
            if json.loads(row["spec_json"])["dataset"]["fingerprint"] == fingerprint:
                return True
        return False

    def _key_for(self, spec: ExperimentSpec) -> str:
        for key, entry in self._entries.items():
            if str(entry.file) == spec.dataset.path:
                return key
        raise KeyError(spec.dataset.path)

    def _follow_ups(
        self,
        family: str,
        plan: Plan,
        results: dict[str, dict[str, Any]],
        best_id: str,
        diagnosis: list[str],
    ) -> None:
        """One round only. Each rule answers the directive's §14 examples."""
        best = results[best_id]
        best_spec_json = next(
            r["spec_json"] for r in self.store.rows("experiment_id=?", (best_id,))
        )
        best_spec = ExperimentSpec.from_json(best_spec_json)
        key = self._key_for(best_spec)
        proposals: list[tuple[ExperimentSpec | None, str]] = []
        # Works before costs, fails after: study execution, not entries.
        gross = best.get("summary", {}).get("avg_r_gross")
        if "cost_sensitive" in diagnosis or (
            gross is not None and gross > 0 >= (best["summary"].get("avg_r") or 0)
        ):
            longer = ExitSpec(target_r=3.0, hold_minutes=4 * 24 * 60)
            proposals.append(
                (
                    self._spec(
                        plan,
                        key,
                        best_spec.params,
                        longer,
                        stage="follow_up",
                        parent=best_id,
                        note="cost-sensitive: test whether a longer horizon amortises costs",
                    ),
                    "gross edge did not survive costs; testing a longer holding period, not new entry rules",
                )
            )
        # Regime dependence: a bucket that works where the whole does not.
        for axis in ("volatility", "trend", "vol_change"):
            buckets = (best.get("by_regime") or {}).get(axis, {})
            good = [
                (label, v)
                for label, v in buckets.items()
                if label != "unknown"
                and (v.get("n_trades") or 0) >= FOLLOW_UP_MIN_BUCKET_TRADES
                and (v.get("avg_r") or 0) > MIN_ECONOMIC_EDGE_R
            ]
            if (
                good
                and (best.get("summary", {}).get("avg_r") or 0) <= MIN_ECONOMIC_EDGE_R
            ):
                label = max(good, key=lambda x: x[1].get("avg_r") or 0)[0]
                proposals.append(
                    (
                        self._spec(
                            plan,
                            key,
                            best_spec.params,
                            plan.default_exit,
                            stage="follow_up",
                            parent=best_id,
                            regime_filter=((axis, (label,)),),
                            note=f"regime-conditioned: only {axis}={label} (point-in-time label)",
                        ),
                        f"performance concentrated in {axis}={label}; testing the filter as a new, counted trial",
                    )
                )
                break
        for es, reason in proposals:
            if es is None:
                continue
            if self.store.enqueue(es, priority=0.7, enqueued_by="loop:follow_up"):
                self.report.follow_ups += 1
                self.memory.follow_up(
                    family,
                    proposal=es.hypothesis_note,
                    reason=reason,
                    parent_evidence=[best_id],
                    priority=0.7,
                )

    def _enqueue_validation(
        self,
        family: str,
        plan: Plan,
        best: str,
        results: dict[str, dict[str, Any]],
        qvals: dict[str, float],
    ) -> None:
        existing = self.store.rows("family_id=? AND partition='validation'", (family,))
        if existing:
            return  # one look per family, ever
        row = self.store.rows("experiment_id=?", (best,))[0]
        best_spec = ExperimentSpec.from_json(row["spec_json"])
        es = replace(
            best_spec,
            partition="validation",
            design_stage="validation",
            parent_experiment_id=best,
            hypothesis_note=f"single pre-registered validation look for {family}",
        )
        if self.store.enqueue(
            es, priority=1.0, depends_on=[best], enqueued_by="loop:validation"
        ):
            self.report.validations_enqueued += 1
            self.memory.append(
                "candidate_selected",
                {
                    "subject": family,
                    "experiment_id": best,
                    "dev_avg_r": results[best].get("summary", {}).get("avg_r"),
                    "dev_q": qvals[best],
                    "trials_in_family": len(results),
                },
            )

    def _conclude_validation(
        self, result: dict[str, Any], spec: ExperimentSpec
    ) -> None:
        family = spec.family_id
        verdict = result.get("verdict") or {}
        status = verdict.get("status", "INCONCLUSIVE")
        reasons = "; ".join(verdict.get("reasons", []))
        self._set_status(
            family,
            status,
            reason=f"validation: {reasons}",
            evidence=[result["experiment_id"]],
        )
        if status == "FAILED":
            self.memory.failure(
                family,
                explanation=f"did not replicate on the validation window: {reasons}",
                diagnosis=verdict.get("diagnosis", []),
                evidence=[result["experiment_id"]],
            )
        if status == "PROMISING":
            self._replicate(result, spec)

    def _replicate(self, result: dict[str, Any], spec: ExperimentSpec) -> None:
        """Cross-instrument / cross-timeframe replication with the *same*
        parameters (no re-optimisation): another family's single
        validation look, flagged as a replication."""
        plan = PLANS[spec.strategy_id]
        cat = CATALOG_BY_ID[spec.strategy_id]
        for key, manifest in self._manifests.items():
            entry = self._entries[key]
            if (
                entry.instrument_key == spec.dataset.instrument_key
                and manifest.fingerprint == spec.dataset.fingerprint
            ):
                continue
            if entry.role != "primary" or not instrument_matches(cat, entry, manifest):
                continue
            target_family = self.family(spec.strategy_id, entry.instrument_key)
            if self.store.rows(
                "family_id=? AND partition='validation'", (target_family,)
            ):
                continue
            policy_exit = ExitSpec(
                **_exit_from_policy(spec.exit_policy, manifest.timeframe_seconds)
            )
            es = self._spec(
                plan,
                key,
                spec.params,
                policy_exit,
                partition="validation",
                stage="validation",
                parent=result["experiment_id"],
                replication_of=result["experiment_id"],
                replication_reason="cross-dataset replication of a PROMISING result with frozen parameters",
                note="replication",
            )
            if es is not None and self.store.enqueue(
                es, priority=1.0, enqueued_by="loop:replication"
            ):
                self.memory.follow_up(
                    spec.family_id,
                    proposal=f"replicate on {target_family}",
                    reason="PROMISING results must replicate elsewhere before belief",
                    parent_evidence=[result["experiment_id"]],
                    priority=1.0,
                )

    # ------------------------------------------------------------ REPEAT
    def run(self) -> LoopReport:
        started = time.time()
        total_budget = self.cfg.budget
        for cycle in range(self.cfg.max_cycles):
            self.report.cycles = cycle + 1
            self.observe()
            enqueued = 0
            for total, plan, key, breakdown in self.candidates():
                family = self.family(
                    plan.strategy_id, self._entries[key].instrument_key
                )
                blocked = (
                    breakdown.get("blocked") if isinstance(breakdown, dict) else None
                )
                if blocked:
                    current = self.memory.status_of(family)
                    if current is None or current.status != "BLOCKED":
                        self._set_status(
                            family, "BLOCKED", reason=str(blocked), evidence=[]
                        )
                    self.report.blocked_pairs.append(
                        {"family": family, "reason": str(blocked)}
                    )
                    continue
                if self._family_has_dev(family, self._manifests[key].fingerprint):
                    continue
                enqueued += self.enqueue_entry_grid(plan, key, total, breakdown)
            self.report.enqueued += enqueued
            spent = sum(s.get("dispatched", 0) for s in self.report.sessions)
            remaining_exp = total_budget.max_experiments - spent
            remaining_s = total_budget.max_wall_seconds - (time.time() - started)
            if remaining_exp <= 0 or remaining_s <= 0:
                self.report.stop_reason = "budget spent"
                break
            self.scheduler.budget = replace(
                total_budget,
                max_experiments=remaining_exp,
                max_wall_seconds=remaining_s,
            )
            stats: SessionStats = self.scheduler.run()
            self.report.sessions.append(stats.as_dict())
            if stats.stop_reason.startswith(("cancel", "resource")):
                self.report.stop_reason = stats.stop_reason
                break
            if stats.dispatched == 0 and enqueued == 0:
                self.report.stop_reason = (
                    "no new information: nothing left to test with the available data"
                )
                break
        else:
            self.report.stop_reason = self.report.stop_reason or "max cycles reached"
        self.report.cross_family_fdr = self._cross_family_fdr()
        self._checkpoint()
        return self.report

    def _cross_family_fdr(self) -> dict[str, Any]:
        """BH across every family's validation look: a PROMISING family
        must also survive the number of families validated."""
        rows = self.store.rows("partition='validation' AND state='SUCCEEDED'")
        if not rows:
            return {"n_validations": 0}
        results = {
            r["experiment_id"]: self.store.result(r["experiment_id"]) or {}
            for r in rows
        }
        ids = sorted(results)
        pvals = [
            ((results[i].get("bootstrap") or {}).get("p_value_le_zero") or 1.0)
            for i in ids
        ]
        qvals = benjamini_hochberg(pvals)
        out: dict[str, Any] = {"n_validations": len(ids), "q": {}}
        for i, q in zip(ids, qvals, strict=True):
            fam = results[i]["family_id"]
            out["q"][fam] = q
            st = self.memory.status_of(fam)
            if st is not None and st.status == "PROMISING" and q >= FDR_Q:
                self._set_status(
                    fam,
                    "INCONCLUSIVE",
                    reason=f"does not survive cross-family FDR (q={q:.3f} >= {FDR_Q})",
                    evidence=[i],
                )
        return out

    def _checkpoint(self) -> None:
        counts = self.store.counts()
        payload = {
            "written_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "stop_reason": self.report.stop_reason,
            "counts": counts,
            "report": asdict(self.report),
            "resume": "python -m aurum_core.strategy_lab run --config <your lab_config.json>",
            "note": (
                "Interrupted RUNNING experiments are re-queued automatically on resume; "
                "completed experiments are never re-run (content-addressed ids)."
            ),
        }
        tmp = self.state_dir / "checkpoint.json.tmp"
        tmp.write_text(json.dumps(payload, indent=1, default=str), encoding="utf-8")
        tmp.replace(self.state_dir / "checkpoint.json")


def _exit_from_policy(policy: dict[str, Any], timeframe_seconds: int) -> dict[str, Any]:
    hold = policy.get("max_hold_bars")
    return {
        "target_r": policy.get("target_r"),
        "hold_minutes": None if hold is None else int(hold) * timeframe_seconds // 60,
        "session_close": policy.get("session_close"),
        "trailing_atr": (
            policy.get("trailing_atr_multiple")
            if policy.get("trailing") == "atr"
            else None
        ),
        "signal_exit": bool(policy.get("signal_exit")),
        "partial_r": policy.get("partial_r"),
        "partial_fraction": policy.get("partial_fraction", 0.0),
    }


def default_state_dir() -> Path:
    return Path.home() / "Aurum-Research" / "lab_state"

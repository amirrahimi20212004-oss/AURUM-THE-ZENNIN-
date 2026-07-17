"""Validation and evidence sync (`docs/43` §5/§6, KG-NODE-08/09,
KG-EDGE-03/06). `report_ids` is caller-supplied (`SyncScope`) --
`research` exposes no "list every report" function. Evidence reports
self-discover for every Hypothesis node already recorded this sync run
(`discovery.get_latest_promotion_recommendation`, one lookup per
hypothesis already known -- never a second, independent full scan).
"""

from datetime import datetime

from aurum_core.discovery import get_latest_promotion_recommendation
from aurum_core.knowledge_graph.edges import record_edge
from aurum_core.knowledge_graph.nodes import record_node
from aurum_core.knowledge_graph.scope import SyncCounts
from aurum_core.knowledge_graph.vocabulary import EdgeType
from aurum_core.research import get_report

_REJECTING_VERDICTS = frozenset({"reject"})


def sync_validation_results(
    *, report_ids: tuple[str, ...], sync_run_id: str, synced_at: datetime
) -> SyncCounts:
    nodes = 0
    edges = 0
    for report_id in report_ids:
        try:
            report = get_report(report_id)
        except LookupError:
            continue
        record_node(
            node_type="validation_result",
            node_key=report_id,
            payload={
                "report_id": report.report_id,
                "experiment_id": report.experiment_id,
                "hypothesis_id": report.hypothesis_id,
                "verdict": report.verdict,
                "reasons": list(report.reasons),
                "failed_checks": list(report.failed_checks),
                "contamination_status": report.contamination_status,
            },
            source_module="research",
            source_ref=f"research.get_report({report_id!r})",
            sync_run_id=sync_run_id,
            synced_at=synced_at,
        )
        nodes += 1

        edge_type: EdgeType = (
            "failed_because_of"
            if report.verdict in _REJECTING_VERDICTS
            else "validated_by"
        )
        record_edge(
            edge_type=edge_type,
            from_node_type="experiment",
            from_node_key=report.experiment_id,
            to_node_type="validation_result",
            to_node_key=report_id,
            payload={
                "verdict": report.verdict,
                "failed_checks": list(report.failed_checks),
            },
            source_module="research",
            source_ref=f"research.ResearchReport({report_id!r}).verdict",
            sync_run_id=sync_run_id,
            synced_at=synced_at,
        )
        edges += 1
    return SyncCounts(nodes=nodes, edges=edges)


def sync_evidence_reports(
    *, hypothesis_ids: tuple[str, ...], sync_run_id: str, synced_at: datetime
) -> SyncCounts:
    nodes = 0
    edges = 0
    for hypothesis_id in hypothesis_ids:
        result = get_latest_promotion_recommendation(hypothesis_id)
        if result is None:
            continue
        recommendation, reasons = result
        record_node(
            node_type="evidence_report",
            node_key=hypothesis_id,
            payload={
                "hypothesis_id": hypothesis_id,
                "recommendation": recommendation,
                "reasons": list(reasons),
            },
            source_module="discovery",
            source_ref=f"discovery.get_latest_promotion_recommendation({hypothesis_id!r})",
            sync_run_id=sync_run_id,
            synced_at=synced_at,
        )
        nodes += 1
        record_edge(
            edge_type="validated_by",
            from_node_type="hypothesis",
            from_node_key=hypothesis_id,
            to_node_type="evidence_report",
            to_node_key=hypothesis_id,
            payload={"recommendation": recommendation},
            source_module="discovery",
            source_ref=f"discovery.get_latest_promotion_recommendation({hypothesis_id!r})",
            sync_run_id=sync_run_id,
            synced_at=synced_at,
        )
        edges += 1
    return SyncCounts(nodes=nodes, edges=edges)

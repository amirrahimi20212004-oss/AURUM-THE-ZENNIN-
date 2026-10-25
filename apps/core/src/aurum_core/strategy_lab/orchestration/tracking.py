"""Optional MLflow mirror of the evidence ledger (directive §17).

MLflow complements, never replaces, the append-only `EvidenceLedger`:
the ledger is written first, and a mirror failure is recorded and does
not block research. Local storage only (a SQLite tracking store under
the lab state directory) unless the caller passes another URI.

Logged per experiment: strategy/experiment ids, hypothesis note,
dataset fingerprint, code commit, instrument, timeframe, partition
window, strategy parameters, execution assumptions, statistical and
risk results, the trades artifact, lineage, and the scientific verdict.
"""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

EXPERIMENT_NAME = "aurum-strategy-lab"


class MlflowMirror:
    def __init__(self, state_dir: Path, *, tracking_uri: str | None = None) -> None:
        import mlflow

        self._mlflow = mlflow
        uri = tracking_uri or f"sqlite:///{(state_dir / 'mlflow.db').resolve()}"
        mlflow.set_tracking_uri(uri)
        artifact_root = (state_dir / "mlruns").resolve().as_uri()
        if mlflow.get_experiment_by_name(EXPERIMENT_NAME) is None:
            mlflow.create_experiment(EXPERIMENT_NAME, artifact_location=artifact_root)
        mlflow.set_experiment(EXPERIMENT_NAME)
        self.tracking_uri = uri

    def log(
        self, result: dict[str, Any], *, code_commit: str, lineage: dict[str, Any]
    ) -> str:
        mlflow = self._mlflow
        summary = result.get("summary", {})
        verdict = result.get("verdict") or {}
        with mlflow.start_run(run_name=result["experiment_id"]) as run:
            mlflow.set_tags(
                {
                    "experiment_id": result["experiment_id"],
                    "strategy_id": result["strategy_id"],
                    "family_id": result["family_id"],
                    "generator": f"{result['generator_id']}@{result['generator_version']}",
                    "instrument": result["instrument"],
                    "contract_type": result["contract_type"],
                    "timeframe_seconds": str(result["timeframe_seconds"]),
                    "partition": result["partition"],
                    "window_utc": " -> ".join(result["partition_bounds_utc"]),
                    "dataset_fingerprint": result["dataset_fingerprint"],
                    "source_origin": result["source_origin"],
                    "engineering_only": str(result["engineering_only"]),
                    "code_commit": code_commit,
                    "verdict": str(verdict.get("status")),
                    "verdict_rules": str(verdict.get("rules_version")),
                    "exit_policy": result["exit_policy"],
                    "lineage": json.dumps(lineage, default=str)[:4900],
                }
            )
            params = {f"p.{k}": str(v)[:250] for k, v in result["params"].items()}
            params.update(
                {f"cost.{k}": str(v) for k, v in result["cost_model"].items()}
            )
            mlflow.log_params(params)
            metrics: dict[str, float] = {}
            for key in (
                "n_trades",
                "win_rate",
                "avg_r",
                "avg_r_gross",
                "avg_r_optimistic",
                "profit_factor",
                "max_drawdown_r",
                "recovery_factor",
                "sharpe_daily_annualised",
                "ambiguous_share",
            ):
                value = summary.get(key)
                if isinstance(value, (int, float)) and math.isfinite(value):
                    metrics[key] = float(value)
            boot = result.get("bootstrap") or {}
            for key in ("p_value_le_zero", "ci_low", "ci_high"):
                if isinstance(boot.get(key), (int, float)):
                    metrics[f"bootstrap_{key}"] = float(boot[key])
            ctrl = result.get("controls") or {}
            if isinstance(ctrl.get("random_entry_p"), (int, float)):
                metrics["control_p"] = float(ctrl["random_entry_p"])
            for mult, value in (result.get("cost_sensitivity_avg_r") or {}).items():
                if isinstance(value, (int, float)):
                    metrics[f"avg_r_cost_x{mult}"] = float(value)
            mlflow.log_metrics(metrics)
            mlflow.log_dict(result, "result.json")
            return str(run.info.run_id)

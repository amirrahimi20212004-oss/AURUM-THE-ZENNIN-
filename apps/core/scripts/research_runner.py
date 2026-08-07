#!/usr/bin/env python3
"""Operator CLI — ResearchRunner: the single-command entry point for
the continuous research pipeline (task requirement 1), campaign
registration (task requirement 2), and the evidence dashboard (task
requirement 5).

    # Register a campaign manifest (once, or again to register a new version)
    python scripts/research_runner.py register-campaign \\
        --campaign-id eurusd-regime-validation --name "EUR/USD Regime Validation" \\
        --purpose "descriptive regime-threshold validation" \\
        --instrument "EUR/USD" --asset-class forex --timeframe 1h \\
        --source-dataset-id eurusd-daily --source-revision v1 \\
        --window-days 14 --created-by operator

    # Run it (safe to invoke daily via cron/systemd timer -- exits 0 whether
    # the run completed or was cleanly skipped as not-yet-ready; exits 2 on
    # a genuine fail-closed stage failure; task requirement 6)
    python scripts/research_runner.py run --campaign eurusd-regime-validation \\
        --as-of 2026-07-15T00:00:00

    # Compare the campaign's latest run against its predecessor (task requirement 4)
    python scripts/research_runner.py compare --run-id <run_id>

    # Render the evidence dashboard (task requirement 5)
    python scripts/research_runner.py dashboard --format markdown

Every subcommand prints machine-readable JSON to stdout (`dashboard
--format markdown` is the one exception, printing Markdown instead).
Read-only except `register-campaign` (inserts one campaign manifest
row) and `run` (executes the real pipeline, described in `research_
runner`'s own README).
"""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict
from datetime import UTC, datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from aurum_core.research_runner import (
    CampaignNotFoundError,
    ResearchRunnerStageError,
    build_evidence_dashboard,
    compare_research_runs,
    dashboard_to_json_object,
    register_campaign,
    render_dashboard_markdown,
    run_campaign,
)


def _parse_utc(text: str) -> datetime:
    value = datetime.fromisoformat(text)
    return value if value.tzinfo is not None else value.replace(tzinfo=UTC)


def _cmd_register_campaign(args: argparse.Namespace) -> int:
    campaign_definition_id = register_campaign(
        campaign_id=args.campaign_id,
        name=args.name,
        purpose=args.purpose,
        inputs={
            "instrument": args.instrument,
            "asset_class": args.asset_class,
            "timeframe": args.timeframe,
            "source_dataset_id": args.source_dataset_id,
            "source_revision": args.source_revision,
        },
        outputs={"reports": ["regime_validation", "research_metrics"]},
        assumptions={},
        required_datasets={"window_days": args.window_days},
        generated_reports={},
        success_criteria={},
        created_by=args.created_by,
        created_at=datetime.now(UTC),
    )
    print(json.dumps({"campaign_definition_id": campaign_definition_id}, indent=2))
    return 0


def _cmd_run(args: argparse.Namespace) -> int:
    try:
        outcome = run_campaign(campaign_id=args.campaign, as_of=args.as_of)
    except CampaignNotFoundError as exc:
        print(json.dumps({"error": str(exc)}, indent=2))
        return 2
    except ResearchRunnerStageError as exc:
        print(json.dumps({"error": str(exc)}, indent=2))
        return 2

    payload: dict[str, object] = {
        "run_id": outcome.run_id,
        "campaign_id": outcome.campaign_id,
        "outcome": outcome.outcome,
        "as_of": outcome.as_of.isoformat(),
        "started_at": outcome.started_at.isoformat(),
        "finished_at": outcome.finished_at.isoformat(),
        "readiness": {
            "ready": outcome.readiness.ready,
            "shortfall": outcome.readiness.shortfall,
        },
    }
    if outcome.pipeline_result is not None:
        payload["evaluation_count"] = outcome.pipeline_result.evaluation_count
        payload["evidence_id"] = outcome.pipeline_result.evidence_id
    print(json.dumps(payload, indent=2, default=str))
    return 0


def _cmd_compare(args: argparse.Namespace) -> int:
    comparison = compare_research_runs(args.run_id)
    payload = {
        **asdict(comparison),
        "insufficient_data_fraction_delta": (
            str(comparison.insufficient_data_fraction_delta)
            if comparison.insufficient_data_fraction_delta is not None
            else None
        ),
        "marginal_fraction_delta": (
            str(comparison.marginal_fraction_delta)
            if comparison.marginal_fraction_delta is not None
            else None
        ),
    }
    print(json.dumps(payload, indent=2, default=str))
    return 0


def _cmd_dashboard(args: argparse.Namespace) -> int:
    dashboard = build_evidence_dashboard(generated_at=datetime.now(UTC))
    if args.format == "markdown":
        print(render_dashboard_markdown(dashboard), end="")
    else:
        print(json.dumps(dashboard_to_json_object(dashboard), indent=2, sort_keys=True))
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="command", required=True)

    register_parser = subparsers.add_parser(
        "register-campaign", help="Register a new research campaign manifest version."
    )
    register_parser.add_argument("--campaign-id", required=True)
    register_parser.add_argument("--name", required=True)
    register_parser.add_argument("--purpose", required=True)
    register_parser.add_argument("--instrument", required=True)
    register_parser.add_argument(
        "--asset-class", required=True, choices=("forex", "metal", "index")
    )
    register_parser.add_argument("--timeframe", required=True)
    register_parser.add_argument("--source-dataset-id", required=True)
    register_parser.add_argument("--source-revision", required=True)
    register_parser.add_argument("--window-days", required=True, type=int)
    register_parser.add_argument("--created-by", required=True)
    register_parser.set_defaults(func=_cmd_register_campaign)

    run_parser = subparsers.add_parser(
        "run", help="Run the full research pipeline for one campaign."
    )
    run_parser.add_argument("--campaign", required=True)
    run_parser.add_argument("--as-of", required=True, type=_parse_utc, dest="as_of")
    run_parser.set_defaults(func=_cmd_run)

    compare_parser = subparsers.add_parser(
        "compare", help="Compare a run's evidence against its predecessor."
    )
    compare_parser.add_argument("--run-id", required=True)
    compare_parser.set_defaults(func=_cmd_compare)

    dashboard_parser = subparsers.add_parser(
        "dashboard", help="Render the evidence dashboard."
    )
    dashboard_parser.add_argument(
        "--format", choices=("json", "markdown"), default="json"
    )
    dashboard_parser.set_defaults(func=_cmd_dashboard)

    args = parser.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())

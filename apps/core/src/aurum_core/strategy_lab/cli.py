"""`python -m aurum_core.strategy_lab <command>` — the lab's operator
interface.

Commands that only read (registry, status, reports, verify, diagnose)
are safe to run any time. `run` executes research under the config's
budget. `unlock-holdout` is the one governance action, and it refuses
non-human identities and a second unlock.
"""

from __future__ import annotations

import argparse
import json
import sys
import tempfile
import time
from dataclasses import asdict
from pathlib import Path


def _cmd_registry(args: argparse.Namespace) -> int:
    from aurum_core.strategy_lab.registry.catalog import CATALOG, TSG_CRAWL_COVERAGE
    from aurum_core.strategy_lab.registry.query import (
        catalog_problems,
        duplicate_groups,
        filter_catalog,
        summary_counts,
    )
    from aurum_core.strategy_lab.strategies import KNOWN_IMPLEMENTATIONS

    specs = filter_catalog(
        family=args.family,
        instrument=args.instrument,
        implementation_status=args.implementation,
    )
    if args.json:
        print(json.dumps([asdict(s) for s in specs], indent=1))
        return 0
    for s in specs:
        print(
            f"{s.strategy_id:<34} {s.provenance_class or '-':<2} {s.implementation_status:<22} {s.min_data_level} "
            f"{s.source_verification:<12} {s.original_name}"
        )
    print(
        f"\n{len(specs)} of {len(CATALOG)} entries. Summary: {json.dumps(summary_counts())}"
    )
    print(
        f"Duplicate groups: {len(duplicate_groups())}. TSG audit: {TSG_CRAWL_COVERAGE['status']}."
    )
    problems = catalog_problems(known_generators=KNOWN_IMPLEMENTATIONS)
    print("Catalogue consistency:", problems if problems else "OK")
    return 1 if problems else 0


def _cmd_crawl(args: argparse.Namespace) -> int:
    from aurum_core.strategy_lab.registry.catalog import TSG_CANDIDATES
    from aurum_core.strategy_lab.registry.tsg_crawler import (
        crawl,
        match_candidates,
        urllib_fetch,
    )

    report = crawl(
        args.site,
        fetch=urllib_fetch,
        max_pages=args.max_pages,
        min_delay_seconds=args.delay,
    )
    matches = match_candidates(
        report, {s.strategy_id: s.original_name for s in TSG_CANDIDATES}
    )
    out = {"report": report.as_dict(), "candidate_matches": matches}
    Path(args.out).write_text(json.dumps(out, indent=1), encoding="utf-8")
    print(
        f"pages={len(report.pages)} inaccessible={len(report.inaccessible)} stop={report.stopped_reason}"
    )
    print(f"inventory written to {args.out} — review before registering anything")
    return 0


def _cmd_lse(args: argparse.Namespace) -> int:
    from aurum_core.strategy_lab.data.lse_diagnose import diagnose, render

    print(render(diagnose(network=not args.offline)))
    return 0


def _cmd_import(args: argparse.Namespace) -> int:
    from aurum_core.strategy_lab.data.bars import load_csv
    from aurum_core.strategy_lab.data.manifest import DatasetManifest, write_manifest
    from aurum_core.strategy_lab.data.quality import audit

    path = Path(args.file)
    bars = load_csv(
        path,
        instrument=args.instrument,
        contract_type=args.contract_type,
        timeframe_seconds=args.timeframe_seconds,
        volume_type=args.volume_type,
        allow_missing_volume=args.volume_type == "none",
    )
    manifest = DatasetManifest(
        dataset_id=args.dataset_id or path.stem,
        instrument=args.instrument,
        contract_type=args.contract_type,
        provider=args.provider,
        source_origin=args.source_origin,
        timeframe_seconds=args.timeframe_seconds,
        data_level=bars.data_level,
        volume_type=bars.volume_type,
        file=path.name,
        file_format="csv",
        source_timezone=args.source_timezone,
        roll_method=args.roll_method,
        licence=args.licence,
        lineage=args.lineage,
    )
    done = write_manifest(path, bars, manifest)
    report = audit(bars, done)
    print(json.dumps({"manifest": asdict(done), "quality": report.as_dict()}, indent=1))
    return 0 if report.status != "FAIL" else 1


def _cmd_audit(args: argparse.Namespace) -> int:
    from aurum_core.strategy_lab.data.manifest import load_dataset
    from aurum_core.strategy_lab.data.profile import (
        coverage_profile,
        execution_limitations,
    )
    from aurum_core.strategy_lab.data.quality import audit

    bars, manifest = load_dataset(Path(args.file))
    report = audit(bars, manifest)
    payload = {
        "quality": report.as_dict(),
        "provenance": {
            "dataset_id": manifest.dataset_id,
            "provider": manifest.provider,
            "source_origin": manifest.source_origin,
            "contract_type": manifest.contract_type,
            "licence": manifest.licence,
            "lineage": manifest.lineage,
            "certification_status": manifest.certification_status,
            "fingerprint": manifest.fingerprint,
            "source_timezone": manifest.source_timezone,
        },
        "coverage": coverage_profile(bars),
        "execution_limitations": execution_limitations(bars, manifest),
    }
    print(json.dumps(payload, indent=1))
    if args.out:
        Path(args.out).expanduser().write_text(
            json.dumps(payload, indent=1), encoding="utf-8"
        )
    return 0 if report.status != "FAIL" else 1


def _cmd_p836(args: argparse.Namespace) -> int:
    """P836: run (or resume) every eligible workstream, then write the
    twelve-section report. `--report-only` just regenerates the report."""
    from aurum_core.strategy_lab.orchestration.config import load_config
    from aurum_core.strategy_lab.orchestration.loop import ResearchLoop
    from aurum_core.strategy_lab.p836_report import write_p836_report
    from aurum_core.strategy_lab.reporting import write_reports

    cfg = load_config(Path(args.config))
    if not args.report_only:
        mirror = None
        if cfg.mlflow:
            try:
                from aurum_core.strategy_lab.orchestration.tracking import MlflowMirror

                mirror = MlflowMirror(cfg.state_dir)
            except ImportError:
                print("mlflow not installed; continuing with the evidence ledger only")
        report = ResearchLoop(cfg, mirror=mirror).run()
        print(
            json.dumps(
                {
                    "stop_reason": report.stop_reason,
                    "enqueued": report.enqueued,
                    "conditional_enqueued": report.conditional_enqueued,
                    "validations": report.validations_enqueued,
                },
                indent=1,
            )
        )
    write_reports(cfg.state_dir)
    paths = write_p836_report(cfg)
    print(json.dumps({k: str(v) for k, v in paths.items()}, indent=1))
    return 0


def _cmd_run(args: argparse.Namespace) -> int:
    from aurum_core.strategy_lab.orchestration.config import load_config
    from aurum_core.strategy_lab.orchestration.loop import ResearchLoop
    from aurum_core.strategy_lab.reporting import write_reports

    cfg = load_config(Path(args.config))
    mirror = None
    if cfg.mlflow:
        try:
            from aurum_core.strategy_lab.orchestration.tracking import MlflowMirror

            mirror = MlflowMirror(cfg.state_dir)
        except ImportError:
            print("mlflow not installed; continuing with the evidence ledger only")
    report = ResearchLoop(cfg, mirror=mirror).run()
    paths = write_reports(cfg.state_dir)
    print(
        json.dumps(
            {
                "stop_reason": report.stop_reason,
                "enqueued": report.enqueued,
                "validations": report.validations_enqueued,
                "follow_ups": report.follow_ups,
                "reports": {k: str(v) for k, v in paths.items()},
            },
            indent=1,
        )
    )
    return 0


def _cmd_status(args: argparse.Namespace) -> int:
    state = Path(args.state)
    progress = state / "progress.json"
    checkpoint = state / "checkpoint.json"
    for p in (progress, checkpoint):
        if p.exists():
            print(f"== {p.name}\n{p.read_text()}")
    from aurum_core.strategy_lab.orchestration.store import ExperimentStore

    print("counts:", ExperimentStore(state).counts())
    return 0


def _cmd_cancel(args: argparse.Namespace) -> int:
    (Path(args.state) / "CANCEL").write_text(
        time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    )
    print(
        "cancel requested: running experiments finish, the queue is cancelled. Delete the CANCEL file to resume."
    )
    return 0


def _cmd_report(args: argparse.Namespace) -> int:
    from aurum_core.strategy_lab.reporting import write_reports

    paths = write_reports(Path(args.state), Path(args.out) if args.out else None)
    for k, v in paths.items():
        print(f"{k}: {v}")
    return 0


def _cmd_verify(args: argparse.Namespace) -> int:
    from aurum_core.strategy_lab.orchestration.ledger import (
        EvidenceLedger,
        ResearchMemory,
    )

    state = Path(args.state)
    print("evidence records:", EvidenceLedger(state / "evidence.jsonl").verify())
    print("memory records:", ResearchMemory(state / "memory.jsonl").verify())
    return 0


def _cmd_unlock(args: argparse.Namespace) -> int:
    from aurum_core.strategy_lab.data.splits import HoldoutLedger

    if not args.i_am_the_human_reviewer:
        print(
            "refused: pass --i-am-the-human-reviewer to confirm a named person is making this decision"
        )
        return 2
    unlock = HoldoutLedger(Path(args.state) / "holdout_ledger.jsonl").record_unlock(
        family_id=args.family,
        instrument_key=args.instrument_key,
        reviewer_identity=args.reviewer,
        reason=args.reason,
    )
    print(json.dumps(asdict(unlock), indent=1))
    print(
        "The holdout may now be evaluated exactly once, with holdout_unlock_id set to the id above."
    )
    return 0


def _cmd_selftest(args: argparse.Namespace) -> int:
    """A quick engineering run on synthetic data: a null test (random
    walk) and a power test (planted persistence). Never evidence."""
    from aurum_core.strategy_lab.data.bars import load_csv
    from aurum_core.strategy_lab.data.manifest import write_manifest
    from aurum_core.strategy_lab.engine.orders import CostModel
    from aurum_core.strategy_lab.orchestration.config import DatasetEntry, LabConfig
    from aurum_core.strategy_lab.orchestration.loop import ResearchLoop
    from aurum_core.strategy_lab.orchestration.scheduler import Budget
    from aurum_core.strategy_lab.synthetic import (
        SyntheticSpec,
        synthetic_bars,
        synthetic_manifest,
        write_csv,
    )

    root = Path(args.dir or tempfile.mkdtemp(prefix="strategy-lab-selftest-"))
    root.mkdir(parents=True, exist_ok=True)
    entries = []
    for name, persistence in (("null", 0.0), ("planted", 0.4)):
        bars = synthetic_bars(
            SyntheticSpec(days=150, seed=3, persistence=persistence),
            instrument=f"SYNTH{name.upper()}",
        )
        path = write_csv(bars, root / f"{name}.csv")
        # Fingerprint what is on disk, not what was in memory.
        loaded = load_csv(
            path,
            instrument=bars.instrument,
            contract_type="spot",
            timeframe_seconds=bars.timeframe_seconds,
            volume_type="real_volume",
        )
        write_manifest(
            path,
            loaded,
            synthetic_manifest(loaded, dataset_id=f"synthetic-{name}", file=path.name),
        )
        entries.append(
            DatasetEntry(
                file=path,
                instrument_key=f"{name}|spot|synthetic",
                aliases=("ES", "NQ", "GC"),
                cost=CostModel(
                    name=name,
                    spread=0.3,
                    slippage_per_side=0.05,
                    commission_per_side=0.0,
                ),
            )
        )
    cfg = LabConfig(
        state_dir=root / "state",
        datasets=tuple(entries),
        engineering_mode=True,
        n_controls=39,
        budget=Budget(
            max_workers=args.workers, max_experiments=40, max_wall_seconds=900
        ),
        strategies=("QUANT-03", "QUANT-04"),
        max_cycles=1,
    )
    report = ResearchLoop(cfg).run()
    from aurum_core.strategy_lab.orchestration.ledger import ResearchMemory

    for subject, st in sorted(
        ResearchMemory(cfg.state_dir / "memory.jsonl").all_statuses().items()
    ):
        print(f"{subject}: {st.status} — {st.reason}")
    print(f"stop: {report.stop_reason}; state in {root}")
    return 0


def _cmd_enqueue_ml(args: argparse.Namespace) -> int:
    from aurum_core.strategy_lab.orchestration.config import load_config
    from aurum_core.strategy_lab.orchestration.experiment import (
        DatasetRef,
        ExperimentSpec,
    )
    from aurum_core.strategy_lab.orchestration.loop import ResearchLoop
    from aurum_core.strategy_lab.orchestration.plans import PLANS

    cfg = load_config(Path(args.config))
    loop = ResearchLoop(cfg)
    loop.observe()
    added = 0
    for key, manifest in loop._manifests.items():
        entry = loop._entries[key]
        if args.instrument_key and entry.instrument_key != args.instrument_key:
            continue
        ref = DatasetRef(
            path=str(entry.file),
            fingerprint=manifest.fingerprint,
            dataset_id=manifest.dataset_id,
            instrument_key=entry.instrument_key,
        )
        if args.kind == "meta":
            plan = PLANS[args.base]
            policy = plan.default_exit.to_policy(manifest.timeframe_seconds)
            if policy is None:
                continue
            params = {
                "base": {
                    "generator_id": plan.generator_id,
                    "params": plan.base_params,
                    "exit_policy": policy,
                },
                "models": args.models.split(","),
                "n_folds": 5,
            }
            sid, gen = "QUANT-05", "ml_meta_filter"
        else:
            cands = {}
            for name in args.candidates.split(","):
                plan = PLANS[name]
                policy = plan.default_exit.to_policy(manifest.timeframe_seconds)
                if policy is not None:
                    cands[name] = {
                        "generator_id": plan.generator_id,
                        "params": plan.base_params,
                        "exit_policy": policy,
                    }
            params = {"candidates": cands}
            sid, gen = "LAB-ADAPTIVE-SELECTOR", "adaptive_selector"
        spec = ExperimentSpec(
            strategy_id=sid,
            generator_id=gen,
            params=params,
            exit_policy={},
            cost=asdict(entry.cost),
            dataset=ref,
            partition="development",
            family_id=loop.family(sid, entry.instrument_key),
            engineering_mode=cfg.engineering_mode,
            design_stage="entry_grid",
            hypothesis_note=f"{args.kind} over {args.base or args.candidates}",
        )
        added += loop.store.enqueue(spec, priority=0.8, enqueued_by=f"cli:{args.kind}")
    print(
        f"enqueued {added}; run `python -m aurum_core.strategy_lab run --config {args.config}`"
    )
    return 0


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(
        prog="python -m aurum_core.strategy_lab", description=__doc__
    )
    sub = p.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("registry", help="list the canonical strategy catalogue")
    r.add_argument("--family")
    r.add_argument("--instrument")
    r.add_argument("--implementation")
    r.add_argument("--json", action="store_true")
    r.set_defaults(fn=_cmd_registry)
    c = sub.add_parser(
        "crawl-tsg",
        help="robots-respecting inventory of tradingstrategyguides.com (needs network)",
    )
    c.add_argument("--site", default="https://tradingstrategyguides.com/")
    c.add_argument("--out", default="tsg_inventory.json")
    c.add_argument("--max-pages", type=int, default=400)
    c.add_argument("--delay", type=float, default=3.0)
    c.set_defaults(fn=_cmd_crawl)
    lse = sub.add_parser(
        "lse-diagnose",
        help="which LSE key is used and what the API answers (key never shown)",
    )
    lse.add_argument(
        "--offline", action="store_true", help="only inspect credential sources"
    )
    lse.set_defaults(fn=_cmd_lse)
    imp = sub.add_parser(
        "import-csv", help="write a provenance manifest for a CSV and audit it"
    )
    imp.add_argument("--file", required=True)
    imp.add_argument("--instrument", required=True)
    imp.add_argument(
        "--contract-type",
        required=True,
        choices=["futures", "cfd", "spot", "index_cash", "etf"],
    )
    imp.add_argument("--timeframe-seconds", type=int, required=True)
    imp.add_argument("--provider", required=True)
    imp.add_argument(
        "--source-origin", required=True, choices=["real_market", "sample", "synthetic"]
    )
    imp.add_argument(
        "--volume-type", required=True, choices=["real_volume", "tick_volume", "none"]
    )
    imp.add_argument("--licence", required=True)
    imp.add_argument("--lineage", required=True)
    imp.add_argument("--source-timezone", default="UTC")
    imp.add_argument("--roll-method")
    imp.add_argument("--dataset-id")
    imp.set_defaults(fn=_cmd_import)
    a = sub.add_parser("audit-data", help="data-quality audit of a manifested dataset")
    a.add_argument("file")
    a.add_argument("--out", help="also write the audit JSON here")
    a.set_defaults(fn=_cmd_audit)
    run = sub.add_parser(
        "run", help="run (or resume) the research loop under the config's budget"
    )
    run.add_argument("--config", required=True)
    run.set_defaults(fn=_cmd_run)
    p836 = sub.add_parser(
        "p836",
        help="P836: run every eligible workstream (strategies, conditional edges, "
        "recency study) and write the deliverables report",
    )
    p836.add_argument("--config", required=True)
    p836.add_argument("--report-only", action="store_true")
    p836.set_defaults(fn=_cmd_p836)
    st = sub.add_parser("status", help="progress, checkpoint and queue counts")
    st.add_argument("--state", required=True)
    st.set_defaults(fn=_cmd_status)
    ca = sub.add_parser(
        "cancel", help="stop dispatching, cancel the queue, drain running work"
    )
    ca.add_argument("--state", required=True)
    ca.set_defaults(fn=_cmd_cancel)
    rep = sub.add_parser("report", help="dashboard, daily summary, cumulative findings")
    rep.add_argument("--state", required=True)
    rep.add_argument("--out")
    rep.set_defaults(fn=_cmd_report)
    v = sub.add_parser(
        "verify-ledger", help="recompute the evidence and memory hash chains"
    )
    v.add_argument("--state", required=True)
    v.set_defaults(fn=_cmd_verify)
    u = sub.add_parser(
        "unlock-holdout", help="HUMAN ONLY: spend a family's single holdout look"
    )
    u.add_argument("--state", required=True)
    u.add_argument("--family", required=True)
    u.add_argument("--instrument-key", required=True)
    u.add_argument("--reviewer", required=True)
    u.add_argument("--reason", required=True)
    u.add_argument("--i-am-the-human-reviewer", action="store_true")
    u.set_defaults(fn=_cmd_unlock)
    s = sub.add_parser(
        "selftest",
        help="engineering null/power test on synthetic data (never evidence)",
    )
    s.add_argument("--dir")
    s.add_argument("--workers", type=int, default=2)
    s.set_defaults(fn=_cmd_selftest)
    ml = sub.add_parser(
        "enqueue-ml",
        help="queue a meta-labelling (QUANT-05) or adaptive-selector experiment",
    )
    ml.add_argument("--config", required=True)
    ml.add_argument("--kind", choices=["meta", "selector"], required=True)
    ml.add_argument("--base", help="plan id of the base strategy (meta)")
    ml.add_argument(
        "--candidates",
        default="QUANT-03,QUANT-04,I5-D,LAB-INTRADAY-REVERSAL-AFTER-SWEEP,I5-B",
    )
    ml.add_argument("--models", default="logistic,logistic_strong,tree,forest,boosting")
    ml.add_argument("--instrument-key")
    ml.set_defaults(fn=_cmd_enqueue_ml)
    args = p.parse_args(argv)
    result: int = args.fn(args)
    return result


if __name__ == "__main__":
    sys.exit(main())

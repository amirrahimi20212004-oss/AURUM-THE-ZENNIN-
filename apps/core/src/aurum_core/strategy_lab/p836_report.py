"""The P836 deliverables report, generated from the stores — never typed.

    python -m aurum_core.strategy_lab p836 --config ~/Aurum-Research/lab_config.json

runs (or resumes) the research loop, then writes
`<state>/reports/p836_report.md` and `p836_report.json` with the twelve
sections the directive requires, in its order. Every number comes from
the experiment store, research memory or a fresh dataset audit; a
section with nothing behind it says so instead of being filled in.

Engineering (synthetic) experiments are counted separately and never
appear as research results.
"""

from __future__ import annotations

import json
import time
from collections import Counter
from pathlib import Path
from typing import Any

from aurum_core.strategy_lab.data.manifest import load_dataset
from aurum_core.strategy_lab.data.profile import coverage_profile, execution_limitations
from aurum_core.strategy_lab.data.quality import audit
from aurum_core.strategy_lab.engine.simulator import ENGINE_VERSION
from aurum_core.strategy_lab.orchestration.config import LabConfig
from aurum_core.strategy_lab.orchestration.ledger import ResearchMemory
from aurum_core.strategy_lab.orchestration.loop import instrument_matches
from aurum_core.strategy_lab.orchestration.store import ExperimentStore
from aurum_core.strategy_lab.registry.catalog import CATALOG_BY_ID

P836_FAMILIES = ("P836-ORB",)
_KIND = {
    "conditional_edge": "conditional",
    "recency_study": "recency",
    "ml_meta_filter": "ml",
    "adaptive_selector": "ml",
    "pairs_spread": "strategy",
}


def _is_meta(family: str) -> bool:
    bare = family.removeprefix("ENGINEERING::")
    return bare.startswith(("COND::", "RECENCY::"))


def collect_p836(cfg: LabConfig) -> dict[str, Any]:
    state = cfg.state_dir
    store = ExperimentStore(state)
    memory = ResearchMemory(state / "memory.jsonl")
    statuses = memory.all_statuses()
    results: list[tuple[dict[str, Any], dict[str, Any], dict[str, Any]]] = []
    for row in store.rows("state='SUCCEEDED'"):
        result = store.result(row["experiment_id"]) or {}
        results.append((row, json.loads(row["spec_json"]), result))

    def real(res: dict[str, Any]) -> bool:
        return res.get("source_origin") == "real_market" and not res.get(
            "engineering_only"
        )

    counts: Counter[str] = Counter()
    for row, spec, res in results:
        kind = _KIND.get(spec["generator_id"], "strategy")
        counts[
            f"{'real' if real(res) else 'engineering'}:{kind}:{row['partition']}"
        ] += 1
    blocked_rows = [
        (row, json.loads(row["summary_json"] or "{}"))
        for row in store.rows()
        if json.loads(row["summary_json"] or "{}").get("status") == "BLOCKED"
    ]

    # 3. Dataset audits, recomputed now from the registered files.
    audits: list[dict[str, Any]] = []
    for entry in cfg.datasets:
        try:
            bars, manifest = load_dataset(entry.file)
        except Exception as exc:
            audits.append({"file": str(entry.file), "error": str(exc)})
            continue
        q = audit(bars, manifest)
        audits.append(
            {
                "file": str(entry.file),
                "instrument_key": entry.instrument_key,
                "aliases": list(entry.aliases),
                "role": entry.role,
                "provenance": {
                    "provider": manifest.provider,
                    "source_origin": manifest.source_origin,
                    "contract_type": manifest.contract_type,
                    "licence": manifest.licence,
                    "lineage": manifest.lineage,
                    "fingerprint": manifest.fingerprint,
                },
                "quality_status": q.status,
                "quality_failures": q.failures,
                "quality_warnings": q.warnings,
                "coverage": coverage_profile(bars),
                "execution_limitations": execution_limitations(bars, manifest),
                "cost_assumption": {
                    "spread": entry.cost.spread,
                    "slippage_per_side": entry.cost.slippage_per_side,
                    "commission_per_side": entry.cost.commission_per_side,
                    "source": entry.cost.assumption_source,
                },
            }
        )

    # 5 / 8. Strategy families: best development variant + validation look.
    strategy_rows: dict[str, dict[str, Any]] = {}
    for row, spec, res in results:
        fam = row["family_id"]
        if _is_meta(fam) or spec["generator_id"] in (
            "conditional_edge",
            "recency_study",
        ):
            continue
        summary = res.get("summary") or {}
        srow = strategy_rows.setdefault(
            fam,
            {
                "family": fam,
                "strategy_id": row["strategy_id"],
                "real_market": real(res),
                "dev_trials": 0,
                "best": None,
                "validation": None,
            },
        )
        if row["partition"] == "validation":
            srow["validation"] = {
                "avg_r": summary.get("avg_r"),
                "n_trades": summary.get("n_trades"),
                "status": (res.get("verdict") or {}).get("status"),
                "reasons": (res.get("verdict") or {}).get("reasons"),
            }
            continue
        srow["dev_trials"] += 1
        avg = summary.get("avg_r")
        best = srow["best"]
        if avg is not None and (best is None or avg > best["avg_r"]):
            srow["best"] = {
                "experiment_id": row["experiment_id"],
                "params": res.get("params"),
                "exit": res.get("exit_policy"),
                "timeframe_seconds": res.get("timeframe_seconds"),
                "avg_r": avg,
                "avg_r_gross": summary.get("avg_r_gross"),
                "n_trades": summary.get("n_trades"),
                "control_p": (res.get("controls") or {}).get("random_entry_p"),
                "bootstrap_p": (res.get("bootstrap") or {}).get("p_value_le_zero"),
                "cost_sensitivity_avg_r": res.get("cost_sensitivity_avg_r"),
                "break_even_cost_multiplier": res.get("break_even_cost_multiplier"),
                "diagnostics": res.get("diagnostics"),
                "by_regime": {
                    axis: {
                        k: {"n": v.get("n_trades"), "avg_r": v.get("avg_r")}
                        for k, v in (res.get("by_regime") or {}).get(axis, {}).items()
                    }
                    for axis in ("trend", "volatility", "session")
                },
            }
    for fam, srow in strategy_rows.items():
        st = statuses.get(fam)
        srow["status"] = st.status if st else "UNTESTED"
        srow["status_reason"] = st.reason if st else ""

    # 6. Conditional findings.
    conditional = []
    recency = []
    for row, spec, res in results:
        if (
            spec["generator_id"] == "conditional_edge"
            and row["partition"] == "development"
        ):
            c = res.get("conditional") or {}
            filters = sorted(
                c.get("filters", []),
                key=lambda f: (f.get("q_value") is None, f.get("q_value") or 1.0),
            )
            conditional.append(
                {
                    "family": row["family_id"],
                    "real_market": real(res),
                    "n_trades": c.get("n_trades"),
                    "unconditional": c.get("unconditional"),
                    "unavailable_conditions": c.get("unavailable_conditions"),
                    "best": c.get("best"),
                    "status": (res.get("verdict") or {}).get("status"),
                    "blocked": c.get("blocked"),
                    "top_filters": [
                        {
                            k: f.get(k)
                            for k in (
                                "name",
                                "n_taken",
                                "mean_r_unfiltered",
                                "mean_r_filtered",
                                "improvement_r",
                                "random_filter_p",
                                "q_value",
                                "stability",
                                "mean_fold_ic",
                                "status",
                                "fold_choices",
                            )
                        }
                        | {"cost_sensitivity": f.get("cost_sensitivity")}
                        for f in filters[:5]
                    ],
                    "n_filters_tested": c.get("n_filters_tested"),
                }
            )
        if (
            spec["generator_id"] == "conditional_edge"
            and row["partition"] == "validation"
        ):
            conditional.append(
                {
                    "family": row["family_id"],
                    "real_market": real(res),
                    "validation": res.get("conditional_validation"),
                    "status": (res.get("verdict") or {}).get("status"),
                    "reasons": (res.get("verdict") or {}).get("reasons"),
                }
            )
        if spec["generator_id"] == "recency_study":
            study = res.get("recency") or {}
            recency.append(
                {
                    "family": row["family_id"],
                    "real_market": real(res),
                    "blocked": study.get("blocked"),
                    "n_blocks": study.get("n_blocks"),
                    "unfiltered": study.get("unfiltered"),
                    "schemes": {
                        name: {
                            k: r.get(k)
                            for k in (
                                "n_taken",
                                "mean_r_filtered",
                                "total_r_filtered",
                                "improvement_r",
                                "oos_ic",
                                "stability",
                                "bootstrap_ci",
                                "vs_long_mean_block_diff_r",
                                "vs_long_p_holm",
                                "beats_long",
                            )
                        }
                        for name, r in (study.get("schemes") or {}).items()
                    },
                    "nested_choice_counts": study.get("nested_choice_counts"),
                }
            )

    # 11. Data blockers: families that cannot run on any registered dataset.
    manifests = []
    for entry in cfg.datasets:
        try:
            manifests.append((entry, load_dataset(entry.file)[1]))
        except Exception:
            continue
    blockers: list[dict[str, Any]] = []
    for sid in P836_FAMILIES:
        cat = CATALOG_BY_ID[sid]
        if not any(instrument_matches(cat, e, m) for e, m in manifests):
            blockers.append(
                {
                    "subject": sid,
                    "status": "BLOCKED",
                    "reason": f"needs {list(cat.required_instruments)} data; registered: "
                    f"{sorted({m.instrument for _, m in manifests}) or 'none'}",
                }
            )
    for k, s in sorted(statuses.items()):
        if s.status == "BLOCKED":
            blockers.append({"subject": k, "status": "BLOCKED", "reason": s.reason})
    for row, summary in blocked_rows:
        blockers.append(
            {
                "subject": row["family_id"],
                "status": "BLOCKED",
                "reason": summary.get("reason", ""),
            }
        )
    seen: set[tuple[str, str]] = set()
    blockers = [
        b
        for b in blockers
        if (b["subject"], b["reason"]) not in seen
        and not seen.add((b["subject"], b["reason"]))  # type: ignore[func-returns-value]
    ]

    real_total = sum(v for k, v in counts.items() if k.startswith("real:"))
    verdicts = Counter(
        s.status for k, s in statuses.items() if not k.startswith("ENGINEERING::")
    )
    mlflow_db = state / "mlflow.db"
    priorities = _next_priorities(strategy_rows, conditional, blockers, real_total)
    return {
        "generated_utc": time.strftime("%Y-%m-%d %H:%M:%SZ", time.gmtime()),
        "state_dir": str(state),
        "execution_model": {
            "strategy_lab_engine": ENGINE_VERSION,
            "aurum_research_execution": "doc-11-v2 (DOC-11 §4.5; docs/85 §2)",
            "conservative_bound_is_headline": True,
            "same_bar_ambiguity": "stop-first conservative bound; optimistic bound reported beside it",
        },
        "f3_f4": "see docs/85 §2: F3 fixed as doc-11-v2, F4 test corrected",
        "dataset_audits": audits,
        "experiment_counts": dict(sorted(counts.items())),
        "real_market_experiments": real_total,
        "strategies": sorted(strategy_rows.values(), key=lambda e: e["family"]),
        "conditional": conditional,
        "recency": recency,
        "mlflow": {
            "enabled": cfg.mlflow,
            "tracking_uri": f"sqlite:///{mlflow_db}" if mlflow_db.exists() else None,
            "evidence_ledger": str(state / "evidence.jsonl"),
        },
        "verdicts": dict(verdicts),
        "blockers": blockers,
        "next_priorities": priorities,
    }


def _next_priorities(
    strategies: dict[str, dict[str, Any]],
    conditional: list[dict[str, Any]],
    blockers: list[dict[str, Any]],
    real_total: int,
) -> list[str]:
    out: list[str] = []
    if real_total == 0:
        out.append(
            "No real-market experiment has run: register a real dataset "
            "(scripts/strategy_lab_export.py, then `import-csv`) before anything else."
        )
    for c in conditional:
        if c.get("status") == "PROMISING" and "validation" not in c:
            out.append(
                f"{c['family']}: PROMISING conditional filter {c.get('best')} awaits its "
                "single validation look (queued automatically)."
            )
        if "validation" in c and c.get("status") == "PROMISING":
            out.append(
                f"{c['family']}: conditional filter held on validation — replicate it "
                "frozen on another instrument/timeframe before believing it."
            )
    for fam, s in sorted(strategies.items()):
        if s.get("status") == "PROMISING":
            out.append(f"{fam}: PROMISING — replication on new data is the next test.")
    inconclusive = [
        (fam, s)
        for fam, s in strategies.items()
        if s.get("status") == "INCONCLUSIVE" and s.get("best")
    ]
    inconclusive.sort(key=lambda x: -(x[1]["best"].get("n_trades") or 0))
    for fam, s in inconclusive[:3]:
        out.append(
            f"{fam}: INCONCLUSIVE on {s['best'].get('n_trades')} trades — more data, "
            "not more parameters."
        )
    for b in blockers[:5]:
        out.append(f"Unblock {b['subject']}: {b['reason']}")
    out.append(
        "Do not re-optimise FAILED families; any new idea for them is a new, "
        "pre-registered hypothesis with its own trial count."
    )
    return out


def _fmt(v: Any, nd: int = 3) -> str:
    if v is None:
        return "—"
    if isinstance(v, float):
        return f"{v:+.{nd}f}"
    return str(v)


def render_p836(d: dict[str, Any]) -> str:
    lines = [
        "# P836 — real-market activation and conditional edge discovery",
        "",
        f"Generated {d['generated_utc']} from `{d['state_dir']}`. Every number below "
        "comes from the stores; engineering (synthetic) runs are never research results.",
        "",
        "## 1. Execution model",
        "",
    ]
    for k, v in d["execution_model"].items():
        lines.append(f"- {k}: {v}")
    lines += ["", "## 2. F3 / F4", "", d["f3_f4"], "", "## 3. Dataset audit", ""]
    if not d["dataset_audits"]:
        lines.append("No dataset registered in the config.")
    for a in d["dataset_audits"]:
        if "error" in a:
            lines.append(f"- `{a['file']}`: **cannot load** — {a['error']}")
            continue
        c = a["coverage"]
        lines += [
            f"### {a['instrument_key']} (`{Path(a['file']).name}`)",
            "",
            f"- provenance: {a['provenance']['provider']} / {a['provenance']['source_origin']} / "
            f"{a['provenance']['contract_type']}; licence: {a['provenance']['licence']}",
            f"- coverage: {c.get('first_open_utc')} → {c.get('last_open_utc')} "
            f"({c.get('span_years')} years, {c.get('n_bars')} bars, "
            f"{c.get('timeframe_seconds')}s)",
            f"- missing vs the stated 24x5 calendar: {c.get('missing_share')} "
            f"(bars outside it: {c.get('bars_outside_calendar')})",
            f"- quality: **{a['quality_status']}**; failures: {a['quality_failures'] or 'none'}",
            f"- warnings: {'; '.join(a['quality_warnings']) or 'none'}",
            f"- cost assumption: spread {a['cost_assumption']['spread']}, slippage/side "
            f"{a['cost_assumption']['slippage_per_side']}, commission/side "
            f"{a['cost_assumption']['commission_per_side']} ({a['cost_assumption']['source']})",
            "- execution-data limitations:",
            *[f"  - {x}" for x in a["execution_limitations"]],
            "",
        ]
    lines += [
        "## 4. Experiments executed",
        "",
        f"**Real-market experiments: {d['real_market_experiments']}.**",
        "",
        *[f"- {k}: {v}" for k, v in d["experiment_counts"].items()],
        "",
        "## 5. Strategy-by-strategy performance (development = exploratory)",
        "",
        "| family | status | dev trials | best dev avg R (net) | gross | trades | control p | validation |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for s in d["strategies"]:
        b = s.get("best") or {}
        v = s.get("validation") or {}
        tag = "" if s["real_market"] else " *(engineering)*"
        lines.append(
            f"| {s['family']}{tag} | {s['status']} | {s['dev_trials']} | {_fmt(b.get('avg_r'))} | "
            f"{_fmt(b.get('avg_r_gross'))} | {_fmt(b.get('n_trades'))} | {_fmt(b.get('control_p'))} | "
            f"{v.get('status', '—')} {_fmt(v.get('avg_r'))} |"
        )
    if not d["strategies"]:
        lines.append("| — | no strategy experiment has completed | | | | | | |")
    lines += ["", "## 6. Conditional performance", ""]
    for c in d["conditional"]:
        tag = "" if c["real_market"] else " *(engineering)*"
        if "validation" in c:
            v = c["validation"] or {}
            lines += [
                f"### {c['family']} — validation look{tag}: **{c['status']}**",
                "",
                f"- frozen filter: `{json.dumps(v.get('filter'))}`",
                f"- validation trades {v.get('n_validation_trades')}, taken {v.get('n_taken')}: "
                f"unfiltered {_fmt(v.get('mean_r_unfiltered'))}R → filtered "
                f"{_fmt(v.get('mean_r_filtered'))}R, random-filter p {_fmt(v.get('random_filter_p'))}",
                f"- reasons: {'; '.join(c.get('reasons') or []) or 'none'}",
                "",
            ]
            continue
        u = c.get("unconditional") or {}
        lines += [
            f"### {c['family']}{tag}: **{c['status']}**",
            "",
            f"- {c.get('n_trades')} development trades; unconditional {_fmt(u.get('mean_r'))}R "
            f"(CI {u.get('bootstrap_ci')}); {c.get('n_filters_tested')} filters tested; "
            f"best: {c.get('best') or 'none'}",
            f"- unavailable conditions: {c.get('unavailable_conditions') or 'none'}",
        ]
        if c.get("blocked"):
            lines.append(f"- blocked: {c['blocked']}")
        lines += [
            "",
            "| filter | taken | unfiltered | filtered | improvement | p | q | stability | status |",
            "|---|---|---|---|---|---|---|---|---|",
        ]
        for f in c["top_filters"]:
            lines.append(
                f"| {f['name']} | {f['n_taken']} | {_fmt(f['mean_r_unfiltered'])} | "
                f"{_fmt(f['mean_r_filtered'])} | {_fmt(f['improvement_r'])} | "
                f"{_fmt(f['random_filter_p'])} | {_fmt(f['q_value'])} | "
                f"{_fmt(f['stability'], 2)} | {f['status']} |"
            )
        lines.append("")
    if not d["conditional"]:
        lines.append("No conditional study has completed.")
    lines += ["", "## 7. Recent vs long history", ""]
    for r in d["recency"]:
        tag = "" if r["real_market"] else " *(engineering)*"
        lines.append(f"### {r['family']}{tag}")
        if r.get("blocked"):
            lines += ["", f"Blocked: {r['blocked']}", ""]
            continue
        u = r.get("unfiltered") or {}
        lines += [
            "",
            f"{r['n_blocks']} monthly test blocks; unfiltered {_fmt(u.get('mean_r'))}R over "
            f"{u.get('n_test_trades')} trades. Nested choices: {r.get('nested_choice_counts')}",
            "",
            "| scheme | taken | filtered R | total | IC | stability | vs long Δ/block | Holm p | beats long |",
            "|---|---|---|---|---|---|---|---|---|",
        ]
        for name, s in r["schemes"].items():
            lines.append(
                f"| {name} | {s['n_taken']} | {_fmt(s['mean_r_filtered'])} | "
                f"{_fmt(s['total_r_filtered'], 2)} | {_fmt(s['oos_ic'])} | "
                f"{_fmt(s['stability'], 2)} | {_fmt(s.get('vs_long_mean_block_diff_r'))} | "
                f"{_fmt(s.get('vs_long_p_holm'))} | {s.get('beats_long', '—')} |"
            )
        lines.append("")
    if not d["recency"]:
        lines.append("No recency study has completed.")
    lines += [
        "",
        "## 8. Transaction-cost sensitivity (best development variant, avg net R by cost multiple)",
        "",
    ]
    for s in d["strategies"]:
        b = s.get("best") or {}
        if b.get("cost_sensitivity_avg_r"):
            lines.append(
                f"- {s['family']}: {b['cost_sensitivity_avg_r']}; break-even "
                f"{_fmt(b.get('break_even_cost_multiplier'), 2)}x"
            )
    lines += [
        "",
        "## 9. MLflow and evidence records",
        "",
        f"- MLflow enabled: {d['mlflow']['enabled']}; tracking URI: {d['mlflow']['tracking_uri'] or 'none'}",
        f"- append-only evidence ledger: `{d['mlflow']['evidence_ledger']}`",
        "",
        "## 10. Scientific verdicts (research families only)",
        "",
        *([f"- {k}: {v}" for k, v in sorted(d["verdicts"].items())] or ["- none yet"]),
        "",
        "No result here is a profitability claim. PROMISING means "
        "'worth an independent test', never 'works'.",
        "",
        "## 11. Data blockers",
        "",
        *([f"- {b['subject']}: {b['reason']}" for b in d["blockers"]] or ["- none"]),
        "",
        "## 12. Next research priorities",
        "",
        *[f"{i}. {p}" for i, p in enumerate(d["next_priorities"], 1)],
        "",
    ]
    return "\n".join(lines)


def write_p836_report(cfg: LabConfig) -> dict[str, Path]:
    out = cfg.state_dir / "reports"
    out.mkdir(parents=True, exist_ok=True)
    data = collect_p836(cfg)
    paths = {"markdown": out / "p836_report.md", "json": out / "p836_report.json"}
    paths["markdown"].write_text(render_p836(data), encoding="utf-8")
    paths["json"].write_text(json.dumps(data, indent=1, default=str), encoding="utf-8")
    return paths

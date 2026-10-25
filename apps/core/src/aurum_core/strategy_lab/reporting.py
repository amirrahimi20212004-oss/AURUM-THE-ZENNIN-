"""Dashboard, daily summary and cumulative findings (directive §27).

Everything is generated from the authoritative stores — the experiment
store, the evidence ledger, research memory, the holdout ledger and the
static catalogue — never hand-assembled. Exploratory (development)
evidence and independent (validation / holdout) evidence are kept in
separate columns and sections, always.

The dashboard is one self-contained HTML file (no network, no external
scripts) with client-side filtering.
"""

from __future__ import annotations

import html
import json
import time
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

from aurum_core.strategy_lab.data.splits import HoldoutLedger
from aurum_core.strategy_lab.orchestration.ledger import EvidenceLedger, ResearchMemory
from aurum_core.strategy_lab.orchestration.store import ExperimentStore
from aurum_core.strategy_lab.registry.catalog import (
    CATALOG,
    CATALOG_BY_ID,
    TSG_CRAWL_COVERAGE,
)
from aurum_core.strategy_lab.registry.query import duplicate_groups, summary_counts


def collect(state_dir: Path) -> dict[str, Any]:
    store = ExperimentStore(state_dir)
    memory = ResearchMemory(state_dir / "memory.jsonl")
    ledger = EvidenceLedger(state_dir / "evidence.jsonl")
    holdouts = HoldoutLedger(state_dir / "holdout_ledger.jsonl")
    rows = store.rows()
    families: dict[str, dict[str, Any]] = defaultdict(
        lambda: {"dev": [], "val": [], "blocked": []}
    )
    warnings: list[str] = []
    cost_warnings: list[str] = []
    for r in rows:
        spec = json.loads(r["spec_json"])
        summary = json.loads(r["summary_json"] or "{}")
        fam = families[r["family_id"]]
        fam.setdefault("strategy_id", r["strategy_id"])
        fam.setdefault("instrument_key", r["instrument_key"])
        if summary.get("status") == "BLOCKED":
            fam["blocked"].append(summary.get("reason", ""))
            continue
        if r["state"] != "SUCCEEDED":
            continue
        result = store.result(r["experiment_id"]) or {}
        item = {
            "id": r["experiment_id"],
            "stage": spec.get("design_stage"),
            "timeframe": result.get("timeframe_seconds"),
            "data_level": result.get("data_level"),
            "contract_type": result.get("contract_type"),
            "exit": result.get("exit_policy"),
            "regime_filter": result.get("regime_filter"),
            **summary,
            "engineering_only": result.get("engineering_only"),
        }
        (fam["val"] if r["partition"] == "validation" else fam["dev"]).append(item)
        for w in result.get("quality_warnings", [])[:3]:
            warnings.append(f"{result.get('dataset_id')}: {w}")
        be = result.get("break_even_cost_multiplier")
        if be is not None and be < 1.5 and (summary.get("avg_r_gross") or 0) > 0:
            cost_warnings.append(
                f"{r['family_id']} {r['experiment_id'][:14]}: edge vanishes at {be:.2f}x assumed costs"
            )
    statuses = memory.all_statuses()
    progress_path = state_dir / "progress.json"
    progress = json.loads(progress_path.read_text()) if progress_path.exists() else {}
    # Engineering (synthetic) families never count as research results.
    status_counts = Counter(
        s.status for k, s in statuses.items() if not k.startswith("ENGINEERING::")
    )
    engineering_families = sum(k.startswith("ENGINEERING::") for k in statuses)
    reg = summary_counts()
    return {
        "generated_utc": time.strftime("%Y-%m-%d %H:%M:%SZ", time.gmtime()),
        "state_dir": str(state_dir),
        "catalog_counts": reg,
        "n_catalog": len(CATALOG),
        "n_implemented": reg["implementation_status"].get("implemented", 0),
        "n_blocked_catalog": reg["implementation_status"].get("blocked", 0),
        "experiment_counts": store.counts(),
        "status_counts": dict(status_counts),
        "engineering_families": engineering_families,
        "statuses": {
            k: {
                "status": v.status,
                "reason": v.reason,
                "ts": v.ts,
                "evidence": list(v.evidence),
            }
            for k, v in statuses.items()
        },
        "families": families,
        "quality_warnings": sorted(set(warnings)),
        "cost_warnings": sorted(set(cost_warnings)),
        "progress": progress,
        "ledger_records": ledger.verify(),
        "memory_records": memory.verify(),
        "memory_kinds": memory.by_kind(),
        "holdouts": holdouts.summary(),
        "duplicate_groups": [
            (
                g.__dict__
                if hasattr(g, "__dict__")
                else {"group_id": g.group_id, "members": g.members}
            )
            for g in duplicate_groups()
        ],
        "tsg": TSG_CRAWL_COVERAGE,
        "follow_ups": [r["body"] for r in memory.records() if r["kind"] == "follow_up"],
        "failures": [r["body"] for r in memory.records() if r["kind"] == "failure"],
        "limitations": [
            r["body"] for r in memory.records() if r["kind"] == "limitation"
        ],
    }


def _best(items: list[dict[str, Any]]) -> dict[str, Any] | None:
    scored = [i for i in items if i.get("avg_r") is not None]
    return max(scored, key=lambda i: i["avg_r"]) if scored else None


def family_rows(data: dict[str, Any]) -> list[dict[str, Any]]:
    out = []
    for fam_id, fam in sorted(data["families"].items()):
        sid = fam.get("strategy_id", "")
        spec = CATALOG_BY_ID.get(sid)
        best_dev = _best(fam["dev"])
        val = fam["val"][0] if fam["val"] else None
        status = data["statuses"].get(fam_id, {}).get("status", "UNTESTED")
        out.append(
            {
                "family": fam_id,
                "strategy_id": sid,
                "name": spec.original_name if spec else sid,
                "strategy_family": spec.family if spec else "",
                "provenance": (spec.provenance_class or "unclassified") if spec else "",
                "instrument": fam.get("instrument_key", ""),
                "timeframe": best_dev.get("timeframe") if best_dev else None,
                "data_level": (
                    best_dev.get("data_level")
                    if best_dev
                    else (spec.min_data_level if spec else "")
                ),
                "status": status,
                "dev_trials": len(fam["dev"]),
                "dev_best_avg_r": best_dev.get("avg_r") if best_dev else None,
                "dev_best_gross_r": best_dev.get("avg_r_gross") if best_dev else None,
                "dev_best_trades": best_dev.get("n_trades") if best_dev else None,
                "dev_best_control_p": best_dev.get("control_p") if best_dev else None,
                "val_avg_r": val.get("avg_r") if val else None,
                "val_trades": val.get("n_trades") if val else None,
                "val_status": val.get("status") if val else None,
                "blocked": "; ".join(fam["blocked"][:1]),
                "engineering_only": bool(best_dev and best_dev.get("engineering_only")),
            }
        )
    return out


def _fmt(v: Any) -> str:
    if v is None:
        return "—"
    if isinstance(v, float):
        return f"{v:+.3f}" if abs(v) < 100 else f"{v:.0f}"
    return html.escape(str(v))


def render_dashboard(data: dict[str, Any]) -> str:
    rows = family_rows(data)
    counts = data["experiment_counts"]
    sc = data["status_counts"]
    prog = data.get("progress", {})
    res = prog.get("resources", {})
    remaining = prog.get("budget_remaining", {})
    cards = [
        ("Strategies registered", data["n_catalog"]),
        ("Implemented", data["n_implemented"]),
        ("Blocked (catalogue)", data["n_blocked_catalog"]),
        ("Queued", counts.get("QUEUED", 0)),
        ("Running", counts.get("RUNNING", 0)),
        ("Completed", counts.get("SUCCEEDED", 0)),
        ("Failed hypotheses", sc.get("FAILED", 0)),
        ("Inconclusive", sc.get("INCONCLUSIVE", 0)),
        ("Promising", sc.get("PROMISING", 0)),
        ("Validated", sc.get("VALIDATED", 0)),
        ("Blocked families", sc.get("BLOCKED", 0)),
        ("Data-quality warnings", len(data["quality_warnings"])),
        ("Cost warnings", len(data["cost_warnings"])),
        ("Engineering-only families (not evidence)", data["engineering_families"]),
    ]
    card_html = "".join(
        f'<div class="card"><div class="n">{_fmt(v) if not isinstance(v, int) else v}</div>'
        f'<div class="l">{html.escape(k)}</div></div>'
        for k, v in cards
    )
    cols = [
        ("family", "Family (strategy@instrument)"),
        ("name", "Strategy"),
        ("strategy_family", "Group"),
        ("provenance", "Class"),
        ("timeframe", "TF (s)"),
        ("data_level", "Data"),
        ("status", "Status"),
        ("dev_trials", "Dev trials"),
        ("dev_best_avg_r", "Dev best R (net)"),
        ("dev_best_gross_r", "Dev best R (gross)"),
        ("dev_best_trades", "Dev trades"),
        ("dev_best_control_p", "Control p"),
        ("val_avg_r", "Validation R (net)"),
        ("val_trades", "Val trades"),
        ("val_status", "Val verdict"),
        ("blocked", "Blocked by"),
    ]
    head = "".join(f"<th>{html.escape(label)}</th>" for _, label in cols)
    body = (
        "".join(
            '<tr data-status="{s}" data-family="{g}" data-instrument="{i}" data-tf="{t}" data-level="{d}"{e}>'.format(
                s=html.escape(r["status"]),
                g=html.escape(r["strategy_family"]),
                i=html.escape(r["instrument"]),
                t=r["timeframe"] or "",
                d=html.escape(str(r["data_level"])),
                e=' class="eng"' if r["engineering_only"] else "",
            )
            + "".join(f"<td>{_fmt(r[k])}</td>" for k, _ in cols)
            + "</tr>"
            for r in rows
        )
        or f'<tr><td colspan="{len(cols)}">No experiments yet. Real-market datasets are needed (see Blockers).</td></tr>'
    )
    reg_rows = "".join(
        f'<tr data-family="{html.escape(s.family)}" data-level="{s.min_data_level}" data-impl="{s.implementation_status}">'
        f"<td>{html.escape(s.strategy_id)}</td><td>{html.escape(s.original_name)}</td><td>{html.escape(s.family)}</td>"
        f"<td>{html.escape(s.provenance_class or 'unclassified')}</td><td>{html.escape(s.source_verification)}</td>"
        f"<td>{s.min_data_level}</td><td>{html.escape(s.implementation_status)}</td>"
        f"<td>{html.escape(s.reconstruction_of or '')}</td><td>{html.escape(s.duplicate_group or '')}</td>"
        f"<td>{html.escape('; '.join(s.blockers))}</td></tr>"
        for s in CATALOG
    )

    def options(values: list[str]) -> str:
        return '<option value="">all</option>' + "".join(
            f'<option value="{html.escape(v)}">{html.escape(v)}</option>'
            for v in sorted(set(values))
            if v
        )

    lists = []
    for title, items in (
        ("Data-quality warnings", data["quality_warnings"]),
        ("Execution-cost warnings", data["cost_warnings"]),
        (
            "Failure explanations",
            [f"{f['subject']}: {f['explanation']}" for f in data["failures"]],
        ),
        (
            "Follow-up proposals",
            [
                f"{f['subject']}: {f['proposal']} — {f['reason']}"
                for f in data["follow_ups"]
            ],
        ),
        (
            "Limitations",
            [
                f"{x['subject']}: {x['kind']}: {x['detail']}"
                for x in data["limitations"]
            ][-60:],
        ),
    ):
        lis = "".join(f"<li>{html.escape(x)}</li>" for x in items) or "<li>none</li>"
        lists.append(f"<section><h2>{html.escape(title)}</h2><ul>{lis}</ul></section>")
    resources = (
        f"CPUs {res.get('usable_cpus', '—')}, available memory {res.get('available_memory_gb', '—')} GB, "
        f"disk free {res.get('disk_free_gb', '—')} GB; budget remaining: "
        f"{remaining.get('experiments', '—')} experiments, {remaining.get('seconds', '—')} s"
    )
    tsg = data["tsg"]
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>Aurum Strategy Lab</title>
<style>
:root{{--bg:#fbfaf7;--fg:#1d1d1b;--muted:#6b6a65;--line:#e3e1da;--card:#fff;--accent:#8a6d1f;--bad:#a33;--ok:#2e6b3a}}
@media (prefers-color-scheme: dark){{:root{{--bg:#151513;--fg:#ecebe6;--muted:#a3a29b;--line:#34332f;--card:#1e1e1b;--accent:#d8b45a;--bad:#e07a7a;--ok:#7cc48a}}}}
body{{margin:0;padding:16px;background:var(--bg);color:var(--fg);font:14px/1.45 system-ui,-apple-system,Segoe UI,sans-serif}}
h1{{font-size:20px;margin:0 0 4px}} h2{{font-size:15px;margin:22px 0 8px}} .muted{{color:var(--muted)}}
.cards{{display:grid;grid-template-columns:repeat(auto-fill,minmax(130px,1fr));gap:8px;margin:12px 0}}
.card{{background:var(--card);border:1px solid var(--line);border-radius:8px;padding:10px}} .n{{font-size:20px;font-weight:600}} .l{{color:var(--muted);font-size:12px}}
.scroll{{overflow-x:auto;border:1px solid var(--line);border-radius:8px}} table{{border-collapse:collapse;width:100%;font-size:12.5px}}
th,td{{padding:6px 8px;border-bottom:1px solid var(--line);text-align:left;white-space:nowrap}} th{{position:sticky;top:0;background:var(--card)}}
tr.eng td{{color:var(--muted);font-style:italic}} .filters{{display:flex;flex-wrap:wrap;gap:8px;margin:8px 0}}
select{{background:var(--card);color:var(--fg);border:1px solid var(--line);border-radius:6px;padding:4px}}
.banner{{border-left:4px solid var(--accent);padding:8px 12px;background:var(--card);margin:10px 0}}
</style></head><body>
<h1>Aurum Strategy Lab</h1>
<div class="muted">Generated {data['generated_utc']} from {html.escape(data['state_dir'])}. Ledger {data['ledger_records']} records (hash chain verified), memory {data['memory_records']} records.</div>
<div class="banner"><b>Reading this page.</b> "Dev" columns are exploratory: chosen from many trials on the development window. Only "Validation" columns are independent evidence, and only VALIDATED (holdout, opened by a named human) meets the full bar. VALIDATED is not "profitable". Italic rows are engineering runs on synthetic data and are never evidence.</div>
<div class="cards">{card_html}</div>
<div class="muted">Resources: {html.escape(resources)}. Holdouts: {data['holdouts']}.</div>
<h2>Strategy comparison</h2>
<div class="filters">
<label>Status <select data-f="status">{options([r['status'] for r in rows])}</select></label>
<label>Group <select data-f="family">{options([r['strategy_family'] for r in rows])}</select></label>
<label>Instrument <select data-f="instrument">{options([r['instrument'] for r in rows])}</select></label>
<label>Timeframe <select data-f="tf">{options([str(r['timeframe']) for r in rows if r['timeframe']])}</select></label>
<label>Data level <select data-f="level">{options([str(r['data_level']) for r in rows])}</select></label>
</div>
<div class="scroll"><table id="cmp"><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></div>
<h2>Strategy registry ({data['n_catalog']} entries)</h2>
<div class="muted">Trading Strategy Guides audit: <b>{html.escape(tsg['status'])}</b> — {html.escape(tsg['attempt'])}</div>
<div class="filters">
<label>Group <select data-r="family">{options([s.family for s in CATALOG])}</select></label>
<label>Data level <select data-r="level">{options([s.min_data_level for s in CATALOG])}</select></label>
<label>Implementation <select data-r="impl">{options([s.implementation_status for s in CATALOG])}</select></label>
</div>
<div class="scroll"><table id="reg"><thead><tr><th>ID</th><th>Name</th><th>Group</th><th>Class</th><th>Source</th><th>Data</th><th>Implementation</th><th>Reconstructs</th><th>Duplicate group</th><th>Blockers</th></tr></thead><tbody>{reg_rows}</tbody></table></div>
{''.join(lists)}
<script>
function wire(attr,tableId){{const sels=[...document.querySelectorAll('select['+attr+']')];
const apply=()=>{{const want=Object.fromEntries(sels.map(s=>[s.getAttribute(attr),s.value]));
document.querySelectorAll('#'+tableId+' tbody tr').forEach(tr=>{{let ok=true;for(const [k,v] of Object.entries(want)){{if(v&&tr.dataset[k]!==v)ok=false}}tr.style.display=ok?'':'none'}})}};
sels.forEach(s=>s.addEventListener('change',apply))}}
wire('data-f','cmp');wire('data-r','reg');
</script></body></html>"""


def render_findings(data: dict[str, Any]) -> str:
    rows = family_rows(data)
    lines = [
        "# Strategy Lab — cumulative scientific findings",
        "",
        f"_Generated {data['generated_utc']} from the authoritative stores. Development figures are exploratory; "
        "validation figures are the only independent evidence. No profitability claim is made or implied._",
        "",
        f"- Strategies registered: {data['n_catalog']} (implemented {data['n_implemented']}, blocked {data['n_blocked_catalog']})",
        f"- Experiments: {data['experiment_counts']}",
        f"- Research statuses: {data['status_counts'] or 'none yet'}",
        f"- Holdouts: {data['holdouts']}",
        f"- Evidence ledger: {data['ledger_records']} records, hash chain verified",
        "",
        "## By family",
        "",
        "| Family | Status | Dev trials | Dev best net R | Dev gross R | Validation net R | Val trades |",
        "|---|---|---|---|---|---|---|",
    ]
    for r in rows:
        lines.append(
            f"| {r['family']} | {r['status']} | {r['dev_trials']} | {_fmt(r['dev_best_avg_r'])} | "
            f"{_fmt(r['dev_best_gross_r'])} | {_fmt(r['val_avg_r'])} | {_fmt(r['val_trades'])} |"
        )
    if not rows:
        lines.append("| — | no experiments have run on real-market data | | | | | |")
    lines += ["", "## Failures (preserved)", ""]
    lines += [
        f"- **{f['subject']}** — {f['explanation']} (diagnosis: {', '.join(f['diagnosis']) or '—'})"
        for f in data["failures"]
    ] or ["- none recorded"]
    lines += ["", "## Data and execution limitations", ""]
    lines += [
        f"- {x['subject']}: {x['kind']} — {x['detail']}" for x in data["limitations"]
    ] or ["- none recorded"]
    lines += ["", "## Execution-cost warnings", ""] + (
        [f"- {w}" for w in data["cost_warnings"]] or ["- none"]
    )
    return "\n".join(lines) + "\n"


def render_daily(data: dict[str, Any], *, since_epoch: float) -> str:
    recent = {k: v for k, v in data["statuses"].items() if _ts(v["ts"]) >= since_epoch}
    lines = [
        f"# Strategy Lab daily summary — {time.strftime('%Y-%m-%d', time.gmtime())}",
        "",
    ]
    lines.append(f"- Experiments by state: {data['experiment_counts']}")
    lines.append(f"- Status changes in the last 24h: {len(recent)}")
    for k, v in sorted(recent.items()):
        lines.append(f"  - {k}: **{v['status']}** — {v['reason']}")
    lines.append(f"- New follow-up proposals: {len(data['follow_ups'])} (cumulative)")
    lines.append(
        f"- Data-quality warnings: {len(data['quality_warnings'])}; cost warnings: {len(data['cost_warnings'])}"
    )
    return "\n".join(lines) + "\n"


def _ts(text: str) -> float:
    from datetime import datetime

    return datetime.fromisoformat(text).timestamp()


def write_reports(state_dir: Path, out_dir: Path | None = None) -> dict[str, Path]:
    out = out_dir or state_dir / "reports"
    out.mkdir(parents=True, exist_ok=True)
    data = collect(state_dir)
    paths = {
        "dashboard": out / "dashboard.html",
        "findings": out / "findings.md",
        "daily": out / f"daily-{time.strftime('%Y-%m-%d', time.gmtime())}.md",
        "data": out / "dashboard.json",
    }
    paths["dashboard"].write_text(render_dashboard(data), encoding="utf-8")
    paths["findings"].write_text(render_findings(data), encoding="utf-8")
    paths["daily"].write_text(
        render_daily(data, since_epoch=time.time() - 86_400), encoding="utf-8"
    )
    paths["data"].write_text(json.dumps(data, indent=1, default=str), encoding="utf-8")
    return paths

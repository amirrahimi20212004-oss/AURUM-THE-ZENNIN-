"""Strategy Lab catalogue, TSG crawler and LSE diagnostic."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from aurum_core.strategy_lab.data.lse_diagnose import diagnose, probe, render
from aurum_core.strategy_lab.orchestration.plans import PLANS, plan_problems
from aurum_core.strategy_lab.registry.catalog import (
    CATALOG,
    CATALOG_BY_ID,
    TSG_CANDIDATES,
)
from aurum_core.strategy_lab.registry.models import StrategySpec
from aurum_core.strategy_lab.registry.query import catalog_problems, duplicate_groups
from aurum_core.strategy_lab.registry.tsg_crawler import (
    FetchResult,
    classify_page,
    crawl,
    match_candidates,
)
from aurum_core.strategy_lab.strategies import KNOWN_IMPLEMENTATIONS

REQUIRED_IDS = (
    [f"TSG-{i:02d}" for i in range(1, 43)]
    + ["RASCHKE-A", "RASCHKE-B", "NASDAQ-A", "RECON-NQ-ORB", "FTSE-MON"]
    + [f"FLOW-{x}" for x in "ABCDE"]
    + [f"QUANT-{i:02d}" for i in range(1, 12)]
    + [f"I5-{x}" for x in "ABCDE"]
    + [f"AURUM-{i:02d}" for i in range(1, 18)]
    + [f"BASE-0{i}" for i in range(1, 7)]
    + ["LAB-ADAPTIVE-SELECTOR"]
)


def test_every_directive_family_is_registered() -> None:
    missing = [sid for sid in REQUIRED_IDS if sid not in CATALOG_BY_ID]
    assert missing == []
    assert len(TSG_CANDIDATES) == 42


def test_catalogue_and_plans_are_consistent() -> None:
    assert catalog_problems(known_generators=KNOWN_IMPLEMENTATIONS) == []
    assert plan_problems() == []
    for sid in PLANS:
        assert CATALOG_BY_ID[sid].implementation_status in (
            "implemented",
            "partially_implemented",
        ), sid


def test_unread_sources_are_never_implemented_under_their_own_name() -> None:
    for spec in TSG_CANDIDATES:
        assert (
            spec.provenance_class is None and spec.source_verification == "INACCESSIBLE"
        )
        assert spec.implementation_status == "blocked"
    recon = [s for s in CATALOG if s.provenance_class == "C"]
    assert recon and all(s.reconstruction_of and s.missing_rules for s in recon)
    assert all(
        "RECONSTRUCTION" in s.rule_provenance or s.reconstruction_of.startswith("SRC-")  # type: ignore[union-attr]
        for s in recon
    )


def test_spec_invariants_are_enforced() -> None:
    base = CATALOG_BY_ID["RECON-RSI-EXTREME"]
    from dataclasses import replace

    with pytest.raises(ValueError, match="class A"):
        replace(base, provenance_class="A", source_verification="UNVERIFIED")
    with pytest.raises(ValueError, match="reconstruction_of"):
        replace(base, reconstruction_of=None)
    with pytest.raises(ValueError, match="implementation_ref"):
        replace(base, implementation_ref=None)
    assert isinstance(base, StrategySpec)


def test_duplicates_are_grouped() -> None:
    groups = {g.group_id: set(g.members) for g in duplicate_groups()}
    assert {"TSG-01", "TSG-02", "RECON-SILVER-BULLET"} <= groups["DG-SILVER-BULLET"]
    assert {"TSG-40", "BASE-01"} <= groups["DG-RANDOM"]


def _site(pages: dict[str, tuple[int, str]]):  # type: ignore[no-untyped-def]
    calls: list[str] = []

    def fetch(url: str) -> FetchResult:
        calls.append(url)
        status, body = pages.get(url, (404, ""))
        return FetchResult(url, status, body)

    return fetch, calls


def test_crawler_fails_closed_when_robots_is_unreadable() -> None:
    fetch, calls = _site({"https://x.test/robots.txt": (0, "")})
    report = crawl("https://x.test/", fetch=fetch, sleep=lambda s: None)
    assert (
        report.pages == []
        and "unreadable" in report.stopped_reason
        and calls == ["https://x.test/robots.txt"]
    )


def test_crawler_respects_disallow_stays_on_domain_and_rate_limits() -> None:
    article = (
        "<html><title>RSI 80-20 Strategy</title><h2>Entry rules</h2><p>Step 1 buy when ... "
        "stop loss below ... take profit ... exit ... sell rules entry</p></html>"
    )
    pages = {
        "https://x.test/robots.txt": (200, "User-agent: *\nDisallow: /private/\n"),
        "https://x.test/": (
            200,
            '<a href="/rsi-80-20/">a</a><a href="/private/p">p</a><a href="https://other.test/">o</a>',
        ),
        "https://x.test/rsi-80-20/": (200, article),
    }
    fetch, calls = _site(pages)
    sleeps: list[float] = []
    report = crawl(
        "https://x.test/", fetch=fetch, sleep=sleeps.append, min_delay_seconds=3.0
    )
    assert (
        "https://x.test/private/p" not in calls and "https://other.test/" not in calls
    )
    assert (
        report.disallowed_by_robots == ["https://x.test/private/p"]
        and report.skipped_off_domain == 1
    )
    assert sleeps and all(s >= 3.0 for s in sleeps)
    page = next(p for p in report.pages if p.url.endswith("rsi-80-20/"))
    assert page.provisional_class == "complete_strategy"
    assert match_candidates(report, {"TSG-11": "RSI 80-20"})["TSG-11"] == [
        "https://x.test/rsi-80-20/"
    ]


def test_page_classifier_separates_strategies_from_explainers() -> None:
    assert (
        classify_page("What is the RSI indicator", ["Formula"], "how it is calculated")[
            0
        ]
        == "indicator_explanation"
    )
    assert (
        classify_page("Join now", [], "sign up course membership subscribe")[0]
        == "marketing_content"
    )


def test_lse_diagnosis_detects_env_overriding_saved_key_without_revealing_it(
    tmp_path: Path,
) -> None:
    cfg = tmp_path / "config.json"
    cfg.write_text(json.dumps({"api_key": "lse_live_NEWKEY_saved_by_auth"}))
    d = diagnose(
        environ={"LSE_API_KEY": "lse_live_OLDKEY_exported"},
        config_path=cfg,
        network=False,
    )
    assert d.winning_source == "env:LSE_API_KEY" and d.sources_differ is True
    text = render(d)
    assert "OLDKEY" not in text and "NEWKEY" not in text
    assert any("environment wins" in c for c in d.conclusions)


def test_lse_probe_redacts_a_key_echoed_by_a_server(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import io
    import urllib.error

    key = "lse_live_SECRET123"

    def fake_urlopen(req: object, timeout: float) -> object:
        raise urllib.error.HTTPError("u", 410, "Gone", {"Deprecation": "true"}, io.BytesIO(f'{{"detail":"{key}"}}'.encode()))  # type: ignore[arg-type]

    monkeypatch.setattr("urllib.request.urlopen", fake_urlopen)
    out = probe("/vault/meta", key)
    assert (
        out["status"] == 410
        and key not in str(out)
        and "<redacted>" in str(out["body"])
    )


def test_example_config_loads_and_declares_costs_for_every_dataset() -> None:
    from aurum_core.strategy_lab.orchestration.config import load_config

    example = (
        Path(__file__).resolve().parents[3]
        / "docs"
        / "examples"
        / "strategy_lab_config.example.json"
    )
    cfg = load_config(example)
    assert cfg.datasets and all(d.cost.spread > 0 for d in cfg.datasets)
    assert cfg.n_controls >= 39 and cfg.budget.max_workers == 4
    assert all("UNVALIDATED" in d.cost.assumption_source for d in cfg.datasets)


def test_planned_entries_name_matchable_instruments() -> None:
    """P836: QUANT-02 ('NQ+ES') and QUANT-10 ('GC/XAUUSD') listed compound
    strings that normalise to no real symbol, so neither ever ran — silently.
    Every planned entry must name plain symbols (second legs come from the
    config's aux mapping)."""
    from aurum_core.strategy_lab.orchestration.loop import normalise_symbol
    from aurum_core.strategy_lab.orchestration.plans import PLANS

    for sid in PLANS:
        for inst in CATALOG_BY_ID[sid].required_instruments:
            assert "+" not in inst and " or " not in inst, (sid, inst)
            if "/" in inst:
                assert len(normalise_symbol(inst)) == 6, (sid, inst)  # a currency pair


def test_gold_shaped_dataset_runs_the_p836_priorities(tmp_path: Path) -> None:
    """Spot XAU/USD, L1, no volume (the shape of the MacBook export): the
    P836 priority families are eligible, volume families are BLOCKED rather
    than skipped, and NQ-only branches never run on gold."""
    from dataclasses import replace

    from aurum_core.strategy_lab.data.bars import load_csv
    from aurum_core.strategy_lab.data.manifest import write_manifest
    from aurum_core.strategy_lab.engine.orders import CostModel
    from aurum_core.strategy_lab.orchestration.config import DatasetEntry, LabConfig
    from aurum_core.strategy_lab.orchestration.loop import ResearchLoop
    from aurum_core.strategy_lab.synthetic import (
        SyntheticSpec,
        synthetic_bars,
        synthetic_manifest,
        write_csv,
    )

    bars = synthetic_bars(SyntheticSpec(days=5), instrument="XAU/USD")
    path = write_csv(bars, tmp_path / "x.csv")
    loaded = load_csv(
        path,
        instrument="XAU/USD",
        contract_type="spot",
        timeframe_seconds=300,
        volume_type="none",
        allow_missing_volume=True,
    )
    write_manifest(
        path,
        loaded,
        replace(
            synthetic_manifest(loaded, dataset_id="x", file=path.name),
            volume_type="none",
        ),
    )
    cost = CostModel(
        name="c", spread=0.3, slippage_per_side=0.05, commission_per_side=0.0
    )
    entry = DatasetEntry(
        file=path, instrument_key="XAUUSD|spot|x", aliases=("XAUUSD",), cost=cost
    )
    loop = ResearchLoop(
        LabConfig(state_dir=tmp_path / "s", datasets=(entry,), engineering_mode=True),
        log=lambda s: None,
    )
    loop.observe()
    eligible, blocked = set(), set()
    for _, plan, _, bd in loop.candidates():
        (blocked if isinstance(bd, dict) and bd.get("blocked") else eligible).add(
            plan.strategy_id
        )
    assert {
        "QUANT-03",  # momentum
        "QUANT-04",  # mean reversion
        "I5-D",  # session breakout
        "RASCHKE-A",  # previous-day levels / gold volatility expansion
        "LAB-MOMENTUM-PULLBACK",  # trend pullbacks
        "RECON-SILVER-BULLET",
        "RECON-FVG-CE",
        "RECON-SMC-CHOCH",  # deterministic ICT/SMC reconstructions
    } <= eligible
    assert {"FLOW-A", "FLOW-B", "LAB-VOLUME-BREAKOUT"} <= blocked  # no volume
    assert not {"P836-ORB", "RECON-NQ-ORB", "QUANT-11"} & (eligible | blocked)

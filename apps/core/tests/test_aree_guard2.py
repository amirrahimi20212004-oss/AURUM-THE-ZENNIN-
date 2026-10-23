"""ADR-0067 partition registry guard: an additional layer that only tightens."""

from __future__ import annotations

import itertools
import json
import sys
from datetime import date
from pathlib import Path

import pytest

sys.path.insert(
    0, str(Path(__file__).resolve().parents[1] / "scripts" / "research" / "aree")
)

import c3_guard  # type: ignore[import-not-found]
import guard2  # type: ignore[import-not-found]
import lse  # type: ignore[import-not-found]

MASK = c3_guard.REGISTRY_MASK
REG = json.loads(guard2.REGISTRY.read_text())
ALL_ALIASES = [a for aliases in REG["classes"].values() for a in aliases]
BOUNDS = [
    date(y, m, 1)
    for y in (
        1999,
        2005,
        2007,
        2008,
        2009,
        2012,
        2015,
        2016,
        2019,
        2020,
        2022,
        2023,
        2024,
        2026,
        2027,
    )
    for m in (1, 10)
]
PERIODS = [(a, b) for a, b in itertools.combinations(sorted(set(BOUNDS)), 2)]


def _eval(
    sym: str,
    s: date,
    e: date,
    purpose: str = "discovery",
    res: str = "intraday",
    tod: tuple[str, ...] = (MASK,),
) -> guard2.Decision:
    return guard2.evaluate(
        family="ANY",
        instrument=sym,
        start=s,
        end=e,
        purpose=purpose,
        resolution=res,
        tod_excluded=tod,
    )


def _old_denies(s: date, e: date) -> bool:
    try:
        lse.guard(s, e)
    except lse.ForbiddenPartitionError:
        return True
    return False


def test_every_previously_blocked_instrument_period_stays_blocked() -> None:
    """old_denied <= new_denied, over every alias, period, purpose, resolution."""
    checked = 0
    for sym, (s, e), purpose, res in itertools.product(
        ALL_ALIASES, PERIODS, guard2.PURPOSES, guard2.RESOLUTIONS
    ):
        if _old_denies(s, e):
            with pytest.raises(lse.ForbiddenPartitionError):
                _eval(sym, s, e, purpose, res)
            checked += 1
    assert checked > 10_000


def test_c3_reserve_stays_blocked_for_every_gold_proxy_and_purpose() -> None:
    for sym in REG["classes"]["GOLD"]:
        for purpose in guard2.PURPOSES:
            d = _eval(sym, date(2012, 1, 1), date(2013, 1, 1), purpose)
            assert not d.allow and any("C06 RESERVED" in r for r in d.reasons)
        with pytest.raises(lse.ForbiddenPartitionError):
            c3_guard.check_partition(date(2012, 1, 1), date(2013, 1, 1), "discovery")


@pytest.mark.parametrize(
    ("sym", "year", "evidence"),
    [
        ("SPY", 2010, "X05 S01"),
        ("QQQ", 2012, "X05 P808"),
        ("ES.F", 2018, "X06/X07"),
        ("NQ.F", 2018, "X09"),
        ("XAU/USD", 2018, "X06"),
        ("GC.F", 2018, "X06"),
        ("GLD", 2008, "P810 GLD ORB"),
        ("XAU/USD", 2008, "GLD proxy, P810"),
        ("EUR/USD", 2018, "X06"),
        ("SLV", 2010, "P810"),
        ("TLT", 2012, "P810/X07"),
        ("HYG", 2012, "P810"),
        ("GER40", 2019, "X06"),
    ],
)
def test_ledger_exposure_is_never_reported_unread(
    sym: str, year: int, evidence: str
) -> None:
    s, e = date(year, 1, 1), date(year + 1, 1, 1)
    d = _eval(sym, s, e, "discovery")
    assert d.allow and d.ceiling == "EXPLORATORY", evidence
    assert not _eval(sym, s, e, "confirmation").allow, evidence


@pytest.mark.parametrize(
    "sym",
    ["XAU/USD", "xau/usd", "XAUUSD", "xau-usd", "GC.F", "GCF", "MGC.F", "GLD", "IAU"],
)
def test_proxies_and_spellings_share_one_exposure(sym: str) -> None:
    ref = _eval("XAU/USD", date(2016, 1, 1), date(2020, 1, 1))
    d = _eval(sym, date(2016, 1, 1), date(2020, 1, 1))
    assert (d.allow, d.ceiling, d.instrument_class, d.cells) == (
        ref.allow,
        ref.ceiling,
        ref.instrument_class,
        ref.cells,
    )


@pytest.mark.parametrize(
    "sym", ["XAU/USD.v2", "XAUUSD_adj", "GOLD_SPOT", "FOO", "", "BTC/USD"]
)
def test_unknown_or_renamed_instruments_fail_closed(sym: str) -> None:
    with pytest.raises(guard2.UnknownInstrumentError):
        _eval(sym, date(2016, 1, 1), date(2017, 1, 1))


def test_a_new_strategy_id_cannot_reset_exposure() -> None:
    kw = {
        "instrument": "XAU/USD",
        "start": date(2018, 1, 1),
        "end": date(2019, 1, 1),
        "purpose": "confirmation",
        "resolution": "intraday",
        "tod_excluded": (MASK,),
    }
    outs = {guard2.evaluate(family=f, **kw) for f in ("C3", "C3-v2", "NEW_FAMILY", "")}
    assert len(outs) == 1 and not outs.pop().allow


def test_protected_fix_window_requires_an_explicit_exclusion() -> None:
    for sym in ("XAU/USD", "EUR/USD", "GBP/USD"):
        d = _eval(sym, date(2016, 1, 1), date(2017, 1, 1), tod=())
        assert not d.allow and any("PROTECTED" in r for r in d.reasons)
        assert _eval(sym, date(2016, 1, 1), date(2017, 1, 1)).allow
    # equity indices have no protected window
    assert _eval("ES.F", date(2016, 1, 1), date(2017, 1, 1), tod=()).allow


def test_daily_queries_inherit_intraday_exposure() -> None:
    d = _eval("SPY", date(2018, 1, 1), date(2019, 1, 1), res="daily", tod=())
    assert d.allow and d.ceiling == "EXPLORATORY" and {"C04", "C09"} <= set(d.cells)
    # gold and FX daily bars contain the protected fix window: always refused
    for sym in ("XAU/USD", "EUR/USD"):
        assert not _eval(sym, date(2018, 1, 1), date(2019, 1, 1), res="daily").allow


def test_registry_tamper_is_refused(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    f = tmp_path / "partition_registry.json"
    reg = json.loads(guard2.REGISTRY.read_text())
    reg["cells"] = [
        c for c in reg["cells"] if c["id"] != "C06"
    ]  # try to drop the reserve
    f.write_text(json.dumps(reg))
    monkeypatch.setattr(guard2, "REGISTRY", f)
    with pytest.raises(lse.ForbiddenPartitionError, match="registry changed"):
        _eval("XAU/USD", date(2016, 1, 1), date(2017, 1, 1))


def test_no_unlock_mechanism_exists() -> None:
    assert not any("unlock" in k.lower() for k in REG)
    assert not any(hasattr(guard2, n) for n in ("unlock", "grant", "override"))


def test_gold_reserve_is_also_marked_seen_through_gld() -> None:
    """RE-21: R02 was declared unread for XAU/USD, but GLD intraday 2008-2026
    (P804/P810 ORB) exposes the gold class. Even if R02 were ever unlocked,
    2009-2015 could not support a confirmatory claim during US hours."""
    d = _eval("XAU/USD", date(2010, 1, 1), date(2011, 1, 1))
    assert not d.allow and {"C05", "C06"} <= set(d.cells)


# ---------------------------------------------- compatibility with frozen work
def test_s03_declared_cells_are_discovery_compatible_and_capped() -> None:
    """S03 (frozen) reads ES.F, NQ.F 1m 2016-2022; its claim ceiling is EXPLORATORY."""
    for sym in ("ES.F", "NQ.F"):
        d = _eval(sym, date(2016, 1, 1), date(2023, 1, 1), tod=())
        assert d.allow and d.ceiling == "EXPLORATORY"
    for sym in ("SPY", "QQQ"):  # S03 supporting outcomes, 1m 2008-2022
        d = _eval(sym, date(2008, 1, 1), date(2023, 1, 1), tod=())
        assert d.allow and d.ceiling == "EXPLORATORY"
    for sym in ("SPY", "TLT"):  # S03 signal inputs, daily
        d = _eval(sym, date(2008, 1, 1), date(2023, 1, 1), res="daily", tod=())
        assert d.allow and d.ceiling == "EXPLORATORY"


def test_c3_partitions_are_compatible_and_capped() -> None:
    for s, e in (
        (date(2016, 1, 1), date(2020, 1, 1)),
        (date(2019, 1, 1), date(2023, 1, 1)),
    ):
        d = _eval("XAU/USD", s, e)
        assert d.allow and d.ceiling == "EXPLORATORY"
    assert not _eval(
        "XAU/USD", date(2016, 1, 1), date(2020, 1, 1), "confirmation"
    ).allow


def test_s01_and_s02_declared_reads_are_compatible_and_capped() -> None:
    """S01 (run) read SPY/QQQ 1m 2008-2022; S02 (frozen, not run) reads
    SPY/TLT/QQQ/GLD daily 2008-2022. Both claim EXPLORATORY at most."""
    for sym in ("SPY", "QQQ"):
        d = _eval(sym, date(2008, 1, 1), date(2023, 1, 1), tod=())
        assert d.allow and d.ceiling == "EXPLORATORY"
    for sym in ("SPY", "TLT", "QQQ"):
        d = _eval(sym, date(2008, 1, 1), date(2023, 1, 1), res="daily", tod=())
        assert d.allow and d.ceiling == "EXPLORATORY"
    # COMPATIBILITY FINDING: S02's GLD control leg (daily 2008-2022) is refused.
    # It overlaps the C3 reserve (C06) and the protected fix window, which a
    # daily bar cannot exclude. S02 is frozen, out of scope and not routed
    # through guard2, so nothing breaks; reviving it needs an owner decision.
    d = _eval("GLD", date(2008, 1, 1), date(2023, 1, 1), res="daily")
    assert not d.allow and {"C06", "C11"} <= set(d.cells)
    assert any("daily bar contains the window" in r for r in d.reasons)


def test_every_registry_cell_cites_ledger_rows_that_exist() -> None:
    ids = {
        r["id"]
        for r in json.loads(
            (guard2.REGISTRY.parent / "exposure_ledger.json").read_text()
        )["rows"]
    }
    for c in REG["cells"]:
        assert c["evidence"] and set(c["evidence"]) <= ids, c["id"]


def test_fx_2008_2015_unknown_exposure_is_treated_as_seen() -> None:
    """C12: unopened files are not independence (owner, 2026-10-23)."""
    for sym in ("EUR/USD", "USD/JPY", "GBP/USD"):
        d = _eval(sym, date(2010, 1, 1), date(2011, 1, 1))
        assert d.allow and d.ceiling == "EXPLORATORY" and "C12" in d.cells
        assert not _eval(sym, date(2010, 1, 1), date(2011, 1, 1), "confirmation").allow

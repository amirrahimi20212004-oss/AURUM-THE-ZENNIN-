"""AREE S03 v1.1: the frozen S03 v1 test with its daily inputs reduced to
the two series it reads (SPY, TLT). Owner Decision A, 2026-10-23.

    python3 s03_month_end_v1_1.py audit   # causality gate, signals only
    AREE_S03_V11_APPROVED=<amendment sha256> python3 s03_month_end_v1_1.py run

What v1.1 is, and is not:
* Every statistical function is v1's own object, imported from
  `s03_month_end` (unchanged): `audit`, `analyse`, `status`, the
  windows, the cost table, the instruments. Nothing is copied.
* The only scientific-input change: the daily total-return indices are
  built for SPY and TLT only (v1 also built QQQ and GLD, never read, and
  GLD daily is refused by guard2 C06/C11).
* Integrity additions (no effect on any statistic):
  - guard2 (ADR-0067) is checked for every series before it is read;
  - every input file is verified against a pinned manifest, and the run
    refuses if a file is missing (no network fetch can occur);
  - approval: `AREE_S03_V11_APPROVED` must equal the sha256 of the
    amendment `21-s03-v1-1-amendment.md`, which must itself record this
    file's sha256, the manifest sha256 and the v1 preregistration sha256.
* Results go to `s03_v1_1_results.json`. v1's files are untouched.
"""

from __future__ import annotations

import hashlib
import json
import os
import sys
from datetime import date
from pathlib import Path

import c3_guard
import guard2
import lse
import s02_data as D  # noqa: N812
import s02_month_end as m2
import s03_core as c3
import s03_month_end as v1
import s03_provenance as p3

EV = v1.EV
AMENDMENT = EV / "21-s03-v1-1-amendment.md"
MANIFEST = EV / "s03_v1_1_input_manifest.json"
MANIFEST_SHA = "8f19e56fd8a0400551b3c0fcec38c9cbe1430959d54d6acdbc99f4ce4750a71c"
DAILY = (m2.EQ, m2.BD)  # SPY, TLT: the only daily series S03 reads
INTRADAY = {
    "ES.F": range(2016, 2023),
    "NQ.F": range(2016, 2023),
    "SPY": range(2008, 2023),
    "QQQ": range(2008, 2023),
}


def input_files() -> list[Path]:
    root = Path(os.environ.get("AREE_CACHE", lse.DEFAULT_CACHE))
    out = [
        root / "1m" / f"{s}_1m_{y}.json" for s in ("ES.F", "NQ.F") for y in INTRADAY[s]
    ]
    out += [root / f"{s}_1m_{y}.json" for s in ("SPY", "QQQ") for y in INTRADAY[s]]
    out += [D.CACHE / f"{s}_1d_{D.FIRST.year}_{D.LAST.year}.json" for s in DAILY]
    out += [D.CACHE / f"{s}_dividends.json" for s in DAILY]
    return out


def manifest() -> dict[str, str]:
    return {f.name: hashlib.sha256(f.read_bytes()).hexdigest() for f in input_files()}


def verify_inputs() -> None:
    raw = MANIFEST.read_bytes()
    if hashlib.sha256(raw).hexdigest() != MANIFEST_SHA:
        sys.exit("input manifest changed")
    missing = [f.name for f in input_files() if not f.exists()]
    if missing:
        sys.exit(f"inputs missing (no fetch allowed): {missing[:5]}")
    if manifest() != json.loads(raw):
        sys.exit("input files differ from the pinned manifest")


def guard_reads() -> list[str]:
    """guard2 for every read (raises on refusal). Returns the decisions."""
    reads = [(s, "intraday", INTRADAY[s]) for s in INTRADAY]
    reads += [(s, "daily", range(D.FIRST.year, D.LAST.year + 1)) for s in DAILY]
    out = []
    for s, res, yrs in reads:
        d = guard2.check(
            family="S03",
            instrument=s,
            start=date(yrs.start, 1, 1),
            end=date(yrs.stop, 1, 1),
            purpose="discovery",
            resolution=res,
            tod_excluded=[c3_guard.REGISTRY_MASK],
        )
        out.append(f"{s} {res} {yrs.start}-{yrs.stop - 1}: {d.ceiling} {list(d.cells)}")
    return out


def approved() -> str:
    if hashlib.sha256(v1.PREREG.read_bytes()).hexdigest() != v1.PREREG_SHA:
        sys.exit("v1 preregistration changed")
    if not AMENDMENT.exists():
        sys.exit("no v1.1 amendment")
    sha = hashlib.sha256(AMENDMENT.read_bytes()).hexdigest()
    if os.environ.get("AREE_S03_V11_APPROVED") != sha:
        sys.exit("not approved: set AREE_S03_V11_APPROVED to the amendment sha256")
    text = AMENDMENT.read_text()
    me = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    for need in (me, MANIFEST_SHA, v1.PREREG_SHA):
        if need not in text:
            sys.exit(f"amendment does not record {need}")
    return sha


def load_daily() -> tuple[list[date], dict[str, list[float]]]:
    """m2.load() restricted to SPY and TLT; per series, the same code."""
    days = D.sessions(D.FIRST, D.LAST)
    tr: dict[str, list[float]] = {}
    for s in DAILY:
        close = {
            date.fromisoformat(str(r["ts"])[:10]): float(r["close"])  # type: ignore[arg-type]
            for r in D.candles_1d(s)
        }
        divs: dict[date, float] = {}
        for x in D.reference("dividends", s):
            dd = date.fromisoformat(str(x["effective_date"])[:10])
            divs[dd] = divs.get(dd, 0.0) + float(x["dividend_amount"])  # type: ignore[arg-type]
        tr[s] = m2.C.total_return_index(days, close, divs)
    return days, tr


def load() -> tuple[list[date], list[c3.Day], dict[str, list[float]], dict[str, dict[str, dict]]]:  # type: ignore[type-arg]
    cal, tr = load_daily()
    days = c3.calendar_days(cal)
    intr = {}
    for s in ("ES.F", "NQ.F"):
        intr[s] = p3.bars(v1.aree_data.fetch(s, "1m", INTRADAY[s], family_floor=2016))
    for s in ("SPY", "QQQ"):
        intr[s] = p3.bars(
            [r for y in INTRADAY[s] for r in lse.load(s, range(y, y + 1))]
        )
    return cal, days, tr, intr


def main() -> None:
    cmd = sys.argv[1:2]
    if cmd not in (["audit"], ["run"]):
        sys.exit(__doc__)
    sha = approved() if cmd == ["run"] else None
    guards = guard_reads()
    verify_inputs()
    if cmd == ["audit"]:
        cal, tr = load_daily()
        a = v1.audit(cal, c3.calendar_days(cal), tr)
        print(json.dumps({"audit": a, "guard2": guards}, indent=1))
        return
    cal, days, tr, intr = load()
    a = v1.audit(cal, days, tr)
    if a["violations"]:
        sys.exit(f"INVALID IMPLEMENTATION: {a}")
    res: dict[str, object] = {
        "version": "S03 v1.1",
        "causality_audit": a,
        "prereg_sha256": v1.PREREG_SHA,
        "amendment_sha256": sha,
        "input_manifest_sha256": MANIFEST_SHA,
        "guard2": guards,
    }
    res["primary_ES"] = v1.analyse(cal, days, tr, intr, v1.PRIMARY)
    res["primary_ES"]["status"] = v1.status(res["primary_ES"])  # type: ignore[index]
    res["secondary_NQ"] = v1.analyse(cal, days, tr, intr, v1.SECONDARY)
    res["supporting_SPY_2008_2022"] = v1.analyse(cal, days, tr, intr, "SPY")
    res["supporting_SPY_2008_2015"] = v1.analyse(
        cal, days, tr, intr, "SPY", range(2008, 2016)
    )
    (EV / "s03_v1_1_results.json").write_text(json.dumps(res, indent=1, default=str))
    print(json.dumps(res["primary_ES"]["status"], indent=1))  # type: ignore[index]


if __name__ == "__main__":
    main()

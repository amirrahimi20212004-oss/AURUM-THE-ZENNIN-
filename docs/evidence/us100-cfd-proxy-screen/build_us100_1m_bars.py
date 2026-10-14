"""US100.cash tick ingestion, integrity audit and 1-minute bar builder.

Streams the raw FTMO US100.cash bid/ask tick chunks (run
20261010T132047Z-002007) from a LOCAL directory outside the repository. It
never copies raw ticks into the repo, never uses the network, and needs no
credentials. Stdlib only (Parquet chunks need pyarrow if present). Python 3.9+.

    python3 build_us100_1m_bars.py inspect --raw-dir ~/path/to/run_dir
    python3 build_us100_1m_bars.py audit   --raw-dir ~/path/to/run_dir
    python3 build_us100_1m_bars.py bars    --raw-dir ~/path/to/run_dir --out ~/aurum-data/us100_1m.csv

``inspect`` prints file names, detected columns and manifest keys only
(no price values). ``audit`` performs PROXY_RESEARCH_PROTOCOL.md section 2
and writes DATA_AUDIT.md + data_audit.json next to this file.
"""

from __future__ import annotations

import argparse
import csv
import gzip
import hashlib
import json
import math
import re
import statistics
import sys
from dataclasses import dataclass, field
from datetime import date, datetime, timezone
from functools import lru_cache
from pathlib import Path
from typing import Any, Dict, Iterator, List, Optional, Sequence, Tuple
from zoneinfo import ZoneInfo

HERE = Path(__file__).resolve().parent


def _find_repo(start: Path) -> Optional[Path]:
    for p in (start, *start.parents):
        if (p / ".git").exists():
            return p
    return None


REPO = _find_repo(HERE)  # None when run from an unzipped copy outside any git checkout
PROTOCOL = HERE / "PROXY_RESEARCH_PROTOCOL.md"
RUN_ID = "20261010T132047Z-002007"
EXPECTED_ROWS = 10_229_203
EXPECTED_GAPS_OVER_60S = 50
EXPECTED_WEEKS = 11
NY = ZoneInfo("America/New_York")
UTC = timezone.utc
RTH_OPEN, RTH_END = 9 * 60 + 30, 16 * 60  # NY minutes; RTH bars 09:30..15:59

TIME_COLS = (
    "time_utc",
    "ts_utc",
    "tick_time_utc",
    "utc_time",
    "time_msc_utc",
    "timestamp_utc",
    "time_msc",
    "ts",
    "timestamp",
    "time",
    "datetime",
)
BID_COLS = ("bid",)
ASK_COLS = ("ask",)
FLAG_COLS = ("flags", "flag")
COUNT_KEYS = ("rows", "row_count", "n_rows", "tick_rows", "ticks", "count", "records", "n_ticks", "tick_count")
FILE_KEYS = ("file", "path", "filename", "file_name", "chunk", "chunk_file", "name")
TOTAL_KEYS = ("total_rows", "total_ticks", "rows_total", "total", "tick_rows_total")


class DataStop(Exception):
    """Integrity failure: analysis must not proceed."""


@dataclass
class Spec:
    chunks: List[Path]
    manifest: Optional[Path]
    manifest_counts: Dict[str, int]
    manifest_total: Optional[int]
    time_col: str
    bid_col: str
    ask_col: str
    flag_col: Optional[str]
    naive_is_utc: bool = False


# ---------------------------------------------------------------------------
# discovery
# ---------------------------------------------------------------------------


def _is_chunk(p: Path) -> bool:
    n = p.name.lower()
    if any(w in n for w in ("manifest", "audit", "summary", "reconcil", "report")):
        return False
    return n.endswith((".csv", ".csv.gz", ".parquet"))


def _open_text(p: Path):
    return (
        gzip.open(p, "rt", encoding="utf-8", newline="")
        if p.name.lower().endswith(".gz")
        else open(p, encoding="utf-8", newline="")
    )


def header_of(p: Path) -> List[str]:
    if p.name.lower().endswith(".parquet"):
        try:
            import pyarrow.parquet as pq  # type: ignore
        except ImportError as exc:  # pragma: no cover
            raise DataStop("Parquet chunks need pyarrow: pip install --user pyarrow") from exc
        return list(pq.ParquetFile(p).schema.names)
    with _open_text(p) as fh:
        return next(csv.reader(fh))


def _walk_manifest(obj: Any, counts: Dict[str, int], totals: List[int]) -> None:
    if isinstance(obj, dict):
        low = {k.lower(): k for k in obj}
        f = next((low[k] for k in FILE_KEYS if k in low and isinstance(obj[low[k]], str)), None)
        c = next((low[k] for k in COUNT_KEYS if k in low and isinstance(obj[low[k]], int)), None)
        if f and c:
            counts[Path(obj[f]).name] = int(obj[c])
        for k in TOTAL_KEYS:
            if k in low and isinstance(obj[low[k]], int):
                totals.append(int(obj[low[k]]))
        for v in obj.values():
            _walk_manifest(v, counts, totals)
    elif isinstance(obj, list):
        for v in obj:
            _walk_manifest(v, counts, totals)


def discover(
    raw_dir: Path,
    manifest: Optional[Path] = None,
    time_col: Optional[str] = None,
    bid_col: Optional[str] = None,
    ask_col: Optional[str] = None,
    naive_is_utc: bool = False,
) -> Spec:
    raw_dir = Path(raw_dir).expanduser().resolve()
    if not raw_dir.is_dir():
        raise DataStop(f"raw directory not found: {raw_dir}")
    chunks = sorted(p for p in raw_dir.rglob("*") if p.is_file() and _is_chunk(p))
    if not chunks:
        raise DataStop(f"no .csv/.csv.gz/.parquet chunk files under {raw_dir}")
    mans = [manifest] if manifest else sorted(p for p in raw_dir.rglob("*.json") if "manifest" in p.name.lower())
    counts: Dict[str, int] = {}
    totals: List[int] = []
    for m in mans:
        _walk_manifest(json.loads(Path(m).read_text(encoding="utf-8")), counts, totals)
    hdr = header_of(chunks[0])
    low = {h.strip().lower(): h for h in hdr}

    def pick(override: Optional[str], cands: Sequence[str], what: str, required: bool = True) -> Optional[str]:
        if override:
            if override not in hdr:
                raise DataStop(f"--{what}-col {override!r} not in header {hdr}")
            return override
        for c in cands:
            if c in low:
                return low[c]
        if required:
            raise DataStop(f"cannot detect the {what} column in header {hdr}; pass --{what}-col")
        return None

    spec = Spec(
        chunks,
        Path(mans[0]) if mans else None,
        counts,
        max(totals) if totals else None,
        pick(time_col, TIME_COLS, "time"),
        pick(bid_col, BID_COLS, "bid"),
        pick(ask_col, ASK_COLS, "ask"),
        pick(None, FLAG_COLS, "flag", required=False),
        naive_is_utc,
    )
    for c in chunks[1:]:
        if header_of(c) != hdr:
            raise DataStop(f"chunk {c.name} has a different header from {chunks[0].name}")
    return spec


# ---------------------------------------------------------------------------
# streaming
# ---------------------------------------------------------------------------


def parse_time_ms(raw: Any, naive_is_utc: bool) -> int:
    """UTC epoch milliseconds from epoch s/ms/us/ns or ISO-8601."""
    if isinstance(raw, (int, float)) and not isinstance(raw, bool):
        v = float(raw)
    else:
        s = str(raw).strip()
        if re.fullmatch(r"-?\d+(\.\d+)?", s):
            v = float(s)
        else:
            try:
                dt = datetime.fromisoformat(s.replace("Z", "+00:00").replace(" ", "T", 1))
            except ValueError as exc:
                raise DataStop(f"unparseable timestamp {s!r}") from exc
            if dt.tzinfo is None:
                if not naive_is_utc:
                    raise DataStop(
                        f"timestamp {s!r} has no timezone; pass --naive-is-utc only if the export documents UTC"
                    )
                dt = dt.replace(tzinfo=UTC)
            elif dt.utcoffset().total_seconds() != 0:
                raise DataStop(f"timestamp {s!r} is not UTC")
            return int(round(dt.timestamp() * 1000))
    if v > 1e17:
        return int(v // 1_000_000)
    if v > 1e14:
        return int(v // 1_000)
    if v > 1e11:
        return int(v)
    return int(round(v * 1000))


Tick = Tuple[int, float, float, str]  # (utc ms, bid, ask, full-row fingerprint)


def iter_chunk(p: Path, spec: Spec) -> Iterator[Tick]:
    if p.name.lower().endswith(".parquet"):
        import pyarrow.parquet as pq  # type: ignore

        pf = pq.ParquetFile(p)
        cols = pf.schema.names
        for batch in pf.iter_batches(batch_size=200_000):
            data = batch.to_pydict()
            for i in range(batch.num_rows):
                row = [data[c][i] for c in cols]
                yield (
                    parse_time_ms(data[spec.time_col][i], spec.naive_is_utc),
                    float(data[spec.bid_col][i]),
                    float(data[spec.ask_col][i]),
                    repr(row),
                )
        return
    with _open_text(p) as fh:
        reader = csv.reader(fh)
        hdr = next(reader)
        ti, bi, ai = hdr.index(spec.time_col), hdr.index(spec.bid_col), hdr.index(spec.ask_col)
        for row in reader:
            if not row:
                continue
            try:
                bid, ask = float(row[bi]), float(row[ai])
            except ValueError:
                bid = ask = float("nan")
            yield (parse_time_ms(row[ti], spec.naive_is_utc), bid, ask, "\x1f".join(row))


def ordered_chunks(spec: Spec) -> List[Path]:
    firsts = []
    for p in spec.chunks:
        it = iter_chunk(p, spec)
        first = next(it, None)
        firsts.append((first[0] if first else math.inf, p.name, p))
    return [p for _, _, p in sorted(firsts)]


def iter_ticks(spec: Spec) -> Iterator[Tuple[str, Tick]]:
    for p in ordered_chunks(spec):
        for t in iter_chunk(p, spec):
            yield p.name, t


def ny(ms: int) -> datetime:
    return datetime.fromtimestamp(ms / 1000, tz=UTC).astimezone(NY)


@lru_cache(maxsize=8192)
def _ny_minute_of(utc_minute: int) -> Tuple[date, int]:
    d = ny(utc_minute * 60_000)
    return d.date(), d.hour * 60 + d.minute


def ny_minute(ms: int) -> Tuple[date, int]:
    """NY (date, minute of day). Cached per UTC minute: NY offsets are whole minutes."""
    return _ny_minute_of(ms // 60_000)


def inside_repo(p: Path) -> bool:
    """True if ``p`` is inside the repository (or, outside a checkout, inside this script's folder)."""
    root = REPO or HERE
    p = Path(p).expanduser().resolve()
    return p == root or root in p.parents


# ---------------------------------------------------------------------------
# audit (protocol section 2)
# ---------------------------------------------------------------------------


@dataclass
class Audit:
    per_chunk: Dict[str, int] = field(default_factory=dict)
    total: int = 0
    out_of_order: int = 0
    invalid: int = 0
    crossed: int = 0
    locked: int = 0
    duplicates: int = 0
    gaps: List[Dict[str, Any]] = field(default_factory=list)
    first_ms: Optional[int] = None
    last_ms: Optional[int] = None
    sessions: Dict[str, Dict[int, int]] = field(default_factory=dict)  # date -> minute -> ticks (07:30-11:30 NY)
    weeks: Dict[str, int] = field(default_factory=dict)
    spreads_sample: List[float] = field(default_factory=list)


def run_audit(spec: Spec, max_rows: Optional[int] = None) -> Dict[str, Any]:
    a = Audit()
    prev_ms: Optional[int] = None
    same_ts: set = set()
    for name, (ms, bid, ask, fp) in iter_ticks(spec):
        a.per_chunk[name] = a.per_chunk.get(name, 0) + 1
        a.total += 1
        if prev_ms is not None:
            if ms < prev_ms:
                a.out_of_order += 1
            elif ms - prev_ms > 60_000:
                d0, d1 = ny(prev_ms), ny(ms)
                in_rth = any(RTH_OPEN <= x.hour * 60 + x.minute < RTH_END and x.weekday() < 5 for x in (d0, d1))
                a.gaps.append(
                    {
                        "from_utc": datetime.fromtimestamp(prev_ms / 1000, UTC).isoformat(),
                        "to_utc": datetime.fromtimestamp(ms / 1000, UTC).isoformat(),
                        "seconds": round((ms - prev_ms) / 1000, 1),
                        "touches_ny_cash_session": in_rth,
                    }
                )
        if prev_ms is None or ms != prev_ms:
            same_ts = set()
        h = hashlib.blake2b(fp.encode(), digest_size=8).digest()
        if h in same_ts:
            a.duplicates += 1
        same_ts.add(h)
        prev_ms = ms
        a.first_ms = ms if a.first_ms is None else a.first_ms
        a.last_ms = ms
        if not (math.isfinite(bid) and math.isfinite(ask)) or bid <= 0 or ask <= 0:
            a.invalid += 1
            continue
        if ask < bid:
            a.crossed += 1
        elif ask == bid:
            a.locked += 1
        d, m = ny_minute(ms)
        if d.weekday() < 5:
            iso = d.isocalendar()
            a.weeks[f"{iso[0]}-W{iso[1]:02d}"] = a.weeks.get(f"{iso[0]}-W{iso[1]:02d}", 0) + 1
            if 7 * 60 + 30 <= m < 11 * 60 + 30:
                day = a.sessions.setdefault(d.isoformat(), {})
                day[m] = day.get(m, 0) + 1
        if a.total % 997 == 0:
            a.spreads_sample.append(ask - bid)
        if max_rows and a.total >= max_rows:
            break
    return finish_audit(spec, a)


def clock_ratio(sessions: Dict[str, Dict[int, int]], start: int) -> Optional[float]:
    vals = []
    for day in sessions.values():
        pre = [day.get(m, 0) for m in range(start - 30, start)]
        post = [day.get(m, 0) for m in range(start, start + 5)]
        if sum(pre) > 0 and sum(post) > 0:
            vals.append((sum(post) / 5) / (sum(pre) / 30))
    return statistics.median(vals) if vals else None


def finish_audit(spec: Spec, a: Audit) -> Dict[str, Any]:
    problems: List[str] = []
    mism = []
    for name, n in sorted(a.per_chunk.items()):
        exp = spec.manifest_counts.get(name)
        if exp is not None and exp != n:
            mism.append({"chunk": name, "manifest": exp, "counted": n})
    unlisted = sorted(set(a.per_chunk) - set(spec.manifest_counts)) if spec.manifest_counts else sorted(a.per_chunk)
    if not spec.manifest_counts:
        problems.append("no per-chunk counts found in any manifest; chunk recount could not be compared")
    if mism:
        problems.append(f"{len(mism)} chunk(s) differ from the manifest")
    if a.total != EXPECTED_ROWS:
        problems.append(f"total rows {a.total:,} != expected {EXPECTED_ROWS:,}")
    if spec.manifest_total is not None and spec.manifest_total != a.total:
        problems.append(f"manifest total {spec.manifest_total:,} != counted {a.total:,}")
    for k, label in (
        ("out_of_order", "out-of-order rows"),
        ("invalid", "invalid quotes"),
        ("crossed", "rows with ask < bid"),
        ("duplicates", "exact duplicate rows"),
    ):
        if getattr(a, k):
            problems.append(f"{getattr(a, k):,} {label}")
    r = {s: clock_ratio(a.sessions, s) for s in (RTH_OPEN - 60, RTH_OPEN, RTH_OPEN + 60)}
    at = r[RTH_OPEN]
    clock_ok = at is not None and at >= 1.3 and all(v is None or v < at for k, v in r.items() if k != RTH_OPEN)
    if not clock_ok:
        problems.append(f"clock check failed: median tick-rate ratio {r} (09:30 NY must dominate 08:30/10:30)")
    notes = []
    if len(a.gaps) != EXPECTED_GAPS_OVER_60S:
        notes.append(
            f"{len(a.gaps)} gaps over 60 s counted vs {EXPECTED_GAPS_OVER_60S} previously recorded (gap rule of the earlier count is undocumented)"
        )
    if len(a.weeks) != EXPECTED_WEEKS:
        notes.append(f"{len(a.weeks)} ISO weeks with weekday ticks vs {EXPECTED_WEEKS} expected")
    sp = sorted(a.spreads_sample)
    return {
        "run_id": RUN_ID,
        "manifest": str(spec.manifest.name) if spec.manifest else None,
        "columns": {"time": spec.time_col, "bid": spec.bid_col, "ask": spec.ask_col, "flags": spec.flag_col},
        "chunks": len(a.per_chunk),
        "total_rows": a.total,
        "expected_rows": EXPECTED_ROWS,
        "manifest_mismatches": mism,
        "chunks_without_manifest_count": unlisted,
        "out_of_order": a.out_of_order,
        "invalid_quotes": a.invalid,
        "ask_below_bid": a.crossed,
        "bid_equals_ask": a.locked,
        "exact_duplicates": a.duplicates,
        "gaps_over_60s": len(a.gaps),
        "gaps_in_ny_cash_session": sum(g["touches_ny_cash_session"] for g in a.gaps),
        "gaps": a.gaps,
        "first_utc": datetime.fromtimestamp(a.first_ms / 1000, UTC).isoformat() if a.first_ms else None,
        "last_utc": datetime.fromtimestamp(a.last_ms / 1000, UTC).isoformat() if a.last_ms else None,
        "sample_weeks": a.weeks,
        "clock_ratios": {f"{k // 60:02d}:{k % 60:02d}": (round(v, 2) if v else None) for k, v in r.items()},
        "spread_sample_quantiles": ({q: sp[int(q * (len(sp) - 1))] for q in (0.05, 0.5, 0.95)} if sp else {}),
        "problems": problems,
        "notes": notes,
        "passed": not problems,
    }


def write_audit_md(res: Dict[str, Any], path: Path) -> None:
    L = [
        "# US100.cash CFD proxy: data audit",
        "",
        f"Generated by `build_us100_1m_bars.py audit` for run `{res['run_id']}`. CFD quote data, not futures.",
        "",
        f"**Result: {'PASSED' if res['passed'] else 'FAILED, analysis stopped'}**",
        "",
    ]
    for p in res["problems"]:
        L.append(f"- PROBLEM: {p}")
    for n in res["notes"]:
        L.append(f"- NOTE: {n}")
    L += ["", "| check | value |", "|---|---|"]
    for k in (
        "chunks",
        "total_rows",
        "expected_rows",
        "out_of_order",
        "invalid_quotes",
        "ask_below_bid",
        "bid_equals_ask",
        "exact_duplicates",
        "gaps_over_60s",
        "gaps_in_ny_cash_session",
        "first_utc",
        "last_utc",
    ):
        L.append(f"| {k} | {res[k]} |")
    L += [
        "",
        f"Columns used: `{res['columns']}`. Manifest: `{res['manifest']}`.",
        "",
        f"Clock check (median ticks/min in the 5 minutes after vs the 30 before, NY time): `{res['clock_ratios']}`.",
        "",
        "## Sample weeks (weekday ticks per ISO week, NY dates)",
        "",
        "| week | ticks |",
        "|---|---|",
    ]
    L += [f"| {w} | {n:,} |" for w, n in sorted(res["sample_weeks"].items())]
    L += [
        "",
        "## Gaps over 60 seconds",
        "",
        "| from (UTC) | to (UTC) | seconds | touches NY cash session |",
        "|---|---|---|---|",
    ]
    L += [f"| {g['from_utc']} | {g['to_utc']} | {g['seconds']} | {g['touches_ny_cash_session']} |" for g in res["gaps"]]
    L += [
        "",
        "**How gaps affect the test:**",
        "- Gaps are kept, never filled.",
        "- A cash-session minute without ticks counts toward the 5-missing-minute eligibility limit.",
        "- An open trade crossing a gap exits at the first executable quote after it, which may be worse than its stop, and the trade is flagged.",
        "- Results are reported with and without gap-adjacent trades.",
        "",
        f"Spread sample quantiles (every 997th row): `{res['spread_sample_quantiles']}`.",
    ]
    if res["manifest_mismatches"]:
        L += ["", "## Manifest mismatches", "", "```", json.dumps(res["manifest_mismatches"], indent=1), "```"]
    path.write_text("\n".join(L) + "\n", encoding="utf-8")


# ---------------------------------------------------------------------------
# 1-minute bars (bid and ask OHLC built from ticks)
# ---------------------------------------------------------------------------


@dataclass
class Bar:
    m: int  # NY minute of day
    bo: float
    bh: float
    bl: float
    bc: float
    ao: float
    ah: float
    al: float
    ac: float
    n: int
    i0: int  # index of first tick of this minute in the session tick list
    i1: int  # one past the last


def build_bars(ticks: Sequence[Tuple[int, float, float]], minutes: Sequence[int]) -> List[Bar]:
    """ticks: (utc ms, bid, ask) in order; minutes: NY minute of each tick."""
    bars: List[Bar] = []
    cur = None
    for i, ((_, b, a), m) in enumerate(zip(ticks, minutes)):
        if cur is None or m != cur.m:
            if cur is not None:
                cur.i1 = i
                bars.append(cur)
            cur = Bar(m, b, b, b, b, a, a, a, a, 0, i, i + 1)
        cur.bh, cur.bl, cur.bc = max(cur.bh, b), min(cur.bl, b), b
        cur.ah, cur.al, cur.ac = max(cur.ah, a), min(cur.al, a), a
        cur.n += 1
    if cur is not None:
        cur.i1 = len(ticks)
        bars.append(cur)
    return bars


def write_bars_csv(spec: Spec, out: Path) -> int:
    rows = 0
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(
            [
                "minute_start_utc",
                "ny_date",
                "ny_minute",
                "bid_o",
                "bid_h",
                "bid_l",
                "bid_c",
                "ask_o",
                "ask_h",
                "ask_l",
                "ask_c",
                "ticks",
            ]
        )
        cur_key = None
        buf: List[Tuple[int, float, float]] = []

        def flush() -> None:
            nonlocal rows
            if not buf:
                return
            b = build_bars(buf, [cur_key[1]] * len(buf))[0]
            start = datetime.fromtimestamp(buf[0][0] // 60000 * 60, UTC).isoformat()
            w.writerow([start, cur_key[0].isoformat(), b.m, b.bo, b.bh, b.bl, b.bc, b.ao, b.ah, b.al, b.ac, b.n])
            rows += 1

        for _, (ms, bid, ask, _) in iter_ticks(spec):
            key = ny_minute(ms)
            if key != cur_key:
                flush()
                buf, cur_key = [], key
            buf.append((ms, bid, ask))
        flush()
    return rows


def protocol_sha() -> str:
    return hashlib.sha256(PROTOCOL.read_bytes()).hexdigest()


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("command", choices=["inspect", "audit", "bars"])
    ap.add_argument("--raw-dir", type=Path, required=True)
    ap.add_argument("--manifest", type=Path)
    ap.add_argument("--time-col")
    ap.add_argument("--bid-col")
    ap.add_argument("--ask-col")
    ap.add_argument("--naive-is-utc", action="store_true")
    ap.add_argument("--out", type=Path)
    a = ap.parse_args(argv)
    try:
        spec = discover(a.raw_dir, a.manifest, a.time_col, a.bid_col, a.ask_col, a.naive_is_utc)
        if a.command == "inspect":
            print(
                json.dumps(
                    {
                        "chunks": [p.name for p in spec.chunks],
                        "manifest": str(spec.manifest) if spec.manifest else None,
                        "manifest_chunk_counts_found": len(spec.manifest_counts),
                        "manifest_total": spec.manifest_total,
                        "header": header_of(spec.chunks[0]),
                        "columns": {
                            "time": spec.time_col,
                            "bid": spec.bid_col,
                            "ask": spec.ask_col,
                            "flags": spec.flag_col,
                        },
                    },
                    indent=1,
                )
            )
            return 0
        if a.command == "audit":
            res = run_audit(spec)
            (HERE / "data_audit.json").write_text(json.dumps(res, indent=1))
            write_audit_md(res, HERE / "DATA_AUDIT.md")
            print(json.dumps({k: res[k] for k in ("total_rows", "passed", "problems", "notes")}, indent=1))
            return 0 if res["passed"] else 4
        out = a.out or Path("~/aurum-data/us100_proxy/us100_1m_bars.csv").expanduser()
        if inside_repo(out):
            raise DataStop("bars are derived market data; write them outside the repository")
        print(f"wrote {write_bars_csv(spec, out):,} bars to {out}")
        return 0
    except DataStop as exc:
        print(f"STOPPED: {exc}", file=sys.stderr)
        return 3


if __name__ == "__main__":
    sys.exit(main())

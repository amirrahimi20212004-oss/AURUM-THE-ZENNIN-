"""MNQ session fair-price reversion backtest (implements RESEARCH_PROTOCOL.md v1.0).

Research only: no network access, no credentials, no orders. Stdlib only, Python 3.9+.

Pipeline
--------
1. ``audit``  - load the data manifest and bar/definition CSVs exactly as
   documented in DATA_NEEDED.md, and REJECT anything that is not genuine
   contract-level CME MNQ/NQ 1-minute data: synthetic series, CFD or quote
   feeds, cash-index symbols, missing/zero volume, off-tick prices,
   duplicate or out-of-order rows, non-UTC or non-minute timestamps, and
   clocks that do not match America/New_York.
2. ``run``    - build sessions, then run the frozen baseline B0 and the 14
   predeclared variants (each labelled separately) at four cost levels on
   TRAIN and VALIDATION; write ``selection.json`` (protocol section 5).
3. ``run --unlock-holdout`` - only after ``selection.json`` exists, evaluate
   the HOLDOUT once and compute the protocol section 9 verdict for B0.

Without genuine CME data this program produces no performance output.
``--toy-plumbing-test`` exists only for automated code tests: it accepts a
``toy-fixture`` manifest, refuses to write inside this evidence directory,
and stamps every output "TOY DATA - NOT A PERFORMANCE RESULT".

Usage
-----
    python3 backtest_mnq_session_strategy.py audit --manifest /path/data_manifest.json
    python3 backtest_mnq_session_strategy.py run   --manifest /path/data_manifest.json
    python3 backtest_mnq_session_strategy.py run   --manifest ... --unlock-holdout

Manifest (JSON), all fields required::

    {"source": "databento:GLBX.MDP3",          # see GENUINE_SOURCES
     "venue": "CME Globex", "schema": "ohlcv-1m",
     "price_format": "decimal" | "fixed_1e9",
     "license_note": "...", "obtained_on": "YYYY-MM-DD",
     "bars": [{"path": "...csv", "sha256": "..."}],
     "definitions": {"path": "...csv", "sha256": "..."}}

Bars CSV columns: ts_event, symbol, open, high, low, close, volume
(extra Databento columns such as rtype, publisher_id, instrument_id are
ignored). Definitions CSV: symbol plus last_trade_date (YYYY-MM-DD) or
expiration (UTC timestamp).
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import random
import re
import statistics
import sys
from dataclasses import dataclass, field, replace
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple
from zoneinfo import ZoneInfo

HERE = Path(__file__).resolve().parent
PROTOCOL = HERE / "RESEARCH_PROTOCOL.md"
# Frozen protocol v1.0. If this check fails the protocol was edited in place;
# changes must be dated experiments in its amendment log and a code update.
PROTOCOL_SHA256 = "325dfd42a738d29a2dbf7e8f7ce8d2f4a315caa28682dfb79b3db97afc678b3b"

NY = ZoneInfo("America/New_York")
UTC = timezone.utc
TICK = 0.25
USD_PER_POINT = (
    2.0  # MNQ; NQ prices are converted at MNQ's $2/point (protocol section 2)
)
GENUINE_SOURCES = ("databento:GLBX.MDP3", "cme:datamine", "broker-export:CME-Globex")
TOY_SOURCE = "toy-fixture"
CONTRACT_RE = re.compile(r"^(MNQ|NQ)([FGHJKMNQUVXZ])(\d{1,2})$")
# Genuine CME calendar spreads (e.g. MNQZ4-MNQH5) arrive with product-level
# exports; they are skipped and counted, never traded.
SPREAD_RE = re.compile(r"^(MNQ|NQ)[FGHJKMNQUVXZ]\d{1,2}-(MNQ|NQ)[FGHJKMNQUVXZ]\d{1,2}$")
SKIPPED: Dict[str, int] = {}
QUARTERLY = "HMUZ"
MONTH_CODE = {c: i + 1 for i, c in enumerate("FGHJKMNQUVXZ")}
MNQ_LAUNCH = date(2019, 5, 6)
TOY_BANNER = "TOY DATA - CODE TEST ONLY - NOT A PERFORMANCE RESULT"

# Session minutes (America/New_York wall clock, minutes after midnight).
RTH_OPEN, RTH_LAST = (
    9 * 60 + 30,
    15 * 60 + 59,
)  # bars 09:30 .. 15:59 (labelled by start)
OR_LAST = 9 * 60 + 44
SIGNAL_FIRST, SIGNAL_LAST = 9 * 60 + 45, 15 * 60 + 29
ENTRY_LAST = 15 * 60 + 30
FLAT = 15 * 60 + 55
NEWS_BLOCKS = ((9 * 60 + 58, 10 * 60 + 5), (13 * 60 + 58, 14 * 60 + 35))
MAX_MISSING_RTH = 5
RTH_BARS = RTH_LAST - RTH_OPEN + 1  # 390

PERIODS = {
    "early_check": (date(2015, 1, 1), date(2019, 5, 31)),
    "train": (date(2019, 6, 1), date(2022, 12, 31)),
    "validation": (date(2023, 1, 1), date(2024, 6, 30)),
    "holdout": (date(2024, 7, 1), date(2100, 1, 1)),
}
HOLDOUT_MIN_END = date(2026, 6, 30)


class DataRejected(Exception):
    """Input is not acceptable genuine CME MNQ/NQ 1-minute data."""


# ---------------------------------------------------------------------------
# Protocol configuration (section 5) and costs (section 6)
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class Config:
    label: str
    fp: str = "A"  # A open, B opening-range midpoint, C RTH VWAP
    k: float = 0.15
    s: float = 0.08
    r: float = 1.0
    n: int = 5
    max_trades: int = 3
    cooldown: int = 5
    news: str = "NONE"  # NONE | PROXY
    family: str = "H1"  # H1 reversion | H2 continuation
    roll: str = "calendar"  # calendar | volume
    note: str = ""


B0 = Config("B0", note="frozen baseline")
VARIANTS: Tuple[Config, ...] = (
    B0,
    replace(B0, label="V01", fp="B", note="FP-B opening-range midpoint"),
    replace(B0, label="V02", fp="C", note="FP-C RTH VWAP"),
    replace(B0, label="V03", k=0.10, note="k=0.10"),
    replace(B0, label="V04", k=0.25, note="k=0.25"),
    replace(B0, label="V05", s=0.05, note="s=0.05"),
    replace(B0, label="V06", s=0.12, note="s=0.12"),
    replace(B0, label="V07", r=1.5, note="r=1.5 (video ratio, tested not assumed)"),
    replace(B0, label="V08", r=2.0, note="r=2.0"),
    replace(B0, label="V09", max_trades=1, note="M=1 low frequency"),
    replace(B0, label="V10", max_trades=10, note="M=10 high frequency"),
    replace(
        B0,
        label="V11",
        news="PROXY",
        note="unknown news filter (time-of-day proxy; no event calendar)",
    ),
    replace(B0, label="V12", family="H2", note="H2 continuation (separate hypothesis)"),
    replace(B0, label="V13", roll="volume", note="volume-based roll"),
    replace(B0, label="V14", max_trades=10, cooldown=2, note="M=10, cooldown 2 bars"),
)


@dataclass(frozen=True)
class Cost:
    label: str
    commission_side: float  # USD per contract per side, all-in
    entry_slip_ticks: int
    stop_slip_ticks: int  # stop, time and news exits


COSTS: Tuple[Cost, ...] = (
    Cost("base", 1.00, 1, 1),
    Cost("S1", 1.25, 1, 2),
    Cost("S2", 1.50, 2, 2),
    Cost("S3", 1.50, 2, 4),
)


def check_protocol_frozen() -> str:
    digest = hashlib.sha256(PROTOCOL.read_bytes()).hexdigest()
    if digest != PROTOCOL_SHA256:
        raise SystemExit(
            f"RESEARCH_PROTOCOL.md sha256 {digest} != frozen {PROTOCOL_SHA256}. "
            "The frozen protocol must not be edited in place."
        )
    return digest


# ---------------------------------------------------------------------------
# Ingestion and validation
# ---------------------------------------------------------------------------


@dataclass
class Bar:
    m: int  # minute of day, America/New_York
    o: float
    h: float
    l: float
    c: float
    v: int
    ts: datetime  # UTC


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def parse_ts_utc(raw: str) -> datetime:
    """UTC instant from ISO-8601 with Z/+00:00, or integer ns since epoch."""
    raw = raw.strip()
    if re.fullmatch(r"\d{15,20}", raw):
        ns = int(raw)
        dt = datetime.fromtimestamp(ns // 1_000_000_000, tz=UTC)
        if ns % 1_000_000_000:
            raise DataRejected(f"timestamp {raw} is not on a whole minute")
    else:
        try:
            dt = datetime.fromisoformat(raw.replace("Z", "+00:00"))
        except ValueError as exc:
            raise DataRejected(f"unparseable timestamp {raw!r}") from exc
        if dt.tzinfo is None:
            raise DataRejected(f"timestamp {raw!r} has no timezone; UTC required")
        if dt.utcoffset() != timedelta(0):
            raise DataRejected(f"timestamp {raw!r} is not UTC")
    if dt.second or dt.microsecond:
        raise DataRejected(f"timestamp {raw!r} is not on a whole minute")
    return dt.astimezone(UTC)


def parse_price(raw: str, fmt: str) -> float:
    v = float(int(raw)) / 1e9 if fmt == "fixed_1e9" else float(raw)
    if not math.isfinite(v) or v <= 0:
        raise DataRejected(f"invalid price {raw!r}")
    return v


def on_tick(p: float) -> bool:
    return abs(p / TICK - round(p / TICK)) < 1e-6


REQUIRED_COLS = ("ts_event", "symbol", "open", "high", "low", "close", "volume")
QUOTE_COLS = (
    "bid",
    "ask",
    "bid_open",
    "ask_open",
    "bid_close",
    "ask_close",
    "spread",
    "tick_volume",
)


def load_bars(path: Path, price_format: str) -> Dict[str, List[Bar]]:
    """Read one bars CSV into {contract symbol: [Bar...]} with strict checks."""
    out: Dict[str, List[Bar]] = {}
    last_ts: Dict[str, datetime] = {}
    with open(path, newline="", encoding="utf-8") as fh:
        reader = csv.DictReader(fh)
        cols = [c.strip() for c in (reader.fieldnames or [])]
        missing = [c for c in REQUIRED_COLS if c not in cols]
        if missing:
            raise DataRejected(f"{path.name}: missing required columns {missing}")
        quote = [c for c in cols if c.lower() in QUOTE_COLS]
        if quote:
            raise DataRejected(
                f"{path.name}: quote/CFD-style columns present {quote}; CME trade bars required"
            )
        for lineno, row in enumerate(reader, start=2):
            sym = row["symbol"].strip()
            if SPREAD_RE.match(sym):
                SKIPPED["calendar_spread_rows"] = (
                    SKIPPED.get("calendar_spread_rows", 0) + 1
                )
                continue
            if not CONTRACT_RE.match(sym):
                raise DataRejected(
                    f"{path.name}:{lineno}: symbol {sym!r} is not an MNQ/NQ contract code "
                    "(cash-index, CFD and continuous tickers are rejected)"
                )
            if CONTRACT_RE.match(sym).group(2) not in QUARTERLY:
                raise DataRejected(
                    f"{path.name}:{lineno}: {sym} is not a quarterly contract"
                )
            ts = parse_ts_utc(row["ts_event"])
            o, h, lo, c = (
                parse_price(row[k], price_format)
                for k in ("open", "high", "low", "close")
            )
            if not (lo <= min(o, c) and max(o, c) <= h):
                raise DataRejected(f"{path.name}:{lineno}: inconsistent OHLC")
            if not all(on_tick(p) for p in (o, h, lo, c)):
                raise DataRejected(
                    f"{path.name}:{lineno}: price off the 0.25 tick grid"
                )
            try:
                vol = int(row["volume"])
            except ValueError as exc:
                raise DataRejected(
                    f"{path.name}:{lineno}: volume not an integer"
                ) from exc
            if vol < 0:
                raise DataRejected(f"{path.name}:{lineno}: negative volume")
            prev = last_ts.get(sym)
            if prev is not None:
                if ts == prev:
                    raise DataRejected(
                        f"{path.name}:{lineno}: duplicate bar {sym} {ts.isoformat()}"
                    )
                if ts < prev:
                    raise DataRejected(
                        f"{path.name}:{lineno}: out-of-order bar {sym} {ts.isoformat()}"
                    )
            last_ts[sym] = ts
            et = ts.astimezone(NY)
            out.setdefault(sym, []).append(
                Bar(et.hour * 60 + et.minute, o, h, lo, c, vol, ts)
            )
    if not out:
        raise DataRejected(f"{path.name}: no rows")
    return out


def load_definitions(path: Path) -> Dict[str, date]:
    """symbol -> last trading date."""
    out: Dict[str, date] = {}
    with open(path, newline="", encoding="utf-8") as fh:
        reader = csv.DictReader(fh)
        cols = reader.fieldnames or []
        if "symbol" not in cols or not ({"last_trade_date", "expiration"} & set(cols)):
            raise DataRejected(
                "definitions CSV needs symbol and last_trade_date or expiration"
            )
        for row in reader:
            sym = row["symbol"].strip()
            if not CONTRACT_RE.match(sym):
                continue
            if row.get("last_trade_date"):
                out[sym] = date.fromisoformat(row["last_trade_date"].strip())
            else:
                out[sym] = parse_ts_utc(row["expiration"]).astimezone(NY).date()
    return out


def third_friday(year: int, month: int) -> date:
    d = date(year, month, 15)
    return d + timedelta(days=(4 - d.weekday()) % 7)


def contract_last_trade(sym: str, defs: Dict[str, date], ref_year: int) -> date:
    if sym in defs:
        return defs[sym]
    _, mcode, ydig = CONTRACT_RE.match(sym).groups()
    year = ref_year - ref_year % 10 ** len(ydig) + int(ydig)
    if year < ref_year - 1:
        year += 10 ** len(ydig)
    return third_friday(year, MONTH_CODE[mcode])


def check_not_synthetic(sym: str, bars: Sequence[Bar]) -> None:
    """Heuristics that catch generated series (they never prove genuineness)."""
    if len(bars) < 50:
        return
    vols = [b.v for b in bars]
    if all(v == 0 for v in vols):
        raise DataRejected(
            f"{sym}: volume is always zero (quote/CFD feed, not exchange trades)"
        )
    if len(set(vols)) == 1:
        raise DataRejected(f"{sym}: volume is constant (synthetic)")
    diffs = [round(b.c - a.c, 6) for a, b in zip(bars, bars[1:]) if b.m == a.m + 1]
    nz = [d for d in diffs if d != 0]
    if len(nz) >= 50:
        mode_share = max(nz.count(x) for x in set(nz)) / len(nz)
        if mode_share > 0.9 and len(set(nz)) <= 2:
            raise DataRejected(
                f"{sym}: {mode_share:.0%} of 1-minute changes are identical (synthetic)"
            )


@dataclass
class DataSet:
    manifest: Dict[str, Any]
    bars: Dict[str, Dict[date, List[Bar]]]  # symbol -> ET date -> bars (all hours)
    defs: Dict[str, date]
    toy: bool
    audit: Dict[str, Any] = field(default_factory=dict)


def clock_check(by_sym: Dict[str, Dict[date, List[Bar]]]) -> Dict[str, Any]:
    """Verify the America/New_York clock: the RTH-open volume spike must sit
    at 09:30 (not 08:30/10:30), and the 17:00-18:00 ET halt must be empty.
    A data feed stamped in the wrong zone, or one hour off around DST,
    fails one of these."""

    def ratio(day: List[Bar], start: int) -> Optional[float]:
        pre = [b.v for b in day if start - 30 <= b.m < start]
        post = [b.v for b in day if start <= b.m < start + 5]
        if len(pre) < 20 or len(post) < 3 or sum(pre) == 0:
            return None
        return (sum(post) / len(post)) / (sum(pre) / len(pre))

    per_year: Dict[int, Dict[int, List[float]]] = {}
    halt_days = days = 0
    for days_map in by_sym.values():
        for d, day in days_map.items():
            if d.weekday() >= 5 or not any(b.m == RTH_OPEN for b in day):
                continue
            days += 1
            if any(17 * 60 <= b.m < 18 * 60 for b in day) and d.weekday() < 4:
                halt_days += 1
            for start in (RTH_OPEN - 60, RTH_OPEN, RTH_OPEN + 60):
                rv = ratio(day, start)
                if rv is not None:
                    per_year.setdefault(d.year, {}).setdefault(start, []).append(rv)
    result: Dict[str, Any] = {
        "days": days,
        "halt_violation_days": halt_days,
        "years": {},
    }
    problems = []
    for year, rs in sorted(per_year.items()):
        med = {k: statistics.median(v) for k, v in rs.items() if v}
        result["years"][year] = {
            f"{k // 60:02d}:{k % 60:02d}": round(v, 2) for k, v in med.items()
        }
        at, before, after = (
            med.get(RTH_OPEN),
            med.get(RTH_OPEN - 60),
            med.get(RTH_OPEN + 60),
        )
        if (
            at is None
            or at < 1.5
            or (before is not None and before >= at)
            or (after is not None and after >= at)
        ):
            problems.append(
                f"{year}: RTH-open volume spike not at 09:30 ET {result['years'][year]}"
            )
    if days and halt_days / days > 0.05:
        problems.append(
            f"{halt_days}/{days} days have bars inside the 17:00-18:00 ET halt"
        )
    result["problems"] = problems
    if problems:
        raise DataRejected(
            "clock check failed (wrong timezone or DST handling): "
            + "; ".join(problems)
        )
    return result


def load_dataset(manifest_path: Path, allow_toy: bool = False) -> DataSet:
    SKIPPED.clear()
    man = json.loads(Path(manifest_path).read_text(encoding="utf-8"))
    for k in (
        "source",
        "venue",
        "schema",
        "price_format",
        "license_note",
        "obtained_on",
        "bars",
        "definitions",
    ):
        if k not in man or man[k] in ("", None, []):
            raise DataRejected(f"manifest missing {k!r}")
    toy = man["source"] == TOY_SOURCE
    if toy and not allow_toy:
        raise DataRejected(
            "toy-fixture data is for code tests only (use --toy-plumbing-test)"
        )
    if not toy and man["source"] not in GENUINE_SOURCES:
        raise DataRejected(
            f"source {man['source']!r} is not an accepted CME futures source {GENUINE_SOURCES}; "
            "synthetic, CFD, cash-index and quote feeds are rejected"
        )
    if man["venue"] != "CME Globex" or man["schema"] != "ohlcv-1m":
        raise DataRejected("venue must be 'CME Globex' and schema 'ohlcv-1m'")
    if man["price_format"] not in ("decimal", "fixed_1e9"):
        raise DataRejected("price_format must be 'decimal' or 'fixed_1e9'")
    base = Path(manifest_path).resolve().parent
    by_sym: Dict[str, List[Bar]] = {}
    for f in man["bars"]:
        p = (base / f["path"]).resolve()
        if sha256_file(p) != f["sha256"]:
            raise DataRejected(f"sha256 mismatch for {p.name}")
        for sym, bars in load_bars(p, man["price_format"]).items():
            if sym in by_sym:
                raise DataRejected(f"{sym} appears in more than one file")
            by_sym[sym] = bars
    dp = (base / man["definitions"]["path"]).resolve()
    if sha256_file(dp) != man["definitions"]["sha256"]:
        raise DataRejected("sha256 mismatch for definitions file")
    defs = load_definitions(dp)
    for sym, bars in by_sym.items():
        check_not_synthetic(sym, bars)
    grouped: Dict[str, Dict[date, List[Bar]]] = {}
    for sym, bars in by_sym.items():
        g: Dict[date, List[Bar]] = {}
        for b in bars:
            g.setdefault(b.ts.astimezone(NY).date(), []).append(b)
        grouped[sym] = g
    ds = DataSet(man, grouped, defs, toy)
    ds.audit["clock"] = clock_check(grouped)
    ds.audit["skipped"] = dict(SKIPPED)
    ds.audit["symbols"] = {
        s: {"bars": len(b), "first": b[0].ts.isoformat(), "last": b[-1].ts.isoformat()}
        for s, b in by_sym.items()
    }
    return ds


# ---------------------------------------------------------------------------
# Sessions and roll (protocol sections 2.1, 3)
# ---------------------------------------------------------------------------


@dataclass
class Session:
    d: date
    symbol: str
    bars: List[Bar]  # RTH bars only, sorted
    eligible: bool
    reason: str = ""
    V: Optional[float] = None

    @property
    def root(self) -> str:
        return CONTRACT_RE.match(self.symbol).group(1)

    @property
    def rng(self) -> float:
        return max(b.h for b in self.bars) - min(b.l for b in self.bars)


def rth(day: List[Bar]) -> List[Bar]:
    return sorted((b for b in day if RTH_OPEN <= b.m <= RTH_LAST), key=lambda b: b.m)


def eligibility(bars: List[Bar]) -> Tuple[bool, str]:
    if not bars or bars[0].m != RTH_OPEN:
        return False, "missing 09:30 bar"
    missing = RTH_BARS - len(bars)
    if missing > MAX_MISSING_RTH:
        return False, f"{missing} RTH bars missing (early close or gaps)"
    return True, ""


def calendar_front(root: str, d: date, ds: DataSet) -> Optional[str]:
    """Front contract by the fixed rule: leave a contract at the session 8
    calendar days before its last trading day."""
    cands = []
    for sym in ds.bars:
        if not sym.startswith(root) or CONTRACT_RE.match(sym).group(1) != root:
            continue
        ltd = contract_last_trade(sym, ds.defs, d.year)
        if d < ltd - timedelta(days=8):
            cands.append((ltd, sym))
    return min(cands)[1] if cands else None


def build_sessions(ds: DataSet, roll: str = "calendar") -> List[Session]:
    dates = sorted({d for days in ds.bars.values() for d in days if d.weekday() < 5})
    sessions: List[Session] = []
    prev_vol: Dict[str, int] = {}
    for d in dates:
        root = "MNQ" if d >= MNQ_LAUNCH else "NQ"
        if roll == "calendar":
            sym = calendar_front(root, d, ds)
        else:  # volume roll: highest RTH volume on the previous session (no look-ahead)
            same_root = {
                s: v
                for s, v in prev_vol.items()
                if CONTRACT_RE.match(s).group(1) == root
            }
            sym = (
                max(same_root, key=same_root.get)
                if same_root
                else calendar_front(root, d, ds)
            )
        prev_vol = {
            s: sum(b.v for b in rth(days[d]))
            for s, days in ds.bars.items()
            if d in days and CONTRACT_RE.match(s).group(1) == root
        }
        if sym is None or d not in ds.bars.get(sym, {}):
            continue
        bars = rth(ds.bars[sym][d])
        ok, why = eligibility(bars)
        sessions.append(Session(d, sym, bars, ok, why))
    hist: List[float] = []
    for s in sessions:
        if not s.eligible:
            continue
        if len(hist) >= 20:
            s.V = sum(hist[-20:]) / 20
        hist.append(s.rng)
    return sessions


def period_of(d: date) -> str:
    for name, (a, b) in PERIODS.items():
        if a <= d <= b:
            return name
    return "outside"


# ---------------------------------------------------------------------------
# Strategy simulation (protocol section 4)
# ---------------------------------------------------------------------------


@dataclass
class Trade:
    variant: str
    cost: str
    period: str
    session_date: date
    contract: str
    direction: int
    signal_time: datetime
    entry_time: datetime
    exit_time: datetime
    entry_ref: float
    entry_fill: float
    exit_ref: float
    exit_fill: float
    stop: float
    target: float
    stop_pts: float
    V: float
    fp: float
    exit_reason: str
    ambiguous_bar: bool
    gross_pnl: float
    commission: float
    slippage_cost: float
    net_pnl: float
    r_multiple: float
    mae_usd: float


@dataclass
class DayResult:
    d: date
    contract: str
    period: str
    net: float
    trades: int
    adverse: (
        float  # most negative intraday cumulative net incl. open-trade adverse marks
    )
    V: float
    day_type: float  # |close-open| / range of the RTH session (analysis only)


def in_news_block(m: int) -> bool:
    return any(a <= m <= b for a, b in NEWS_BLOCKS)


def simulate_session(
    sess: Session, cfg: Config, cost: Cost, period: str = ""
) -> Tuple[List[Trade], DayResult]:
    assert sess.eligible and sess.V is not None
    V = sess.V
    bars = sess.bars
    S = max(cfg.s * V, 8 * TICK)
    kV = cfg.k * V
    trades: List[Trade] = []
    pos: Optional[Dict[str, Any]] = None
    pending: Optional[Tuple[int, datetime]] = None
    armed = 0
    arm_i = -1
    pulled = False
    cool_until = -1
    realized = 0.0
    adverse = 0.0
    entered = 0
    fp: Optional[float] = bars[0].o if cfg.fp == "A" else None
    or_hi, or_lo = -math.inf, math.inf
    pv = vv = 0.0
    if cfg.fp == "C" and sum(b.v for b in bars) == 0:
        raise DataRejected("FP-C needs real exchange volume")

    def close_pos(
        i: int, b: Bar, ref: float, reason: str, ambiguous: bool = False
    ) -> None:
        nonlocal pos, realized, armed, cool_until, adverse
        assert pos is not None
        slip_ticks = 0 if reason == "target" else cost.stop_slip_ticks
        fill = ref - pos["dir"] * slip_ticks * TICK
        gross = (ref - pos["entry_ref"]) * pos["dir"] * USD_PER_POINT
        slip_cost = (pos["entry_slip"] + slip_ticks) * TICK * USD_PER_POINT
        comm = 2 * cost.commission_side
        net = gross - slip_cost - comm
        realized += net
        adverse = min(adverse, realized)
        trades.append(
            Trade(
                cfg.label,
                cost.label,
                period,
                sess.d,
                sess.symbol,
                pos["dir"],
                pos["signal_ts"],
                pos["entry_ts"],
                b.ts,
                pos["entry_ref"],
                pos["entry_fill"],
                ref,
                fill,
                pos["stop"],
                pos["target"],
                S,
                V,
                pos["fp"],
                reason,
                ambiguous,
                round(gross, 2),
                comm,
                round(slip_cost, 2),
                round(net, 2),
                round(net / (S * USD_PER_POINT), 4),
                round(pos["mae"], 2),
            )
        )
        pos = None
        armed = 0
        cool_until = i + cfg.cooldown

    for i, b in enumerate(bars):
        # 1. entry at this bar's open for a signal on the previous bar's close
        if pending is not None and pos is None:
            direction, sig_ts = pending
            pending = None
            if b.m <= ENTRY_LAST and not (cfg.news == "PROXY" and in_news_block(b.m)):
                ref = b.o
                stop = ref - direction * S
                target = ref + direction * cfg.r * S
                pos = {
                    "dir": direction,
                    "entry_ref": ref,
                    "entry_fill": ref + direction * cost.entry_slip_ticks * TICK,
                    "entry_slip": cost.entry_slip_ticks,
                    "stop": stop,
                    "target": target,
                    "signal_ts": sig_ts,
                    "entry_ts": b.ts,
                    "fp": fp,
                    "mae": -(
                        cost.entry_slip_ticks * TICK * USD_PER_POINT
                        + cost.commission_side
                    ),
                }
                entered += 1
        # 2. forced exits at the open (15:55 flat; news proxy windows)
        if pos is not None and (
            b.m >= FLAT or (cfg.news == "PROXY" and in_news_block(b.m))
        ):
            close_pos(i, b, b.o, "time_flat" if b.m >= FLAT else "news_proxy")
        # 3. stop / target inside the bar, stop first when both are touched
        if pos is not None:
            d = pos["dir"]
            stop_hit = b.l <= pos["stop"] if d > 0 else b.h >= pos["stop"]
            tgt_hit = (
                b.h >= pos["target"] + TICK if d > 0 else b.l <= pos["target"] - TICK
            )
            adverse_px = pos["stop"] if stop_hit else (b.l if d > 0 else b.h)
            mark = (adverse_px - pos["entry_ref"]) * d * USD_PER_POINT - (
                pos["entry_slip"] * TICK * USD_PER_POINT + cost.commission_side
            )
            pos["mae"] = min(pos["mae"], mark)
            adverse = min(adverse, realized + mark)
            if stop_hit:
                ref = min(b.o, pos["stop"]) if d > 0 else max(b.o, pos["stop"])
                close_pos(i, b, ref, "stop", ambiguous=tgt_hit)
            elif tgt_hit:
                close_pos(i, b, pos["target"], "target")
        # 4. update fair price with this bar
        if b.m <= OR_LAST:
            or_hi, or_lo = max(or_hi, b.h), min(or_lo, b.l)
        if cfg.fp == "B" and b.m == OR_LAST:
            fp = (or_hi + or_lo) / 2
        if (
            cfg.fp == "B" and fp is None and b.m > OR_LAST
        ):  # 09:44 bar missing: OR from available bars
            fp = (or_hi + or_lo) / 2
        if cfg.fp == "C":
            pv += (b.h + b.l + b.c) / 3 * b.v
            vv += b.v
            fp = pv / vv if vv > 0 else fp
        # 5. signal logic at this bar's close
        if pos is not None or pending is not None or fp is None:
            continue
        if not (SIGNAL_FIRST <= b.m <= SIGNAL_LAST) or i <= cool_until:
            continue
        if entered >= cfg.max_trades or realized <= -3 * S * USD_PER_POINT:
            continue
        c = b.c
        if armed == 0:
            if c >= fp + kV:
                armed, arm_i, pulled = 1, i, False
            elif c <= fp - kV:
                armed, arm_i, pulled = -1, i, False
            continue
        if (armed > 0 and c <= fp) or (armed < 0 and c >= fp):
            armed = 0  # reverted to fair price without a signal
            continue
        if i <= arm_i or i < cfg.n:
            continue
        prev = bars[i - cfg.n : i]
        lo_n, hi_n = min(x.l for x in prev), max(x.h for x in prev)
        if cfg.family == "H1":
            if armed > 0 and c < lo_n and c > fp:
                pending = (-1, b.ts)
            elif armed < 0 and c > hi_n and c < fp:
                pending = (1, b.ts)
        else:  # H2 continuation
            half = fp + armed * 0.5 * kV
            if (armed > 0 and c <= half) or (armed < 0 and c >= half):
                pulled = True
            elif pulled and armed > 0 and c > hi_n and c >= half:
                pending = (1, b.ts)
            elif pulled and armed < 0 and c < lo_n and c <= half:
                pending = (-1, b.ts)
    if pos is not None:  # no 15:55 bar: exit at the last available close
        close_pos(len(bars) - 1, bars[-1], bars[-1].c, "session_end")
    first, last = bars[0], bars[-1]
    day_type = abs(last.c - first.o) / sess.rng if sess.rng > 0 else 0.0
    day = DayResult(
        sess.d,
        sess.symbol,
        period,
        round(realized, 2),
        len(trades),
        round(adverse, 2),
        V,
        day_type,
    )
    return trades, day


# ---------------------------------------------------------------------------
# Statistics and reports (protocol section 9)
# ---------------------------------------------------------------------------


def max_drawdown(values: Iterable[float]) -> float:
    peak = cum = 0.0
    dd = 0.0
    for v in values:
        cum += v
        peak = max(peak, cum)
        dd = min(dd, cum - peak)
    return dd


def longest_streak(values: Iterable[float]) -> int:
    best = cur = 0
    for v in values:
        cur = cur + 1 if v < 0 else 0
        best = max(best, cur)
    return best


def block_bootstrap_p(
    daily: Sequence[float], block: int = 5, n: int = 10000, seed: int = 912
) -> Optional[float]:
    """Circular block bootstrap of daily net P&L: P(mean <= 0)."""
    if len(daily) < 2 * block:
        return None
    rng = random.Random(seed)
    m = len(daily)
    hits = 0
    for _ in range(n):
        tot = 0.0
        cnt = 0
        while cnt < m:
            s = rng.randrange(m)
            for j in range(block):
                if cnt >= m:
                    break
                tot += daily[(s + j) % m]
                cnt += 1
        hits += tot / m <= 0
    return hits / n


def summarise(trades: Sequence[Trade], days: Sequence[DayResult]) -> Dict[str, Any]:
    nets = [t.net_pnl for t in trades]
    wins = [x for x in nets if x > 0]
    losses = [x for x in nets if x <= 0]
    dnet = [d.net for d in days]
    top = sorted(dnet, reverse=True)[: max(1, len(dnet) // 20)]
    total = sum(dnet)
    return {
        "sessions": len(days),
        "sessions_with_trade": sum(d.trades > 0 for d in days),
        "trades": len(trades),
        "win_rate": round(len(wins) / len(nets), 4) if nets else None,
        "avg_win": round(statistics.fmean(wins), 2) if wins else None,
        "avg_loss": round(statistics.fmean(losses), 2) if losses else None,
        "net_pnl": round(total, 2),
        "net_per_session": round(total / len(days), 2) if days else None,
        "expectancy_usd": round(statistics.fmean(nets), 2) if nets else None,
        "expectancy_r": (
            round(statistics.fmean(t.r_multiple for t in trades), 4) if trades else None
        ),
        "profit_factor": (
            round(sum(wins) / -sum(losses), 3) if losses and sum(losses) < 0 else None
        ),
        "max_dd_closed": round(max_drawdown(nets), 2),
        "max_dd_daily": round(max_drawdown(dnet), 2),
        "worst_intraday_adverse": round(min((d.adverse for d in days), default=0.0), 2),
        "worst_day": round(min(dnet), 2) if dnet else None,
        "longest_losing_trades": longest_streak(nets),
        "longest_losing_days": longest_streak([x for x in dnet if x != 0]),
        "top5pct_days_share": round(sum(top) / total, 3) if total > 0 else None,
        "trades_per_session": round(len(trades) / len(days), 3) if days else None,
        "ambiguous_bars": sum(t.ambiguous_bar for t in trades),
    }


def verdict(
    holdout_base: Dict[str, Any],
    holdout_s1: Dict[str, Any],
    boot_p: Optional[float],
    robust_pass: int,
    coverage_ok: bool,
) -> str:
    if not coverage_ok:
        return "INSUFFICIENT DATA"
    if holdout_base["net_pnl"] <= 0 or holdout_s1["net_pnl"] <= 0:
        return "FAIL"
    if (
        holdout_base["trades"] < 100
        or holdout_base["sessions_with_trade"] < 60
        or boot_p is None
        or boot_p >= 0.10
        or robust_pass < 4
    ):
        return "INCONCLUSIVE"
    return "PASS"


# ---------------------------------------------------------------------------
# Runner
# ---------------------------------------------------------------------------


def run_config(
    sessions: Sequence[Session], cfg: Config, cost: Cost, periods: Sequence[str]
) -> Tuple[List[Trade], List[DayResult]]:
    trades: List[Trade] = []
    days: List[DayResult] = []
    for s in sessions:
        p = period_of(s.d)
        if p not in periods or not s.eligible or s.V is None:
            continue
        t, d = simulate_session(s, cfg, cost, p)
        trades += t
        days.append(d)
    return trades, days


def coverage(sessions: Sequence[Session]) -> Dict[str, Any]:
    elig = [s.d for s in sessions if s.eligible and s.V is not None]
    out = {p: sum(period_of(d) == p for d in elig) for p in PERIODS}
    out["first_tradable"] = elig[0].isoformat() if elig else None
    out["last_tradable"] = elig[-1].isoformat() if elig else None
    out["excluded_sessions"] = sum(not s.eligible for s in sessions)
    out["ok"] = (
        bool(elig)
        and elig[0] <= PERIODS["train"][0] + timedelta(days=21)
        and elig[-1] >= HOLDOUT_MIN_END
    )
    return out


def write_csv(path: Path, rows: List[Dict[str, Any]]) -> None:
    if not rows:
        path.write_text("", encoding="utf-8")
        return
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def trade_row(t: Trade) -> Dict[str, Any]:
    iso = lambda x: x.astimezone(NY).isoformat()
    return {
        "variant": t.variant,
        "cost_level": t.cost,
        "period": t.period,
        "session_date": t.session_date.isoformat(),
        "contract": t.contract,
        "direction": "long" if t.direction > 0 else "short",
        "signal_time_ny": iso(t.signal_time),
        "entry_time_ny": iso(t.entry_time),
        "exit_time_ny": iso(t.exit_time),
        "entry_ref": t.entry_ref,
        "entry_fill": t.entry_fill,
        "exit_ref": t.exit_ref,
        "exit_fill": t.exit_fill,
        "stop": t.stop,
        "target": t.target,
        "stop_pts": round(t.stop_pts, 4),
        "V": round(t.V, 4),
        "fair_price": round(t.fp, 4),
        "exit_reason": t.exit_reason,
        "ambiguous_bar_stop_first": t.ambiguous_bar,
        "gross_pnl": t.gross_pnl,
        "commission": t.commission,
        "slippage_cost": t.slippage_cost,
        "net_pnl": t.net_pnl,
        "r_multiple": t.r_multiple,
        "mae_usd": t.mae_usd,
    }


def daily_rows(
    variant: str, cost: str, days: Sequence[DayResult]
) -> List[Dict[str, Any]]:
    rows = []
    cum = peak = 0.0
    for d in days:
        cum += d.net
        peak = max(peak, cum)
        rows.append(
            {
                "variant": variant,
                "cost_level": cost,
                "period": d.period,
                "date": d.d.isoformat(),
                "contract": d.contract,
                "net_pnl": d.net,
                "intraday_adverse_excursion": d.adverse,
                "trades": d.trades,
                "cum_pnl": round(cum, 2),
                "drawdown": round(cum - peak, 2),
            }
        )
    return rows


def breakdowns(
    trades: Sequence[Trade],
    days: Sequence[DayResult],
    v_cuts: Tuple[float, float],
    dt_cuts: Tuple[float, float],
) -> Dict[str, Dict[str, float]]:
    def tercile(x: float, cuts: Tuple[float, float]) -> str:
        return "low" if x <= cuts[0] else ("mid" if x <= cuts[1] else "high")

    out: Dict[str, Dict[str, float]] = {
        k: {}
        for k in ("year", "month", "weekday", "entry_hour", "vol_regime", "day_type")
    }
    for d in days:
        for k, key in (
            ("year", str(d.d.year)),
            ("month", d.d.strftime("%Y-%m")),
            ("weekday", d.d.strftime("%a")),
            ("vol_regime", tercile(d.V, v_cuts)),
            ("day_type", tercile(d.day_type, dt_cuts)),
        ):
            out[k][key] = round(out[k].get(key, 0.0) + d.net, 2)
    for t in trades:
        h = f"{t.entry_time.astimezone(NY).hour:02d}"
        out["entry_hour"][h] = round(out["entry_hour"].get(h, 0.0) + t.net_pnl, 2)
    return out


def run(ds: DataSet, out_dir: Path, unlock_holdout: bool, toy: bool) -> Dict[str, Any]:
    proto = check_protocol_frozen()
    out_dir.mkdir(parents=True, exist_ok=True)
    sess = {
        "calendar": build_sessions(ds, "calendar"),
        "volume": build_sessions(ds, "volume"),
    }
    cov = coverage(sess["calendar"])
    train_s = [
        s
        for s in sess["calendar"]
        if period_of(s.d) == "train" and s.V is not None and s.eligible
    ]
    v_sorted = sorted(s.V for s in train_s) or [0.0]
    dt_sorted = sorted(
        (abs(s.bars[-1].c - s.bars[0].o) / s.rng if s.rng else 0.0) for s in train_s
    ) or [0.0]
    cuts = lambda xs: (xs[len(xs) // 3], xs[2 * len(xs) // 3])
    v_cuts, dt_cuts = cuts(v_sorted), cuts(dt_sorted)
    phases = ["train", "validation", "early_check"]
    results: Dict[str, Any] = {
        "protocol_sha256": proto,
        "coverage": cov,
        "toy": toy,
        "runs": {},
    }
    all_trades: List[Dict[str, Any]] = []
    all_days: List[Dict[str, Any]] = []

    def do(cfg: Config, periods: Sequence[str], tag: str = "") -> None:
        for cost in COSTS:
            trades, days = run_config(sess[cfg.roll], cfg, cost, periods)
            for p in periods:
                tp = [t for t in trades if t.period == p]
                dp = [d for d in days if d.period == p]
                key = f"{cfg.label}{tag}|{cost.label}|{p}"
                summ = summarise(tp, dp)
                if cost.label == "base":
                    summ["breakdowns"] = breakdowns(tp, dp, v_cuts, dt_cuts)
                results["runs"][key] = summ
            if not tag:
                all_trades.extend(trade_row(t) for t in trades)
                all_days.extend(daily_rows(cfg.label, cost.label, days))

    for cfg in VARIANTS:
        do(cfg, phases)

    sel_path = out_dir / "selection.json"
    val = {k: v for k, v in results["runs"].items() if k.endswith("|validation")}
    val_hash = hashlib.sha256(
        json.dumps(val, sort_keys=True, default=str).encode()
    ).hexdigest()
    if sel_path.exists():
        sel = json.loads(sel_path.read_text())
        if sel["validation_sha256"] != val_hash:
            raise SystemExit(
                "selection.json does not match the current validation results; refusing to proceed"
            )
    else:
        best = None
        for cfg in VARIANTS[1:]:
            b = val.get(f"{cfg.label}|base|validation")
            s1 = val.get(f"{cfg.label}|S1|validation")
            if (
                b
                and s1
                and b["net_pnl"] > 0
                and s1["net_pnl"] > 0
                and b["net_per_session"] is not None
            ):
                if best is None or b["net_per_session"] > best[1]:
                    best = (cfg.label, b["net_per_session"])
        sel = {
            "challenger": best[0] if best else None,
            "validation_sha256": val_hash,
            "rule": "protocol section 5: highest validation net per session with base and S1 net > 0",
        }
        sel_path.write_text(json.dumps(sel, indent=2))
    results["selection"] = sel

    if unlock_holdout:
        for cfg in VARIANTS:
            do(cfg, ["holdout"])
        # robustness: less favourable direction for k, s, r chosen on TRAIN
        robust = []
        for name in ("k", "s", "r"):
            base_val = getattr(B0, name)
            tr = {}
            for sign in (+1, -1):
                c = replace(
                    B0,
                    label=f"B0_{name}{'+' if sign > 0 else '-'}10",
                    **{name: base_val * (1 + sign * 0.10)},
                )
                t, d = run_config(sess["calendar"], c, COSTS[0], ["train"])
                tr[sign] = sum(x.net for x in d)
            worse = +1 if tr[+1] < tr[-1] else -1
            for pct in (0.10, 0.25):
                c = replace(
                    B0,
                    label=f"B0_{name}{'+' if worse > 0 else '-'}{int(pct * 100)}",
                    **{name: base_val * (1 + worse * pct)},
                )
                _, d = run_config(sess["calendar"], c, COSTS[0], ["holdout"])
                robust.append(
                    {
                        "param": name,
                        "change": worse * pct,
                        "holdout_net": round(sum(x.net for x in d), 2),
                    }
                )
        results["robustness"] = robust
        hb = results["runs"]["B0|base|holdout"]
        hs1 = results["runs"]["B0|S1|holdout"]
        _, b0_days = run_config(sess["calendar"], B0, COSTS[0], ["holdout"])
        boot = block_bootstrap_p([d.net for d in b0_days])
        rp = sum(x["holdout_net"] > 0 for x in robust)
        results["bootstrap_p_mean_le_0"] = boot
        v = verdict(hb, hs1, boot, rp, cov["ok"])
        results["verdict_B0"] = "NO CLAIM (toy data)" if toy else v
        if sel.get("challenger"):
            ch = sel["challenger"]
            ok = (
                results["runs"][f"{ch}|base|holdout"]["net_pnl"] > 0
                and results["runs"][f"{ch}|S1|holdout"]["net_pnl"] > 0
            )
            results["verdict_challenger"] = (
                "NO CLAIM (toy data)"
                if toy
                else f"{ch}: {'holdout positive at base and S1' if ok else 'FAIL'} (secondary)"
            )

    write_csv(
        out_dir / "trade_log.csv",
        all_trades if not toy else [dict(r, data=TOY_BANNER) for r in all_trades],
    )
    write_csv(
        out_dir / "daily_pnl.csv",
        all_days if not toy else [dict(r, data=TOY_BANNER) for r in all_days],
    )
    (out_dir / "results.json").write_text(json.dumps(results, indent=1, default=str))
    (out_dir / "performance_report.md").write_text(
        render_report(results, ds), encoding="utf-8"
    )
    return results


def render_report(res: Dict[str, Any], ds: DataSet) -> str:
    L: List[str] = []
    if res["toy"]:
        L += [f"# {TOY_BANNER}", ""]
    L += [
        "# MNQ session strategy: performance report",
        "",
        f"Protocol sha256 `{res['protocol_sha256']}` (v1.0 frozen). Data source: `{ds.manifest['source']}`; "
        f"obtained {ds.manifest['obtained_on']}.",
        "",
        "Backtest results are not predictions of future returns or prop-firm payouts.",
        "",
        "## Coverage",
        "",
        "```",
        json.dumps(res["coverage"], indent=1),
        "```",
        "",
    ]
    if "verdict_B0" not in res:
        L += [
            "## Verdict",
            "",
            "**Holdout locked. No verdict.** Train and validation only. `selection.json` has been written; "
            "re-run with `--unlock-holdout` to evaluate the holdout once.",
            "",
        ]
    else:
        L += [
            "## Verdict (protocol section 9)",
            "",
            f"- **Frozen baseline B0: {res['verdict_B0']}**",
            f"- Bootstrap P(mean daily net <= 0): {res.get('bootstrap_p_mean_le_0')}",
            f"- Robustness runs net > 0: {sum(x['holdout_net'] > 0 for x in res['robustness'])}/6",
            f"- Challenger: {res.get('verdict_challenger', 'none selected')}",
            "",
        ]
    L += [
        f"Selection: `{json.dumps(res['selection'])}`",
        "",
        "## All configurations",
        "",
        "| run | sessions | trades | win% | net | net/session | exp R | PF | maxDD daily | worst intraday | worst day | lose streak (trades/days) | top5% share | ambiguous |",
        "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|",
    ]
    for key, s in sorted(res["runs"].items()):
        wr = f"{100 * s['win_rate']:.1f}" if s["win_rate"] is not None else "n/a"
        L.append(
            f"| {key} | {s['sessions']} | {s['trades']} | {wr} | {s['net_pnl']} | {s['net_per_session']} | "
            f"{s['expectancy_r']} | {s['profit_factor']} | {s['max_dd_daily']} | {s['worst_intraday_adverse']} | "
            f"{s['worst_day']} | {s['longest_losing_trades']}/{s['longest_losing_days']} | {s['top5pct_days_share']} | {s['ambiguous_bars']} |"
        )
    L += [
        "",
        "Breakdowns by year, month, weekday, entry hour, volatility regime and day type (base costs) are in `results.json`.",
        "",
        "## Caveats",
        "",
        "- Costs are protocol section 6 assumptions until replaced with an account's published rates; slippage is not measured from quotes.",
        "- 1-minute bars: when a bar touches both the stop and the target, the stop is assumed first (`ambiguous` column).",
        "- News handling: B0 is unfiltered; V11 is a time-of-day proxy, not an event calendar.",
        "- Results are single-account and must not be multiplied by copied accounts.",
    ]
    return "\n".join(L) + "\n"


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("command", choices=["audit", "run"])
    ap.add_argument("--manifest", type=Path, required=True)
    ap.add_argument("--out", type=Path, default=HERE)
    ap.add_argument("--unlock-holdout", action="store_true")
    ap.add_argument(
        "--toy-plumbing-test",
        action="store_true",
        help="code tests only; refuses the evidence directory",
    )
    a = ap.parse_args(argv)
    check_protocol_frozen()
    if a.toy_plumbing_test and a.out.resolve() == HERE:
        print(
            "refusing: toy plumbing tests may not write into the evidence directory",
            file=sys.stderr,
        )
        return 2
    try:
        ds = load_dataset(a.manifest, allow_toy=a.toy_plumbing_test)
    except DataRejected as exc:
        print(f"DATA REJECTED: {exc}", file=sys.stderr)
        return 3
    if a.command == "audit":
        sessions = build_sessions(ds)
        ds.audit["coverage"] = coverage(sessions)
        ds.audit["excluded"] = [
            (s.d.isoformat(), s.symbol, s.reason) for s in sessions if not s.eligible
        ]
        ds.audit["roll"] = sorted(
            {
                (
                    s.symbol,
                    min(x.d for x in sessions if x.symbol == s.symbol).isoformat(),
                )
                for s in sessions
            }
        )
        a.out.mkdir(parents=True, exist_ok=True)
        (a.out / "data_audit_results.json").write_text(
            json.dumps(ds.audit, indent=1, default=str)
        )
        print(json.dumps(ds.audit["coverage"], indent=1))
        return 0
    res = run(ds, a.out, a.unlock_holdout, ds.toy)
    print(
        json.dumps(
            {
                "coverage": res["coverage"],
                "selection": res["selection"],
                "verdict_B0": res.get("verdict_B0", "holdout locked"),
            },
            indent=1,
        )
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())

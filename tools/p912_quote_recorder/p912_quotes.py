"""Aurum P912 quote-recorder companion (stdlib only).

Three jobs, all offline and read-only:

1. **Schema + loader** for the CSV written by
   ``mql5/AurumP912QuoteRecorder.mq5``: ``load_quotes`` re-validates every
   row (allowed symbol, positive bid/ask, ask >= bid, spread == ask - bid,
   ISO 8601 timestamps) and returns ``Decimal``-typed records ready for
   P912 execution-cost research. Bad rows are reported, never repaired.
2. **Reference model** of the EA's per-tick decision logic
   (``RecorderModel``), mirrored function-for-function so the decision
   rules (dedupe, reject invalid, reject stale, never record while
   disconnected) can be unit-tested outside MT5. It is a specification
   mirror, not the EA itself: runtime behaviour must still be confirmed
   from the EA's real output.
3. **Static safety scan** (``scan_mql5_source``) for trade, network, DLL
   and other prohibited calls in MQL5 source.

Units: ``spread_points`` is ``ask - bid`` in the instrument's quoted price
units (index points for US500.cash / US100.cash). It is *not* MT5
"points" (multiples of ``point_size``), pips, or basis points; derive any
of those explicitly from ``point_size`` / mid price if needed.

CLI::

    python3 p912_quotes.py validate <csv> [<csv> ...]
    python3 p912_quotes.py scan <file.mq5>
"""

from __future__ import annotations

import csv
import math
import re
import sys
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from pathlib import Path

ALLOWED_SYMBOLS: tuple[str, ...] = ("US500.cash", "US100.cash")

REQUIRED_COLUMNS: tuple[str, ...] = (
    "timestamp_utc",
    "timestamp_local",
    "symbol",
    "bid",
    "ask",
    "spread_points",
    "digits",
    "point_size",
    "quote_time_utc",
    "quote_age_ms",
    "connection_status",
    "session_id",
)
EXTRA_COLUMNS: tuple[str, ...] = (
    "quote_time_server",
    "server_utc_offset_s",
    "timestamp_utc_resolution_ms",
    "session_state",
)
CSV_COLUMNS: tuple[str, ...] = REQUIRED_COLUMNS + EXTRA_COLUMNS
AUDIT_COLUMNS: tuple[str, ...] = (
    "timestamp_utc",
    "session_id",
    "event",
    "symbol",
    "detail",
)

# Mirrors QuoteRejectReason() in the EA, same codes, same order.
REJECT_REASONS: tuple[str, ...] = (
    "NON_FINITE",
    "BID_NOT_POSITIVE",
    "ASK_NOT_POSITIVE",
    "CROSSED_ASK_BELOW_BID",
    "NO_QUOTE_TIME",
)

TIMESTAMP_UTC_RESOLUTION_MS = 1000

UTC_SECONDS_RE = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$")
UTC_MILLIS_RE = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\.\d{3}Z$")
LOCAL_SECONDS_RE = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}[+-]\d{2}:\d{2}$")
OFFSET_MILLIS_RE = re.compile(
    r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\.\d{3}[+-]\d{2}:\d{2}$"
)
SESSION_ID_RE = re.compile(r"^\d{8}T\d{6}Z-[0-9A-F]{4}$")


# --------------------------------------------------------------------------
# Pure helpers mirrored from the EA
# --------------------------------------------------------------------------


def is_allowed_symbol(symbol: str) -> bool:
    """Exact, case-sensitive match: no similar-symbol substitution."""
    return symbol in ALLOWED_SYMBOLS


def quote_reject_reason(bid: float, ask: float, time_msc: int) -> str | None:
    """``None`` when the quote is valid, else a reason code."""
    if not (math.isfinite(bid) and math.isfinite(ask)):
        return "NON_FINITE"
    if bid <= 0.0:
        return "BID_NOT_POSITIVE"
    if ask <= 0.0:
        return "ASK_NOT_POSITIVE"
    if ask < bid:
        return "CROSSED_ASK_BELOW_BID"
    if time_msc <= 0:
        return "NO_QUOTE_TIME"
    return None


def spread_points(bid: Decimal, ask: Decimal) -> Decimal:
    """ask - bid in quoted price units."""
    return ask - bid


def format_price(value: float, digits: int) -> str:
    """Equivalent of MQL5 DoubleToString(value, digits)."""
    return f"{value:.{digits}f}"


def offset_suffix(offset_s: int) -> str:
    sign = "-" if offset_s < 0 else "+"
    a = abs(offset_s)
    return f"{sign}{a // 3600:02d}:{(a % 3600) // 60:02d}"


def iso_utc_seconds(epoch_s: int) -> str:
    return datetime.fromtimestamp(epoch_s, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def iso_millis_with_suffix(epoch_ms: int, suffix: str) -> str:
    s, frac = divmod(epoch_ms, 1000)
    base = datetime.fromtimestamp(s, timezone.utc).strftime("%Y-%m-%dT%H:%M:%S")
    return f"{base}.{frac:03d}{suffix}"


def iso_local_seconds(local_epoch_s: int, offset_s: int) -> str:
    base = datetime.fromtimestamp(local_epoch_s, timezone.utc).strftime(
        "%Y-%m-%dT%H:%M:%S"
    )
    return base + offset_suffix(offset_s)


def round_to_quarter_hour(secs: int) -> int:
    # MQL5 MathRound rounds half away from zero.
    q = secs / 900.0
    return int(math.floor(abs(q) + 0.5) * (1 if q >= 0 else -1)) * 900


def csv_field(value: str) -> str:
    """RFC 4180 escaping for one field (mirrors CsvField in the EA)."""
    if any(c in value for c in ',"\n\r'):
        return '"' + value.replace('"', '""') + '"'
    return value


def unique_name(base: str, ext: str, exists: Callable[[str], bool]) -> str | None:
    """First of base+ext, base_1+ext, ... base_999+ext that does not exist."""
    name = base + ext
    if not exists(name):
        return name
    for i in range(1, 1000):
        name = f"{base}_{i}{ext}"
        if not exists(name):
            return name
    return None


# --------------------------------------------------------------------------
# Reference model of the EA's per-poll decisions
# --------------------------------------------------------------------------


@dataclass(frozen=True)
class Tick:
    """What SymbolInfoTick returns (time_msc is broker *server* time)."""

    bid: float
    ask: float
    time_msc: int


@dataclass
class _SymState:
    seen_msc: int = 0
    seen_bid: float = 0.0
    seen_ask: float = 0.0


@dataclass
class RecorderModel:
    session_id: str
    digits: dict[str, int]
    points: dict[str, float]
    stale_seconds: int = 30
    server_offset_s: int = 0
    rows: list[str] = field(default_factory=list)
    events: list[tuple[str, str, str]] = field(default_factory=list)
    _state: dict[str, _SymState] = field(default_factory=dict)
    _connected: int = -1

    def poll(
        self,
        *,
        now_utc_s: int,
        local_offset_s: int,
        connected: bool,
        ticks: dict[str, Tick | None],
        session_state: str = "OPEN",
    ) -> list[str]:
        """One EA poll cycle. Returns the CSV rows written in this cycle."""
        c = 1 if connected else 0
        if c != self._connected:
            if self._connected == -1:
                ev = (
                    "CONNECTION_INITIAL_CONNECTED"
                    if c
                    else "CONNECTION_INITIAL_DISCONNECTED"
                )
            else:
                ev = "RECONNECTED" if c else "DISCONNECTED"
            self.events.append((ev, "", ""))
            self._connected = c
        if not connected:
            return []
        written: list[str] = []
        for sym in ALLOWED_SYMBOLS:
            tick = ticks.get(sym)
            if tick is None:
                continue
            row = self._poll_symbol(sym, tick, now_utc_s, local_offset_s, session_state)
            if row is not None:
                written.append(row)
        self.rows.extend(written)
        return written

    def _poll_symbol(
        self, sym: str, t: Tick, now_s: int, local_off: int, session_state: str
    ) -> str | None:
        st = self._state.setdefault(sym, _SymState())
        is_new = t.time_msc > st.seen_msc or (
            t.time_msc == st.seen_msc and (t.bid != st.seen_bid or t.ask != st.seen_ask)
        )
        if not is_new:
            return None
        st.seen_msc, st.seen_bid, st.seen_ask = t.time_msc, t.bid, t.ask
        reason = quote_reject_reason(t.bid, t.ask, t.time_msc)
        if reason is not None:
            self.events.append(("QUOTE_REJECTED", sym, reason))
            return None
        quote_utc_ms = t.time_msc - self.server_offset_s * 1000
        age_ms = now_s * 1000 - quote_utc_ms
        if age_ms > self.stale_seconds * 1000:
            self.events.append(("QUOTE_NOT_RECORDED_STALE", sym, str(age_ms)))
            return None
        dg = self.digits[sym]
        fields = [
            iso_utc_seconds(now_s),
            iso_local_seconds(now_s + local_off, local_off),
            csv_field(sym),
            format_price(t.bid, dg),
            format_price(t.ask, dg),
            format_price(t.ask - t.bid, dg),
            str(dg),
            format_price(self.points[sym], dg),
            iso_millis_with_suffix(quote_utc_ms, "Z"),
            str(age_ms),
            "CONNECTED",
            csv_field(self.session_id),
            iso_millis_with_suffix(t.time_msc, offset_suffix(self.server_offset_s)),
            str(self.server_offset_s),
            str(TIMESTAMP_UTC_RESOLUTION_MS),
            session_state,
        ]
        return ",".join(fields)


# --------------------------------------------------------------------------
# Loader / validator for recorded CSVs
# --------------------------------------------------------------------------


@dataclass(frozen=True)
class QuoteRecord:
    timestamp_utc: datetime
    timestamp_local: datetime
    symbol: str
    bid: Decimal
    ask: Decimal
    spread_points: Decimal
    digits: int
    point_size: Decimal
    quote_time_utc: datetime
    quote_age_ms: int
    connection_status: str
    session_id: str
    quote_time_server: datetime
    server_utc_offset_s: int
    timestamp_utc_resolution_ms: int
    session_state: str


@dataclass
class LoadResult:
    records: list[QuoteRecord]
    errors: list[str]


def _parse_utc(value: str, pattern: re.Pattern[str]) -> datetime:
    if not pattern.match(value):
        raise ValueError(f"bad timestamp format: {value!r}")
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def _dec(value: str, name: str) -> Decimal:
    try:
        d = Decimal(value)
    except InvalidOperation as exc:
        raise ValueError(f"{name} not numeric: {value!r}") from exc
    if not d.is_finite():
        raise ValueError(f"{name} not finite: {value!r}")
    return d


def parse_row(row: dict[str, str]) -> QuoteRecord:
    sym = row["symbol"]
    if not is_allowed_symbol(sym):
        raise ValueError(f"symbol not allowed: {sym!r}")
    bid = _dec(row["bid"], "bid")
    ask = _dec(row["ask"], "ask")
    if bid <= 0:
        raise ValueError("bid not positive")
    if ask <= 0:
        raise ValueError("ask not positive")
    if ask < bid:
        raise ValueError("ask below bid")
    spread = _dec(row["spread_points"], "spread_points")
    if spread != spread_points(bid, ask):
        raise ValueError(f"spread_points {spread} != ask-bid {ask - bid}")
    digits = int(row["digits"])
    if digits < 0:
        raise ValueError("digits negative")
    point = _dec(row["point_size"], "point_size")
    if point <= 0:
        raise ValueError("point_size not positive")
    if row["connection_status"] != "CONNECTED":
        raise ValueError(f"connection_status {row['connection_status']!r}")
    if not SESSION_ID_RE.match(row["session_id"]):
        raise ValueError(f"bad session_id {row['session_id']!r}")
    if row["session_state"] not in ("OPEN", "CLOSED", "UNKNOWN"):
        raise ValueError(f"bad session_state {row['session_state']!r}")
    local = row["timestamp_local"]
    if not LOCAL_SECONDS_RE.match(local):
        raise ValueError(f"bad timestamp_local {local!r}")
    server = row["quote_time_server"]
    if not OFFSET_MILLIS_RE.match(server):
        raise ValueError(f"bad quote_time_server {server!r}")
    ts_utc = _parse_utc(row["timestamp_utc"], UTC_SECONDS_RE)
    q_utc = _parse_utc(row["quote_time_utc"], UTC_MILLIS_RE)
    q_server = datetime.fromisoformat(server)
    if q_server != q_utc:
        raise ValueError("quote_time_server and quote_time_utc disagree")
    ts_local = datetime.fromisoformat(local)
    if ts_local != ts_utc:
        raise ValueError("timestamp_local and timestamp_utc disagree")
    return QuoteRecord(
        timestamp_utc=ts_utc,
        timestamp_local=ts_local,
        symbol=sym,
        bid=bid,
        ask=ask,
        spread_points=spread,
        digits=digits,
        point_size=point,
        quote_time_utc=q_utc,
        quote_age_ms=int(row["quote_age_ms"]),
        connection_status=row["connection_status"],
        session_id=row["session_id"],
        quote_time_server=q_server,
        server_utc_offset_s=int(row["server_utc_offset_s"]),
        timestamp_utc_resolution_ms=int(row["timestamp_utc_resolution_ms"]),
        session_state=row["session_state"],
    )


def load_quotes(path: str | Path) -> LoadResult:
    """Validate and load one recorder CSV. Never repairs or fills rows."""
    records: list[QuoteRecord] = []
    errors: list[str] = []
    with open(path, newline="", encoding="ascii") as fh:
        reader = csv.reader(fh)
        header = next(reader, None)
        if header is None or tuple(header) != CSV_COLUMNS:
            return LoadResult([], [f"{path}: unexpected header {header!r}"])
        for lineno, raw in enumerate(reader, start=2):
            if len(raw) != len(CSV_COLUMNS):
                errors.append(f"{path}:{lineno}: {len(raw)} fields")
                continue
            try:
                records.append(parse_row(dict(zip(CSV_COLUMNS, raw))))  # noqa: B905
            except (ValueError, KeyError) as exc:
                errors.append(f"{path}:{lineno}: {exc}")
    return LoadResult(records, errors)


def summarize(records: Iterable[QuoteRecord]) -> dict[str, dict[str, str]]:
    by_sym: dict[str, list[QuoteRecord]] = {}
    for r in records:
        by_sym.setdefault(r.symbol, []).append(r)
    out: dict[str, dict[str, str]] = {}
    for sym, rs in sorted(by_sym.items()):
        spreads = sorted(r.spread_points for r in rs)
        out[sym] = {
            "rows": str(len(rs)),
            "first_utc": min(r.timestamp_utc for r in rs).isoformat(),
            "last_utc": max(r.timestamp_utc for r in rs).isoformat(),
            "spread_min": str(spreads[0]),
            "spread_median": str(spreads[len(spreads) // 2]),
            "spread_max": str(spreads[-1]),
            "max_quote_age_ms": str(max(r.quote_age_ms for r in rs)),
        }
    return out


# --------------------------------------------------------------------------
# Static safety scan of MQL5 source
# --------------------------------------------------------------------------

PROHIBITED_IDENTIFIERS: tuple[str, ...] = (
    # trading
    "OrderSend",
    "OrderSendAsync",
    "OrderCheck",
    "OrderCalcMargin",
    "OrderCalcProfit",
    "OrderModify",
    "OrderDelete",
    "OrderClose",
    "PositionOpen",
    "PositionClose",
    "PositionCloseBy",
    "PositionModify",
    "CTrade",
    "CPositionInfo",
    "COrderInfo",
    "MqlTradeRequest",
    "MqlTradeResult",
    "MqlTradeCheckResult",
    "TRADE_ACTION_DEAL",
    "TRADE_ACTION_PENDING",
    "TRADE_ACTION_SLTP",
    "TRADE_ACTION_MODIFY",
    "TRADE_ACTION_REMOVE",
    "TRADE_ACTION_CLOSE_BY",
    # network / external services
    "WebRequest",
    "SocketCreate",
    "SocketConnect",
    "SocketSend",
    "SendMail",
    "SendFTP",
    "SendNotification",
    # terminal / account / market-watch modification
    "SymbolSelect",
    "TerminalClose",
    "ChartApplyTemplate",
    "AccountInfoInteger",
    "AccountInfoDouble",
)

_COMMENT_OR_STRING_RE = re.compile(r'//[^\n]*|/\*.*?\*/|"(?:\\.|[^"\\])*"', re.DOTALL)


def strip_comments_and_strings(source: str) -> str:
    return _COMMENT_OR_STRING_RE.sub(" ", source)


def scan_mql5_source(source: str) -> list[str]:
    """Return prohibited constructs found in code (comments/strings ignored)."""
    code = strip_comments_and_strings(source)
    hits = [
        ident
        for ident in PROHIBITED_IDENTIFIERS
        if re.search(rf"\b{re.escape(ident)}\b", code)
    ]
    if re.search(r"^\s*#\s*import\b", code, re.MULTILINE):
        hits.append("#import (DLL)")
    if re.search(r"^\s*#\s*include\b", code, re.MULTILINE):
        hits.append("#include")
    # Only ACCOUNT_SERVER may be read; nothing else about the account.
    for m in re.finditer(r"\bAccountInfoString\s*\(\s*(\w+)", code):
        if m.group(1) != "ACCOUNT_SERVER":
            hits.append(f"AccountInfoString({m.group(1)})")
    return hits


# --------------------------------------------------------------------------
# CLI
# --------------------------------------------------------------------------


def _main(argv: list[str]) -> int:
    if len(argv) >= 2 and argv[0] == "validate":
        status = 0
        for p in argv[1:]:
            res = load_quotes(p)
            print(f"{p}: {len(res.records)} valid rows, {len(res.errors)} errors")
            for e in res.errors[:20]:
                print("  ERROR", e)
            for sym, stats in summarize(res.records).items():
                print(f"  {sym}: " + ", ".join(f"{k}={v}" for k, v in stats.items()))
            missing = set(ALLOWED_SYMBOLS) - {r.symbol for r in res.records}
            if missing:
                print(f"  NOTE no rows yet for: {', '.join(sorted(missing))}")
            if res.errors:
                status = 1
        return status
    if len(argv) == 2 and argv[0] == "scan":
        hits = scan_mql5_source(Path(argv[1]).read_text(encoding="utf-8"))
        if hits:
            print("PROHIBITED:", ", ".join(hits))
            return 1
        print("OK: no prohibited trade/network/DLL/account calls found")
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(_main(sys.argv[1:]))

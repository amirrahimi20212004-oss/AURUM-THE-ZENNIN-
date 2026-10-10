"""Offline tests for the P912 quote recorder.

What these prove: the Python companion (loader, validator, reference
model of the EA's decision rules) behaves as specified, and the MQL5
source passes static checks (no prohibited APIs, header/symbol/reason
code parity with the Python side, no-overwrite file opening).

What they do NOT prove: that the EA compiles or behaves correctly inside
MT5. That needs MetaEditor + a real terminal run.
"""

from __future__ import annotations

import csv
import io
import math
import re
import sys
from decimal import Decimal
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import p912_quotes as pq  # noqa: E402

EA_PATH = ROOT / "mql5" / "AurumP912QuoteRecorder.mq5"
EA_SOURCE = EA_PATH.read_text(encoding="utf-8")
EA_CODE = pq.strip_comments_and_strings(EA_SOURCE)

SESSION = "20261012T133000Z-AB12"
# Illustrative symbol specs for tests only (not observed broker values).
DIGITS = {"US500.cash": 2, "US100.cash": 2}
POINTS = {"US500.cash": 0.01, "US100.cash": 0.01}
NOW = 1_791_811_800  # 2026-10-12T13:30:00Z
SERVER_OFF = 3 * 3600


def model() -> pq.RecorderModel:
    return pq.RecorderModel(
        session_id=SESSION,
        digits=DIGITS,
        points=POINTS,
        stale_seconds=30,
        server_offset_s=SERVER_OFF,
    )


def server_ms(utc_s: int, extra_ms: int = 0) -> int:
    return (utc_s + SERVER_OFF) * 1000 + extra_ms


def tick(bid: float, ask: float, utc_s: int, extra_ms: int = 0) -> pq.Tick:
    return pq.Tick(bid=bid, ask=ask, time_msc=server_ms(utc_s, extra_ms))


def to_csv(rows: list[str]) -> str:
    return ",".join(pq.CSV_COLUMNS) + "\n" + "".join(r + "\n" for r in rows)


# ---------------------------------------------------------------- spread


def test_spread_is_ask_minus_bid() -> None:
    assert pq.spread_points(Decimal("5801.25"), Decimal("5801.75")) == Decimal("0.50")
    assert pq.spread_points(Decimal("20100.1"), Decimal("20100.1")) == Decimal("0.0")


def test_model_row_spread_matches_ask_minus_bid() -> None:
    m = model()
    rows = m.poll(
        now_utc_s=NOW,
        local_offset_s=7200,
        connected=True,
        ticks={"US500.cash": tick(5801.25, 5801.75, NOW, -120)},
    )
    rec = pq.parse_row(dict(zip(pq.CSV_COLUMNS, rows[0].split(","))))  # noqa: B905
    assert rec.spread_points == rec.ask - rec.bid == Decimal("0.50")


def test_float_artifacts_rounded_to_digits() -> None:
    # 0.1 + 0.2 style float noise must not leak into the CSV.
    assert pq.format_price(5801.3 - 5800.1, 2) == "1.20"


# --------------------------------------------------------------- symbols


def test_only_the_two_required_symbols_are_allowed() -> None:
    assert pq.ALLOWED_SYMBOLS == ("US500.cash", "US100.cash")
    assert pq.is_allowed_symbol("US500.cash")
    assert pq.is_allowed_symbol("US100.cash")
    for bad in (
        "US500",
        "us500.cash",
        "US500.CASH",
        "US30.cash",
        "NAS100",
        "SPX500",
        "",
    ):
        assert not pq.is_allowed_symbol(bad)


def test_model_ignores_unrequested_symbols() -> None:
    m = model()
    rows = m.poll(
        now_utc_s=NOW,
        local_offset_s=0,
        connected=True,
        ticks={"US30.cash": tick(42000, 42001, NOW)},
    )
    assert rows == []


def test_ea_hardcodes_exactly_the_two_symbols_and_not_as_input() -> None:
    m = re.search(r"P912_SYMBOLS\[P912_NUM_SYMBOLS\]\s*=\s*\{([^}]*)\}", EA_SOURCE)
    assert m is not None
    assert re.findall(r'"([^"]+)"', m.group(1)) == list(pq.ALLOWED_SYMBOLS)
    assert re.search(r"#define\s+P912_NUM_SYMBOLS\s+2\b", EA_SOURCE)
    inputs = [ln for ln in EA_SOURCE.splitlines() if ln.strip().startswith("input ")]
    assert not any("SYMBOL" in ln.upper().split("//")[0] for ln in inputs)


def test_loader_rejects_foreign_symbol_file(tmp_path: Path) -> None:
    m = model()
    row = m.poll(
        now_utc_s=NOW,
        local_offset_s=0,
        connected=True,
        ticks={"US100.cash": tick(20100.1, 20101.3, NOW)},
    )[0]
    p = tmp_path / "q.csv"
    p.write_text(to_csv([row, row.replace("US100.cash", "NAS100")]))
    res = pq.load_quotes(p)
    assert len(res.records) == 1
    assert len(res.errors) == 1 and "symbol not allowed" in res.errors[0]


# ------------------------------------------------------ invalid quotes


@pytest.mark.parametrize(
    ("bid", "ask", "tms", "reason"),
    [
        (math.nan, 1.0, 1, "NON_FINITE"),
        (1.0, math.inf, 1, "NON_FINITE"),
        (0.0, 1.0, 1, "BID_NOT_POSITIVE"),
        (-1.0, 1.0, 1, "BID_NOT_POSITIVE"),
        (1.0, 0.0, 1, "ASK_NOT_POSITIVE"),
        (1.0, -2.0, 1, "ASK_NOT_POSITIVE"),
        (2.0, 1.0, 1, "CROSSED_ASK_BELOW_BID"),
        (1.0, 2.0, 0, "NO_QUOTE_TIME"),
    ],
)
def test_invalid_quotes_rejected(bid: float, ask: float, tms: int, reason: str) -> None:
    assert pq.quote_reject_reason(bid, ask, tms) == reason


def test_valid_quote_accepted() -> None:
    assert pq.quote_reject_reason(5801.25, 5801.75, 1) is None
    assert pq.quote_reject_reason(5801.25, 5801.25, 1) is None  # zero spread ok


def test_model_records_nothing_for_invalid_quotes() -> None:
    m = model()
    for i, (b, a) in enumerate(
        [(0.0, 5801.0), (5801.0, 0.0), (-1.0, 2.0), (5802.0, 5801.0)]
    ):
        rows = m.poll(
            now_utc_s=NOW,
            local_offset_s=0,
            connected=True,
            ticks={"US500.cash": tick(b, a, NOW, i)},
        )
        assert rows == []
    assert [e[0] for e in m.events].count("QUOTE_REJECTED") == 4


@pytest.mark.parametrize(
    ("field", "value", "msg"),
    [
        ("bid", "0.00", "bid not positive"),
        ("ask", "-1.00", "ask not positive"),
        ("bid", "", "bid not numeric"),
        ("ask", "NaN", "ask not finite"),
        ("spread_points", "0.40", "spread_points"),
    ],
)
def test_loader_rejects_bad_rows(
    tmp_path: Path, field: str, value: str, msg: str
) -> None:
    m = model()
    row = m.poll(
        now_utc_s=NOW,
        local_offset_s=0,
        connected=True,
        ticks={"US500.cash": tick(5801.25, 5801.75, NOW)},
    )[0]
    parts = row.split(",")
    parts[pq.CSV_COLUMNS.index(field)] = value
    p = tmp_path / "q.csv"
    p.write_text(to_csv([",".join(parts)]))
    res = pq.load_quotes(p)
    assert res.records == []
    assert msg in res.errors[0]


def test_ea_reason_codes_match_python() -> None:
    m = re.search(r"string QuoteRejectReason\(.*?\n  \}", EA_SOURCE, re.DOTALL)
    assert m is not None
    codes = re.findall(r'return "([A-Z_]+)";', m.group(0))
    assert tuple(codes) == pq.REJECT_REASONS


def test_ea_rejects_nonpositive_and_crossed() -> None:
    body = re.search(r"string QuoteRejectReason\(.*?\n  \}", EA_SOURCE, re.DOTALL)
    assert body is not None
    b = body.group(0)
    for cond in (
        "bid <= 0.0",
        "ask <= 0.0",
        "ask < bid",
        "MathIsValidNumber",
        "time_msc <= 0",
    ):
        assert cond in b


# ------------------------------------------------------- CSV / header


def test_header_has_required_columns_in_order() -> None:
    assert pq.CSV_COLUMNS[:12] == (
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
    assert len(set(pq.CSV_COLUMNS)) == len(pq.CSV_COLUMNS)


def test_ea_header_matches_python_schema() -> None:
    m = re.search(r'#define P912_CSV_HEADER "([^"]+)"', EA_SOURCE)
    assert m is not None
    assert tuple(m.group(1).split(",")) == pq.CSV_COLUMNS
    a = re.search(r'#define P912_AUDIT_HEADER "([^"]+)"', EA_SOURCE)
    assert a is not None
    assert tuple(a.group(1).split(",")) == pq.AUDIT_COLUMNS


def test_ea_row_has_one_field_per_column() -> None:
    m = re.search(r"string row = (.*?);\n", EA_SOURCE, re.DOTALL)
    assert m is not None
    expr = m.group(1)
    # Each field is joined with "," (or a literal ending in ","): count separators.
    separators = expr.count('+ ","') + expr.count('"CONNECTED,"')
    assert separators == len(pq.CSV_COLUMNS) - 1


@pytest.mark.parametrize(
    ("raw", "escaped"),
    [
        ("plain", "plain"),
        ("a,b", '"a,b"'),
        ('say "hi"', '"say ""hi"""'),
        ("line\nbreak", '"line\nbreak"'),
        ("", ""),
    ],
)
def test_csv_escaping(raw: str, escaped: str) -> None:
    assert pq.csv_field(raw) == escaped
    if raw:
        parsed = next(csv.reader(io.StringIO(escaped + "\n")))
        assert parsed == [raw]


def test_model_rows_parse_with_csv_module_and_loader(tmp_path: Path) -> None:
    m = model()
    m.poll(
        now_utc_s=NOW,
        local_offset_s=7200,
        connected=True,
        ticks={
            "US500.cash": tick(5801.25, 5801.75, NOW, -250),
            "US100.cash": tick(20100.10, 20101.30, NOW, -900),
        },
    )
    p = tmp_path / "q.csv"
    p.write_bytes(to_csv(m.rows).encode("ascii"))
    res = pq.load_quotes(p)
    assert res.errors == []
    assert {r.symbol for r in res.records} == set(pq.ALLOWED_SYMBOLS)
    summary = pq.summarize(res.records)
    assert summary["US100.cash"]["spread_min"] == "1.20"


def test_loader_accepts_crlf_line_endings(tmp_path: Path) -> None:
    # MQL5 FILE_TXT may write \r\n.
    m = model()
    m.poll(
        now_utc_s=NOW,
        local_offset_s=0,
        connected=True,
        ticks={"US500.cash": tick(5801.25, 5801.75, NOW)},
    )
    p = tmp_path / "q.csv"
    p.write_bytes(to_csv(m.rows).replace("\n", "\r\n").encode("ascii"))
    res = pq.load_quotes(p)
    assert res.errors == [] and len(res.records) == 1


def test_loader_rejects_wrong_header(tmp_path: Path) -> None:
    p = tmp_path / "q.csv"
    p.write_text("timestamp,symbol,bid,ask\n")
    res = pq.load_quotes(p)
    assert res.records == [] and "unexpected header" in res.errors[0]


# ----------------------------------------------------------- timestamps


def test_timestamp_formats() -> None:
    assert pq.iso_utc_seconds(NOW) == "2026-10-12T13:30:00Z"
    assert pq.iso_millis_with_suffix(NOW * 1000 + 7, "Z") == "2026-10-12T13:30:00.007Z"
    assert pq.iso_local_seconds(NOW + 7200, 7200) == "2026-10-12T15:30:00+02:00"
    assert pq.offset_suffix(-5 * 3600 - 1800) == "-05:30"
    assert pq.offset_suffix(0) == "+00:00"


def test_model_row_timestamps_iso8601_and_consistent() -> None:
    m = model()
    row = m.poll(
        now_utc_s=NOW,
        local_offset_s=-4 * 3600,
        connected=True,
        ticks={"US500.cash": tick(5801.25, 5801.75, NOW, -1500)},
    )[0]
    rec = dict(zip(pq.CSV_COLUMNS, row.split(",")))  # noqa: B905
    assert pq.UTC_SECONDS_RE.match(rec["timestamp_utc"])
    assert pq.UTC_MILLIS_RE.match(rec["quote_time_utc"])
    assert pq.LOCAL_SECONDS_RE.match(rec["timestamp_local"])
    assert rec["timestamp_local"] == "2026-10-12T09:30:00-04:00"
    assert rec["quote_time_utc"] == "2026-10-12T13:29:58.500Z"
    assert rec["quote_time_server"] == "2026-10-12T16:29:58.500+03:00"
    assert rec["quote_age_ms"] == "1500"
    assert rec["timestamp_utc_resolution_ms"] == "1000"


def test_round_to_quarter_hour_matches_mql_mathround() -> None:
    assert pq.round_to_quarter_hour(10_799) == 10_800
    assert pq.round_to_quarter_hour(-7_205) == -7_200
    assert pq.round_to_quarter_hour(450) == 900  # half away from zero
    assert pq.round_to_quarter_hour(-450) == -900


# ------------------------------------------- stale / reconnect / dedupe


def test_duplicate_tick_recorded_once() -> None:
    m = model()
    t = {"US500.cash": tick(5801.25, 5801.75, NOW)}
    assert len(m.poll(now_utc_s=NOW, local_offset_s=0, connected=True, ticks=t)) == 1
    assert m.poll(now_utc_s=NOW + 1, local_offset_s=0, connected=True, ticks=t) == []


def test_stale_quote_not_recorded() -> None:
    m = model()
    rows = m.poll(
        now_utc_s=NOW,
        local_offset_s=0,
        connected=True,
        ticks={"US500.cash": tick(5801.25, 5801.75, NOW - 3600)},
    )
    assert rows == []
    assert m.events[-1][0] == "QUOTE_NOT_RECORDED_STALE"


def test_reconnection_creates_no_fabricated_rows() -> None:
    m = model()
    last = {
        "US500.cash": tick(5801.25, 5801.75, NOW),
        "US100.cash": tick(20100.1, 20101.3, NOW),
    }
    assert len(m.poll(now_utc_s=NOW, local_offset_s=0, connected=True, ticks=last)) == 2

    # Disconnected for 5 minutes: the terminal keeps returning the last
    # known quote. Nothing may be written.
    for k in range(1, 300):
        assert (
            m.poll(now_utc_s=NOW + k, local_offset_s=0, connected=False, ticks=last)
            == []
        )

    # Reconnected, but no fresh quote yet: still nothing (no fill/forward-fill).
    assert (
        m.poll(now_utc_s=NOW + 300, local_offset_s=0, connected=True, ticks=last) == []
    )

    # A genuinely new quote arrives for one symbol only: exactly one row.
    fresh = dict(last)
    fresh["US500.cash"] = tick(5802.00, 5802.50, NOW + 300)
    rows = m.poll(now_utc_s=NOW + 300, local_offset_s=0, connected=True, ticks=fresh)
    assert len(rows) == 1 and ",US500.cash,5802.00,5802.50," in rows[0]

    evs = [e[0] for e in m.events]
    assert evs[0] == "CONNECTION_INITIAL_CONNECTED"
    assert "DISCONNECTED" in evs and "RECONNECTED" in evs
    assert len(m.rows) == 3


def test_new_but_old_quote_after_reconnect_is_not_recorded() -> None:
    m = model()
    m.poll(now_utc_s=NOW, local_offset_s=0, connected=False, ticks={})
    # On reconnect the terminal may surface a quote stamped long ago.
    rows = m.poll(
        now_utc_s=NOW + 600,
        local_offset_s=0,
        connected=True,
        ticks={"US100.cash": tick(20100.1, 20101.3, NOW)},
    )
    assert rows == []


def test_ea_does_not_poll_symbols_while_disconnected() -> None:
    poll = re.search(r"void Poll\(\)\n  \{.*?\n  \}", EA_SOURCE, re.DOTALL)
    assert poll is not None
    body = poll.group(0)
    assert re.search(
        r"if\(connected == 1 && ServerAllowed\(\)\)\s*\{\s*for\(.*?\)\s*PollSymbol",
        body,
        re.DOTALL,
    )
    # The only place a row is written is PollSymbol.
    assert EA_CODE.count("FileWriteString(g_csv") == 1


def test_ea_dedupes_and_rejects_stale_before_writing() -> None:
    ps = re.search(r"void PollSymbol\(.*?\n  \}", EA_SOURCE, re.DOTALL)
    assert ps is not None
    b = ps.group(0)
    i_new = b.index("if(!is_new)")
    i_rej = b.index("QuoteRejectReason(")
    i_stale = b.index("age_ms > (long)InpStaleSeconds * 1000")
    i_write = b.index("FileWriteString(g_csv")
    assert i_new < i_rej < i_stale < i_write


# ---------------------------------------------------------- no overwrite


def test_unique_name_never_returns_existing() -> None:
    existing = {"a.csv", "a_1.csv", "a_2.csv"}
    assert pq.unique_name("a", ".csv", existing.__contains__) == "a_3.csv"
    assert pq.unique_name("b", ".csv", existing.__contains__) == "b.csv"
    everything = {"c.csv"} | {f"c_{i}.csv" for i in range(1, 1000)}
    assert pq.unique_name("c", ".csv", everything.__contains__) is None


def test_ea_opens_files_only_via_unique_name() -> None:
    opens = re.findall(r"FileOpen\(([^,]+),([^)]*)\)", EA_CODE)
    assert len(opens) == 1
    name, flags = opens[0]
    assert name.strip() == "opened_name"
    assert "FILE_WRITE" in flags and "FILE_READ" not in flags
    fn = re.search(r"int OpenNewFile\(.*?\n  \}", EA_SOURCE, re.DOTALL)
    assert fn is not None
    assert fn.group(0).index("UniqueFileName(") < fn.group(0).index("FileOpen(")
    un = re.search(r"string UniqueFileName\(.*?\n  \}", EA_SOURCE, re.DOTALL)
    assert un is not None and un.group(0).count("FileIsExist(") == 2
    # Filenames include the per-run session id.
    assert '"p912_quotes_" + g_session_id' in EA_SOURCE
    assert '"p912_audit_" + g_session_id' in EA_SOURCE
    assert "FileDelete" not in EA_CODE and "FileMove" not in EA_CODE


# ------------------------------------------------------ safety / no trade


def test_ea_source_has_no_prohibited_apis() -> None:
    assert pq.scan_mql5_source(EA_SOURCE) == []


def test_ea_raw_text_has_no_trade_identifiers_even_in_comments() -> None:
    for ident in (
        "OrderSend",
        "CTrade",
        "Trade.mqh",
        "PositionClose",
        "MqlTradeRequest",
        "WebRequest",
    ):
        assert ident not in EA_SOURCE


def test_scanner_detects_prohibited_calls() -> None:
    bad = """
    #include <Trade\\Trade.mqh>
    #import "kernel32.dll"
    CTrade trade;
    void f(){ MqlTradeRequest r; MqlTradeResult res; OrderSend(r,res); WebRequest("GET","",0,0,0,0,0);
      AccountInfoString(ACCOUNT_NAME); SymbolSelect("X",true); }
    """
    hits = pq.scan_mql5_source(bad)
    for expected in (
        "CTrade",
        "MqlTradeRequest",
        "OrderSend",
        "WebRequest",
        "SymbolSelect",
        "#import (DLL)",
        "#include",
        "AccountInfoString(ACCOUNT_NAME)",
    ):
        assert expected in hits


def test_scanner_ignores_comments_and_strings() -> None:
    assert (
        pq.scan_mql5_source('// OrderSend\n/* CTrade */\nstring s = "WebRequest";')
        == []
    )


def test_ea_does_not_modify_market_watch_or_global_permissions() -> None:
    assert "SymbolSelect" not in EA_CODE
    assert "TerminalClose" not in EA_CODE
    # Only the recorder's own lock variables are touched.
    gv_names = set(re.findall(r"GlobalVariable\w+\((P912_\w+)", EA_CODE))
    assert gv_names <= {"P912_LOCK_GV", "P912_HB_GV"}


def test_ea_single_instance_lock_is_atomic() -> None:
    assert "GlobalVariableSetOnCondition(P912_LOCK_GV" in EA_CODE
    assert "GlobalVariableTemp(P912_LOCK_GV)" in EA_CODE
    rel = re.search(r"void ReleaseLock\(\).*?\n  \}", EA_SOURCE, re.DOTALL)
    assert rel is not None
    assert "GlobalVariableGet(P912_LOCK_GV) == g_lock_token" in rel.group(0)

"""`marketdata.lse_v3` against a local fake of the LSE Data 3.0 server.
No network, no real key: the fake checks the header, the paths and the
query, and lets each test choose the answer."""

from __future__ import annotations

import hashlib
import json
import threading
from collections.abc import Callable, Iterator
from decimal import Decimal
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

import pytest

from aurum_core.marketdata.lse_v3 import LSEv3Client, LSEv3Error

KEY = "test-key-0123456789abcdef0123456789abcdef"
CSV = b"time,open,high,low,close,volume,trades\n2026-10-01 04:02:00,2650.1,2650.4,2650.0,2650.2,12,7\n"
Route = Callable[[str, dict[str, list[str]]], tuple[int, dict[str, str], bytes]]


class _Server:
    def __init__(self) -> None:
        self.routes: dict[str, Route] = {}
        self.seen: list[tuple[str, str | None]] = []
        outer = self

        class Handler(BaseHTTPRequestHandler):
            def do_GET(self) -> None:
                parts = urlsplit(self.path)
                outer.seen.append((self.path, self.headers.get("X-API-Key")))
                route = outer.routes.get(parts.path)
                if self.headers.get("X-API-Key") != KEY:
                    status, headers, body = (
                        401,
                        {},
                        b'{"code": "key-unknown", "message": "Key not recognised"}',
                    )
                elif route is None:
                    status, headers, body = (
                        404,
                        {},
                        b'{"code": "market-unknown", "message": "no route"}',
                    )
                else:
                    status, headers, body = route(parts.path, parse_qs(parts.query))
                self.send_response(status)
                for k, v in headers.items():
                    self.send_header(k, v)
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def log_message(self, *args: object) -> None:
                pass

        self.httpd = HTTPServer(("127.0.0.1", 0), Handler)
        self.url = f"http://127.0.0.1:{self.httpd.server_port}"
        threading.Thread(target=self.httpd.serve_forever, daemon=True).start()

    def client(self, key: str = KEY) -> LSEv3Client:
        return LSEv3Client(
            key, base_url=self.url, retries=1, poll_seconds=0, sleep_fn=lambda s: None
        )


@pytest.fixture
def server() -> Iterator[_Server]:
    s = _Server()
    yield s
    s.httpd.shutdown()


def _json(
    status: int, value: object, headers: dict[str, str] | None = None
) -> tuple[int, dict[str, str], bytes]:
    return (
        status,
        {"Content-Type": "application/json", **(headers or {})},
        json.dumps(value).encode(),
    )


def test_key_travels_only_in_the_header(server: _Server) -> None:
    server.routes["/v3/health"] = lambda p, q: _json(
        200, {"version": "3.0", "markets": 11}
    )
    assert server.client().health()["version"] == "3.0"
    path, header = server.seen[-1]
    assert header == KEY and KEY not in path


def test_unknown_key_maps_to_code_and_action_without_leaking_the_key(
    server: _Server,
) -> None:
    server.routes["/v3/usage"] = lambda p, q: _json(200, {})
    with pytest.raises(LSEv3Error) as info:
        server.client("wrong-key-0000000000000000000000000000").usage()
    err = info.value
    assert (err.status, err.code) == (401, "key-unknown")
    assert "Create a new key" in err.action
    assert "wrong-key" not in str(err) and KEY not in str(err)


def test_usage_drops_any_key_field(server: _Server) -> None:
    server.routes["/v3/usage"] = lambda p, q: _json(
        200, {"key": "kid-123", "plan": "free", "markets": ["forex"]}
    )
    usage = server.client().usage()
    assert "key" not in usage and usage["plan"] == "free"


def test_plan_refusal_carries_the_required_plan(server: _Server) -> None:
    server.routes["/v3/export"] = lambda p, q: _json(
        403,
        {
            "code": "plan-required",
            "message": "CME is a paid feed",
            "required_plan": {"name": "CME Group Lite"},
        },
    )
    with pytest.raises(LSEv3Error) as info:
        server.client().export_candles(
            "cme", "NQ", "5m", "2026-01-01", "2026-01-31", Path("/nonexistent/x.csv")
        )
    assert info.value.code == "plan-required"
    assert info.value.required_plan == {"name": "CME Group Lite"}


def test_immediate_export_is_checked_and_placed(
    server: _Server, tmp_path: Path
) -> None:
    digest = hashlib.sha256(CSV).hexdigest()

    def export(p: str, q: dict[str, list[str]]) -> tuple[int, dict[str, str], bytes]:
        assert (
            q["data"] == ["candles"]
            and q["format"] == ["csv"]
            and q["symbol"] == ["XAU_USD"]
        )
        return (
            200,
            {
                "Content-Type": "text/csv",
                "x-checksum-sha256": digest,
                "x-export-job": "ab" * 16,
            },
            CSV,
        )

    server.routes["/v3/export"] = export
    out = tmp_path / "gold.csv"
    result = server.client().export_candles(
        "commodities", "XAU_USD", "5m", "2026-10-01", "2026-10-02", out
    )
    assert (
        out.read_bytes() == CSV and result.checksum_verified and result.sha256 == digest
    )


def test_checksum_mismatch_leaves_no_file(server: _Server, tmp_path: Path) -> None:
    server.routes["/v3/export"] = lambda p, q: (
        200,
        {"Content-Type": "text/csv", "x-checksum-sha256": "0" * 64},
        CSV,
    )
    out = tmp_path / "gold.csv"
    with pytest.raises(LSEv3Error, match="checksum-mismatch"):
        server.client().export_candles(
            "commodities", "XAU_USD", "5m", "2026-10-01", "2026-10-02", out
        )
    assert not out.exists()


def test_prepared_job_is_polled_then_fetched(server: _Server, tmp_path: Path) -> None:
    job = "cd" * 16
    digest = hashlib.sha256(CSV).hexdigest()
    states = iter(["queued", "building", "ready"])
    server.routes["/v3/export"] = lambda p, q: _json(202, {"job_id": job})
    server.routes[f"/v3/jobs/{job}"] = lambda p, q: _json(
        200, {"status": next(states), "checksum": digest, "bytes": len(CSV)}
    )
    server.routes[f"/v3/jobs/{job}/file"] = lambda p, q: (
        200,
        {"Content-Type": "text/csv"},
        CSV,
    )
    out = tmp_path / "gold.csv"
    result = server.client().export_candles(
        "commodities", "XAU_USD", "1m", "2022-01-01", "2026-10-01", out
    )
    assert result.job_id == job and out.read_bytes() == CSV


def test_download_address_off_origin_is_refused(
    server: _Server, tmp_path: Path
) -> None:
    job = "ef" * 16
    server.routes["/v3/export"] = lambda p, q: _json(202, {"job_id": job})
    server.routes[f"/v3/jobs/{job}"] = lambda p, q: _json(
        200,
        {
            "status": "ready",
            "checksum": "a" * 64,
            "bytes": 1,
            "download_url": "https://elsewhere.example/f",
        },
    )
    with pytest.raises(LSEv3Error, match="invalid-origin"):
        server.client().export_candles(
            "commodities",
            "XAU_USD",
            "1m",
            "2022-01-01",
            "2022-02-01",
            tmp_path / "x.csv",
        )


def test_redirects_are_not_followed(server: _Server) -> None:
    server.routes["/v3/health"] = lambda p, q: (
        302,
        {"Location": "https://elsewhere.example/"},
        b"",
    )
    with pytest.raises(LSEv3Error) as info:
        server.client().health()
    assert info.value.status == 302


def test_rate_limit_is_retried_then_reported(server: _Server) -> None:
    calls = {"n": 0}

    def limited(p: str, q: dict[str, list[str]]) -> tuple[int, dict[str, str], bytes]:
        calls["n"] += 1
        return _json(
            429,
            {"code": "calls-exhausted", "message": "slow down"},
            {"Retry-After": "1"},
        )

    server.routes["/v3/markets"] = limited
    with pytest.raises(LSEv3Error, match="calls-exhausted"):
        server.client().markets()
    assert calls["n"] == 2  # one retry (retries=1), then the refusal surfaces


# --- scripts/lse_v3_sync.py end to end against the fake server -------------
def _sync_module():  # type: ignore[no-untyped-def]
    import importlib.util

    path = Path(__file__).resolve().parents[1] / "scripts" / "lse_v3_sync.py"
    spec = importlib.util.spec_from_file_location("lse_v3_sync", path)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _gold_csv(days: int = 3, *, noisy: bool = True) -> bytes:
    from datetime import datetime, timedelta

    lines = ["time,open,high,low,close,volume,trades"]
    t = datetime(2026, 10, 5, 0, 0)  # a Monday
    price = 2650.0
    for i in range(days * 288):
        o = price
        c = o + (0.1 if i % 3 else -0.2)
        h, lo = max(o, c) + 0.05, min(o, c) - 0.05
        cells = [f"{o:.3f}", f"{h:.3f}", f"{lo:.3f}", f"{c:.3f}"]
        if noisy and i % 7 == 0:
            cells[0] = str(
                Decimal(cells[0]) - Decimal("5e-13")
            )  # e.g. 2650.0999999999995
        lines.append(
            f"{(t + timedelta(minutes=5 * i)):%Y-%m-%d %H:%M:%S},"
            + ",".join(cells)
            + ",10,4"
        )
        price = c
    return ("\n".join(lines) + "\n").encode()


def test_sync_builds_an_audited_real_market_dataset(
    server: _Server,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    import argparse

    body = _gold_csv()
    digest = hashlib.sha256(body).hexdigest()
    server.routes["/v3/estimate"] = lambda p, q: _json(
        200, {"rows": 864, "bytes": len(body), "mode": "stream"}
    )
    server.routes["/v3/export"] = lambda p, q: (
        200,
        {"Content-Type": "text/csv", "x-checksum-sha256": digest},
        body,
    )
    monkeypatch.setenv("AURUM_MARKETDATA_LSE_API_KEY", KEY)
    monkeypatch.chdir(tmp_path)
    mod = _sync_module()
    args = argparse.Namespace(
        base_url=server.url,
        market="commodities",
        symbol="XAU_USD",
        instrument="XAU/USD",
        timeframe=["5m"],
        start="2026-10-05",
        end="2026-10-07",
        licence="test licence",
        data_dir=str(tmp_path / "data"),
        max_gib=1.0,
        summary_out=None,
    )
    assert mod.sync(args) == 0
    datasets = sorted((tmp_path / "data").glob("xauusd_5m_lse_*.csv"))
    assert len(datasets) == 1
    manifest = json.loads(Path(str(datasets[0]) + ".manifest.json").read_text())
    assert (
        manifest["source_origin"] == "real_market"
        and manifest["provider"] == "london_strategic_edge"
    )
    assert (
        manifest["extra"]["vendor_normalization"] == "LSE_XAU_USD_ROUND_HALF_UP_3DP_v1"
    )
    assert int(manifest["extra"]["vendor_values_with_float_noise"]) > 0
    assert manifest["certification_status"] == "LSE_V3_SHA256_VERIFIED"
    assert manifest["price_decimals"] == 3  # noise removed, tick preserved
    first_bar = datasets[0].read_text().splitlines()[1]
    assert first_bar.startswith("2026-10-05T00:00:00+00:00,")
    assert (tmp_path / "data" / "lse_raw").is_dir()  # raw vendor file kept unchanged
    assert KEY not in capsys.readouterr().out
    # Datasets are immutable: a second identical sync refuses to overwrite.
    with pytest.raises(SystemExit, match="immutable"):
        mod.sync(args)


def test_sync_refuses_genuine_extra_precision(
    server: _Server, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import argparse

    body = b"time,open,high,low,close,volume,trades\n2026-10-05 00:00:00,2650.1234,2650.5,2650.0,2650.2,1,1\n"
    server.routes["/v3/estimate"] = lambda p, q: _json(
        200, {"rows": 1, "bytes": len(body)}
    )
    server.routes["/v3/export"] = lambda p, q: (200, {"Content-Type": "text/csv"}, body)
    monkeypatch.setenv("AURUM_MARKETDATA_LSE_API_KEY", KEY)
    monkeypatch.chdir(tmp_path)
    args = argparse.Namespace(
        base_url=server.url,
        market="commodities",
        symbol="XAU_USD",
        instrument="XAU/USD",
        timeframe=["5m"],
        start="2026-10-05",
        end="2026-10-05",
        licence="t",
        data_dir=str(tmp_path / "data"),
        max_gib=1.0,
        summary_out=None,
    )
    with pytest.raises(SystemExit, match="genuine precision"):
        _sync_module().sync(args)
    assert not list((tmp_path / "data").glob("xauusd_*.csv"))


def test_diagnose_reports_plan_and_gold_candidates_without_the_key(
    server: _Server,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    import argparse

    server.routes["/v3/health"] = lambda p, q: _json(200, {"version": "3.0"})
    server.routes["/v3/usage"] = lambda p, q: _json(
        200, {"key": "kid", "plan": "free", "markets": ["commodities", "forex"]}
    )
    server.routes["/v3/markets"] = lambda p, q: _json(
        200,
        {
            "markets": [
                {
                    "folder": "commodities",
                    "capabilities": {"candles": True, "quotes": False},
                }
            ]
        },
    )
    server.routes["/v3/pairs"] = lambda p, q: _json(
        200, {"pairs": [{"symbol": "XAU_USD", "name": "XAU/USD"}], "total": 1}
    )
    monkeypatch.setenv("AURUM_MARKETDATA_LSE_API_KEY", KEY)
    monkeypatch.chdir(tmp_path)
    out = tmp_path / "diag.json"
    code = _sync_module().diagnose(
        argparse.Namespace(base_url=server.url, out=str(out), find=["commodities:XAU"])
    )
    report = json.loads(out.read_text())
    assert code == 0 and report["verdict"].startswith("CONNECTED")
    assert report["usage"]["plan"] == "free" and "key" not in report["usage"]
    assert any(c.get("symbol") == "XAU_USD" for c in report["instrument_candidates"])
    assert report["key_sources"][0] == {
        "variable": "AURUM_MARKETDATA_LSE_API_KEY",
        "present": True,
        "where": "environment",
        "length": len(KEY),
    }
    printed = capsys.readouterr().out
    assert KEY not in printed and KEY not in out.read_text()


def test_diagnose_names_the_fix_for_an_unknown_key(
    server: _Server, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import argparse

    server.routes["/v3/health"] = lambda p, q: _json(200, {"version": "3.0"})
    monkeypatch.setenv(
        "AURUM_MARKETDATA_LSE_API_KEY", "not-the-key-000000000000000000000000"
    )
    monkeypatch.chdir(tmp_path)
    out = tmp_path / "diag.json"
    code = _sync_module().diagnose(
        argparse.Namespace(base_url=server.url, out=str(out), find=["commodities:XAU"])
    )
    report = json.loads(out.read_text())
    assert (
        code == 1
        and "key-unknown" in report["verdict"]
        and "Create a new key" in report["verdict"]
    )

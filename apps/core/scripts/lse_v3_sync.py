#!/usr/bin/env python3
"""LSE Data 3.0 -> Strategy Lab datasets, directly from the vendor.

    cd apps/core
    .venv/bin/python scripts/lse_v3_sync.py diagnose --out ~/Aurum-Research/evidence/lse_diagnose.json
    .venv/bin/python scripts/lse_v3_sync.py sync --market commodities --symbol XAU_USD \\
        --timeframe 5m --timeframe 1m --start 2022-01-01 \\
        --licence "LSE Data terms (owner account)" --data-dir ~/Aurum-Research/data

`diagnose` answers, without printing the key: which variable supplies it;
whether the data server is up; what the key's plan allows (`/v3/usage`:
plan, markets, levels, history depth, weekly allowance); which markets are
served and with which capabilities (candles, quotes, trades, book); and
which instrument codes match gold (P836) and NQ/ES (P836-ORB). Every refusal is shown with the
vendor's code and the action that resolves it.

`sync` downloads candles year by year through `/v3/export` (CSV, size and
SHA-256 checked), keeps each raw file unchanged under `<data-dir>/lse_raw/`,
writes one Strategy Lab dataset per timeframe with a provenance manifest,
and audits it. Each run writes new, dated files; a dataset already used by
experiments is never rewritten (its fingerprint pins it).

Never fabricates: no volume is claimed (LSE does not document what
`volume`/`trades` mean for forex/commodities; the raw files keep them), no
bid/ask is inferred, and nothing is purchased or subscribed. The one
correction applied is ADR-0024's XAU/USD 3-decimal rounding, and only when
every affected value demonstrably carries float noise around an exact
3-decimal tick; it is recorded in the manifest.
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import sys
from datetime import UTC, date, datetime, timedelta
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from aurum_core.marketdata._lse_http import LSE_XAU_USD_NORMALIZATION_VERSION
from aurum_core.marketdata.lse_v3 import BASE_URL, LSEv3Client, LSEv3Error
from aurum_core.strategy_lab.data.bars import load_csv
from aurum_core.strategy_lab.data.manifest import DatasetManifest, write_manifest
from aurum_core.strategy_lab.data.profile import coverage_profile, execution_limitations
from aurum_core.strategy_lab.data.quality import audit

TF_SECONDS = {"1m": 60, "5m": 300, "15m": 900, "30m": 1800, "1h": 3600, "4h": 14400}
KEY_VARIABLES = ("AURUM_MARKETDATA_LSE_API_KEY", "LSE_API_KEY")
NOISE_TOLERANCE = Decimal("1e-9")
_XAU = Decimal("0.001")


# --------------------------------------------------------------------- key
def resolve_key() -> tuple[str | None, list[dict[str, object]]]:
    """The key and a report of where it came from (names and lengths
    only). Aurum's own setting wins; `LSE_API_KEY` (the vendor SDK's name)
    is the fallback. `apps/core/.env` is read the way `common.config` does."""
    env_file: dict[str, str] = {}
    dot_env = Path(".env")
    if dot_env.is_file():
        for line in dot_env.read_text(encoding="utf-8").splitlines():
            if "=" in line and not line.lstrip().startswith("#"):
                k, _, v = line.partition("=")
                env_file[k.strip()] = v.strip().strip('"').strip("'")
    report: list[dict[str, object]] = []
    chosen: str | None = None
    for name in KEY_VARIABLES:
        value = os.environ.get(name) or env_file.get(name)
        where = (
            "environment"
            if os.environ.get(name)
            else (".env" if env_file.get(name) else None)
        )
        report.append(
            {
                "variable": name,
                "present": bool(value),
                "where": where,
                "length": len(value or ""),
            }
        )
        if value and chosen is None:
            chosen = value.strip()
    values = {os.environ.get(n) or env_file.get(n) for n in KEY_VARIABLES} - {None, ""}
    if len(values) > 1:
        report.append(
            {
                "warning": "both variables are set to DIFFERENT keys; the first listed is used"
            }
        )
    return chosen, report


def _err(e: LSEv3Error) -> dict[str, object]:
    return {
        "status": e.status,
        "code": e.code,
        "message": str(e),
        "action": e.action,
        "required_plan": e.required_plan,
    }


# --------------------------------------------------------------- diagnose
def diagnose(args: argparse.Namespace) -> int:
    key, sources = resolve_key()
    out: dict[str, Any] = {
        "base_url": args.base_url,
        "key_sources": sources,
        "checked_utc": datetime.now(UTC).isoformat(),
    }
    if key is None:
        out["verdict"] = (
            "NO KEY: set AURUM_MARKETDATA_LSE_API_KEY in the environment or apps/core/.env"
        )
        _emit(out, args.out)
        return 2
    client = LSEv3Client(key, base_url=args.base_url)
    steps: list[tuple[str, Any]] = [
        ("health", client.health),
        ("usage", client.usage),
        ("markets", client.markets),
    ]
    for name, call in steps:
        try:
            out[name] = call()
        except LSEv3Error as e:
            out[name] = {"error": _err(e)}
    if isinstance(out.get("markets"), list):
        out["markets"] = [
            {
                k: m.get(k)
                for k in (
                    "folder",
                    "name",
                    "open",
                    "allowed",
                    "paid",
                    "capabilities",
                    "levels",
                )
                if k in m
            }
            for m in out["markets"]
        ]
    found: list[dict[str, Any]] = []
    for spec in args.find:
        market, _, q = spec.partition(":")
        try:
            rows = client.pairs(market, q=q, limit=20)
            if not rows:
                found.append({"market": market, "query": q, "matches": 0})
            for row in rows:
                found.append(
                    {"market": market, "query": q}
                    | {
                        k: row.get(k)
                        for k in (
                            "symbol",
                            "name",
                            "pair_id",
                            "type",
                            "first",
                            "last",
                            "product",
                            "expiry",
                        )
                        if k in row
                    }
                )
        except LSEv3Error as e:
            found.append({"market": market, "query": q, "error": _err(e)})
    out["instrument_candidates"] = found
    failures = [
        v["error"] for v in out.values() if isinstance(v, dict) and "error" in v
    ]
    if not failures:
        out["verdict"] = (
            "CONNECTED: key accepted; see usage for plan limits and instrument_candidates for symbols"
        )
        code = 0
    else:
        first = failures[0]
        out["verdict"] = (
            f"BLOCKED at {first['code']}: {first['action'] or first['message']}"
        )
        code = 1
    _emit(out, args.out)
    return code


def _emit(payload: dict[str, Any], out: str | None) -> None:
    text = json.dumps(payload, indent=1, default=str)
    print(text)
    if out:
        path = Path(out).expanduser()
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")


# ------------------------------------------------------------------- sync
def _year_chunks(start: date, end: date) -> list[tuple[date, date]]:
    chunks = []
    cursor = start
    while cursor <= end:
        last = min(date(cursor.year, 12, 31), end)
        chunks.append((cursor, last))
        cursor = last + timedelta(days=1)
    return chunks


def _read_raw(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    if rows and not {"time", "open", "high", "low", "close"} <= set(rows[0]):
        raise SystemExit(
            f"{path.name}: unexpected columns {sorted(rows[0])}; expected time/open/high/low/close"
        )
    return rows


def _xau_normalise(
    rows: list[dict[str, str]]
) -> tuple[list[dict[str, str]], dict[str, str]]:
    """ADR-0024: apply 3-decimal ROUND_HALF_UP only if every value with more
    than 3 decimals sits within 1e-9 of a 3-decimal tick (float noise).
    Any other excess precision is real information: stop and report."""
    noisy = 0
    total = 0
    out = []
    for row in rows:
        new = dict(row)
        for col in ("open", "high", "low", "close"):
            value = Decimal(row[col])
            total += 1
            exponent = value.as_tuple().exponent
            if isinstance(exponent, int) and exponent < -3:
                rounded = value.quantize(_XAU, rounding=ROUND_HALF_UP)
                if abs(rounded - value) > NOISE_TOLERANCE:
                    raise SystemExit(
                        f"{col}={row[col]} at {row['time']} has genuine precision beyond 3 decimals; "
                        "the ADR-0024 correction does not apply. Stopping without writing a dataset."
                    )
                new[col] = str(rounded)
                noisy += 1
        out.append(new)
    meta = {
        "vendor_values_checked": str(total),
        "vendor_values_with_float_noise": str(noisy),
    }
    if noisy:
        meta["vendor_normalization"] = LSE_XAU_USD_NORMALIZATION_VERSION
    return out, meta


def sync(args: argparse.Namespace) -> int:
    key, sources = resolve_key()
    if key is None:
        print(json.dumps({"key_sources": sources}, indent=1))
        print(
            "NO KEY: set AURUM_MARKETDATA_LSE_API_KEY (environment or apps/core/.env).",
            file=sys.stderr,
        )
        return 2
    client = LSEv3Client(key, base_url=args.base_url)
    data_dir = Path(args.data_dir).expanduser()
    raw_dir = data_dir / "lse_raw"
    start = date.fromisoformat(args.start)
    end = (
        date.fromisoformat(args.end)
        if args.end
        else (datetime.now(UTC).date() - timedelta(days=1))
    )
    instrument = args.instrument
    label = instrument.replace("/", "").lower()
    summary: list[dict[str, Any]] = []
    for tf in args.timeframe:
        if tf not in TF_SECONDS:
            raise SystemExit(
                f"timeframe {tf!r} not supported by the lab (choose from {sorted(TF_SECONDS)})"
            )
        chunks = _year_chunks(start, end)
        try:
            estimates = [
                client.estimate(
                    args.market, args.symbol, tf, a.isoformat(), b.isoformat()
                )
                for a, b in chunks
            ]
        except LSEv3Error as e:
            print(json.dumps(_err(e), indent=1, default=str), file=sys.stderr)
            return 1
        total_bytes = sum(int(e.get("bytes") or 0) for e in estimates)
        total_rows = sum(int(e.get("rows") or 0) for e in estimates)
        print(
            f"{tf}: estimate {total_rows} rows, {total_bytes / 2**20:.1f} MiB over {len(chunks)} yearly files"
        )
        if total_bytes > args.max_gib * 2**30:
            print(
                f"  exceeds --max-gib {args.max_gib}; raise it deliberately (free plan: 12.5 GiB/week)",
                file=sys.stderr,
            )
            return 1
        rows: list[dict[str, str]] = []
        lineage = []
        for a, b in chunks:
            dest = raw_dir / f"{args.symbol}_{args.market}_{tf}_{a}_{b}.csv"
            try:
                result = client.export_candles(
                    args.market, args.symbol, tf, a.isoformat(), b.isoformat(), dest
                )
            except LSEv3Error as e:
                if e.code == "data-unavailable" and e.status == 404:
                    print(f"  {a}..{b}: no rows stored (404 data-unavailable)")
                    continue
                print(json.dumps(_err(e), indent=1, default=str), file=sys.stderr)
                return 1
            chunk_rows = _read_raw(dest)
            rows.extend(chunk_rows)
            lineage.append(
                f"{dest.name} sha256={result.sha256} verified={result.checksum_verified} rows={len(chunk_rows)}"
            )
            print(
                f"  {a}..{b}: {len(chunk_rows)} rows, sha256 {result.sha256[:12]}… (server checksum {'matched' if result.checksum_verified else 'not supplied'})"
            )
        if not rows:
            print(f"{tf}: nothing downloaded")
            continue
        extra: dict[str, str] = {
            "lse_market": args.market,
            "lse_symbol": args.symbol,
            "lse_api": f"{args.base_url}/v3/export",
        }
        if instrument == "XAU/USD":
            rows, meta = _xau_normalise(rows)
            extra.update(meta)
        rows.sort(key=lambda r: r["time"])
        dedup: list[dict[str, str]] = []
        for row in rows:
            if dedup and dedup[-1]["time"] == row["time"]:
                if dedup[-1] != row:
                    raise SystemExit(
                        f"conflicting duplicate bars at {row['time']}; stopping"
                    )
                continue
            dedup.append(row)
        first, last = dedup[0]["time"][:10], dedup[-1]["time"][:10]
        out = data_dir / f"{label}_{tf}_lse_{first}_{last}.csv"
        if out.exists():
            raise SystemExit(
                f"{out} already exists; datasets are immutable — move it or change the range"
            )
        with out.open("w", newline="", encoding="utf-8") as fh:
            w = csv.writer(fh)
            w.writerow(["open_time", "open", "high", "low", "close", "volume"])
            for row in dedup:
                # LSE documents candle times as UTC "YYYY-MM-DD HH:MM:SS"; the
                # lab refuses naive times, so UTC is declared explicitly here.
                w.writerow(
                    [
                        row["time"].replace(" ", "T") + "+00:00",
                        row["open"],
                        row["high"],
                        row["low"],
                        row["close"],
                        "",
                    ]
                )
        bars = load_csv(
            out,
            instrument=instrument,
            contract_type="spot",
            timeframe_seconds=TF_SECONDS[tf],
            volume_type="none",
            allow_missing_volume=True,
        )
        manifest = write_manifest(
            out,
            bars,
            DatasetManifest(
                dataset_id=f"lse3-{args.symbol}-{tf}-{first}-{last}",
                instrument=instrument,
                contract_type="spot",
                provider="london_strategic_edge",
                source_origin="real_market",
                timeframe_seconds=TF_SECONDS[tf],
                data_level=bars.data_level,
                volume_type="none",
                file=out.name,
                file_format="csv",
                source_timezone="UTC",
                roll_method=None,
                licence=args.licence,
                lineage="LSE Data 3.0 /v3/export (scripts/lse_v3_sync.py): "
                + "; ".join(lineage),
                certification_status=(
                    "LSE_V3_SHA256_VERIFIED"
                    if all("verified=True" in x for x in lineage)
                    else "LSE_V3_SIZE_CHECKED"
                ),
                extra=extra,
                notes="volume/trades kept in lse_raw/ only: their meaning for this market is undocumented by LSE",
            ),
        )
        report = audit(bars, manifest)
        cov = coverage_profile(bars)
        item = {
            "timeframe": tf,
            "file": str(out),
            "bars": len(bars),
            "first": cov["first_open_utc"],
            "last": cov["last_open_utc"],
            "fingerprint": manifest.fingerprint,
            "quality": report.status,
            "failures": report.failures,
            "warnings": report.warnings,
            "missing_share": cov["missing_share"],
            "bars_outside_calendar": cov["bars_outside_calendar"],
            "normalisation": extra.get("vendor_normalization"),
            "limitations": execution_limitations(bars, manifest),
        }
        summary.append(item)
        print(json.dumps(item, indent=1, default=str))
    if args.summary_out:
        Path(args.summary_out).expanduser().write_text(
            json.dumps(summary, indent=1, default=str), encoding="utf-8"
        )
    return 1 if any(s["quality"] == "FAIL" for s in summary) else 0


def main() -> int:
    ap = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    ap.add_argument("--base-url", default=BASE_URL)
    sub = ap.add_subparsers(dest="cmd", required=True)
    d = sub.add_parser("diagnose")
    d.add_argument("--out")
    d.add_argument(
        "--find",
        nargs="+",
        default=[
            "commodities:XAU",
            "forex:XAU",
            "futures:NQ",
            "futures:ES",
            "cme:NQ",
            "cme:ES",
        ],
        help="MARKET:QUERY pairs searched in /v3/pairs (gold for P836, NQ/ES for P836-ORB)",
    )
    d.set_defaults(fn=diagnose)
    s = sub.add_parser("sync")
    s.add_argument(
        "--market",
        required=True,
        help="e.g. commodities (from `diagnose` instrument_candidates)",
    )
    s.add_argument(
        "--symbol",
        required=True,
        help="LSE code, e.g. XAU_USD (from `diagnose`, never guessed)",
    )
    s.add_argument(
        "--instrument", default="XAU/USD", help="Aurum's canonical name for the dataset"
    )
    s.add_argument("--timeframe", action="append", required=True)
    s.add_argument("--start", required=True, help="YYYY-MM-DD (inclusive)")
    s.add_argument("--end", help="YYYY-MM-DD (inclusive); default yesterday UTC")
    s.add_argument("--licence", required=True)
    s.add_argument("--data-dir", required=True)
    s.add_argument("--max-gib", type=float, default=4.0)
    s.add_argument("--summary-out")
    s.set_defaults(fn=sync)
    args = ap.parse_args()
    return int(args.fn(args))


if __name__ == "__main__":
    sys.exit(main())

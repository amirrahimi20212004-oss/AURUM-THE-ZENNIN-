"""M107 Phase 2 — information source adapters, L0 to L3.

Four layers, following `docs/04` and `docs/18`:

* **L0 raw** — the vendor payload exactly as received, untouched.
* **L1 normalised** — one `(date, value)` per series, with vendor-specific
  string forms parsed into exact `Decimal`. This is where `"$5.78B"` and
  `"4.7%"` become numbers, and where a value that cannot be parsed is
  dropped with a reason rather than coerced to zero.
* **L2 feature views** — series aligned to a target instrument's trading
  calendar, **by date, never by index**. Two series trade on different
  calendars, and zipping them positionally compares a Monday against a
  Saturday. M105 was caught by exactly that and it is not repeated here.
* **L3 forecast features** — the quantities a forecast could condition on:
  a curve slope, a spread, a standardised surprise, a flow imbalance.

**No signals.** Nothing here decides anything or forecasts anything. An L3
feature is a number attached to a date, and whether it carries information
is what `feature.information_value` is for.
"""

from __future__ import annotations

import json
import os
import re
import urllib.parse
import urllib.request
from dataclasses import dataclass
from datetime import UTC, datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path

BASE = "https://api.londonstrategicedge.com/vault"
UA = "aurum-core-m107-adapters/1.0 (+internal, historical-only)"

_SUFFIX = {
    "K": Decimal(10**3),
    "M": Decimal(10**6),
    "B": Decimal(10**9),
    "T": Decimal(10**12),
}


def api_key() -> str:
    key = os.environ.get("AURUM_MARKETDATA_LSE_API_KEY")
    if key:
        return key
    env = Path(__file__).resolve().parents[3] / ".env"
    for line in env.read_text().splitlines():
        if line.startswith("AURUM_MARKETDATA_LSE_API_KEY="):
            return line.split("=", 1)[1].strip().strip("\"'")
    raise SystemExit("AURUM_MARKETDATA_LSE_API_KEY not set")


def fetch(key: str, path: str, **params: object) -> list[dict[str, object]]:
    """L0 — the vendor payload, unmodified."""
    url = f"{BASE}{path}"
    if params:
        url += "?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={"X-API-Key": key, "User-Agent": UA})
    with urllib.request.urlopen(req, timeout=180) as resp:
        payload = json.loads(resp.read())
    if isinstance(payload, dict):
        payload = payload.get("data") or payload.get("rows") or []
    return list(payload)


# ------------------------------------------------------------------- L1 ---


def parse_numeric(raw: object) -> Decimal | None:
    """Parse a vendor value string into an exact Decimal, or `None`.

    Handles the forms the economic calendar actually uses: `"$5.78B"`,
    `"4.7%"`, `"-1.2"`, `"1,234"`, `"●"`. **Returns `None` rather than 0 for
    anything unparseable** — a zero would be indistinguishable from a real
    reading of zero, and would silently enter a surprise calculation as a
    consensus the market never held.
    """
    if raw is None:
        return None
    if isinstance(raw, (int, float, Decimal)):
        return Decimal(str(raw))
    text = str(raw).strip().replace(",", "").replace("%", "")
    if not text or text in {"-", "\u2013", "\u2014"}:  # hyphen, en dash, em dash
        return None
    multiplier = Decimal(1)
    match = re.match(r"^([^\d\-+.]*)(-?\+?[\d.]+)\s*([KMBT]?)$", text)
    if match is None:
        return None
    _prefix, digits, suffix = match.groups()
    if suffix:
        multiplier = _SUFFIX[suffix]
    try:
        return Decimal(digits) * multiplier
    except InvalidOperation:
        return None


@dataclass(frozen=True, slots=True)
class Point:
    """One L1 observation: a date, a value, and when it became knowable."""

    date: str
    value: Decimal
    knowable_at: str
    """For a market series this is the observation date. For a release it
    is the publication date, which can be weeks later — and using the
    period end instead is the easiest way to leak the future into a
    feature."""


def normalise_series(rows: list[dict[str, object]]) -> list[Point]:
    """L1 for `/series` payloads: `{date, symbol, value}`."""
    out: list[Point] = []
    for row in rows:
        value = parse_numeric(row.get("value"))
        date = str(row.get("date") or "")[:10]
        if value is None or not date:
            continue
        out.append(Point(date=date, value=value, knowable_at=date))
    return sorted(out, key=lambda p: p.date)


def normalise_calendar(rows: list[dict[str, object]], *, region: str) -> list[Point]:
    """L1 for the economic calendar: a **standardised surprise** per event.

    `surprise = (actual - consensus) / |consensus|`, which makes releases of
    different units comparable. An event with no consensus produces nothing:
    there is no surprise without a prior expectation, and treating a missing
    consensus as zero would turn every unexpected release into a maximal
    one.
    """
    out: list[Point] = []
    for row in rows:
        if str(row.get("region_code") or "") != region:
            continue
        actual = parse_numeric(row.get("actual"))
        consensus = parse_numeric(row.get("consensus"))
        if actual is None or consensus is None or consensus == 0:
            continue
        date = str(row.get("date") or "")[:10]
        if not date:
            continue
        out.append(
            Point(
                date=date,
                value=(actual - consensus) / abs(consensus),
                knowable_at=date,
            )
        )
    return sorted(out, key=lambda p: p.date)


def normalise_insider(
    rows: list[dict[str, object]], *, symbol: str | None = None
) -> list[Point]:
    """L1 for insider trades: net acquired-minus-disposed value per day.

    **Dated by `filing_date`, never `transaction_date`.** An insider's trade
    is not public information until it is filed, and the gap between the two
    runs to days. Using the transaction date would place the market's
    reaction before the market could have known — the exact leak
    `Point.knowable_at` exists to prevent.

    The endpoint serves a **union of two datasets**, distinguished by
    `trade_type`: SEC Form 4 corporate filings and congressional
    disclosures, which carry different fields entirely (`district`,
    `office`, `capital_gains_over_200`). Only `insider` rows are taken here;
    the congressional rows are a different population and would be a
    different feature.
    """
    by_date: dict[str, Decimal] = {}
    for row in rows:
        if str(row.get("trade_type") or "") != "insider":
            continue
        if symbol is not None and str(row.get("symbol") or "") != symbol:
            continue
        filed = str(row.get("filing_date") or "")[:10]
        if not filed:
            continue
        units = parse_numeric(row.get("securities_transacted"))
        price = parse_numeric(row.get("price"))
        if units is None:
            continue
        value = units * price if price else units
        disposed = str(row.get("acquisition_or_disposition") or "").upper() == "D"
        by_date[filed] = by_date.get(filed, Decimal(0)) + (
            -value if disposed else value
        )
    return [Point(date=d, value=v, knowable_at=d) for d, v in sorted(by_date.items())]


def normalise_options_flow(rows: list[dict[str, object]]) -> list[Point]:
    """L1 for options flow: call-minus-put premium share per day.

    `(call premium - put premium) / total premium`, bounded in [-1, 1] and
    free of the overall activity level — so a quiet day and a busy day with
    the same imbalance read the same, which is the quantity of interest.
    """
    calls: dict[str, Decimal] = {}
    puts: dict[str, Decimal] = {}
    for row in rows:
        ts = str(row.get("ts") or "")[:10]
        premium = parse_numeric(row.get("premium"))
        if not ts or premium is None:
            continue
        kind = str(row.get("contract_type") or "").lower()
        if kind.startswith("c"):
            calls[ts] = calls.get(ts, Decimal(0)) + premium
        elif kind.startswith("p"):
            puts[ts] = puts.get(ts, Decimal(0)) + premium
    out: list[Point] = []
    for date in sorted(set(calls) | set(puts)):
        c, p = calls.get(date, Decimal(0)), puts.get(date, Decimal(0))
        total = c + p
        if total <= 0:
            continue
        out.append(Point(date=date, value=(c - p) / total, knowable_at=date))
    return out


# ------------------------------------------------------------------- L2 ---


def align_to_calendar(points: list[Point], dates: list[str]) -> dict[str, Decimal]:
    """L2 — carry each value forward to the target's trading days.

    **Forward only.** A value known on day `d` applies to every trading day
    from `d` until the next observation; it never applies to a day before
    `d`. That asymmetry is the whole point: a weekly series filled backward
    would place Friday's reading on Monday.
    """
    by_date = {p.knowable_at: p.value for p in points}
    out: dict[str, Decimal] = {}
    current: Decimal | None = None
    for date in sorted(dates):
        if date in by_date:
            current = by_date[date]
        elif current is None:
            known = [d for d in by_date if d <= date]
            if known:
                current = by_date[max(known)]
        if current is not None:
            out[date] = current
    return out


# ------------------------------------------------------------------- L3 ---


def spread(a: dict[str, Decimal], b: dict[str, Decimal]) -> dict[str, Decimal]:
    """L3 — the difference of two aligned series on their shared dates."""
    return {d: a[d] - b[d] for d in sorted(set(a) & set(b))}


def change(series: dict[str, Decimal], *, lag: int = 1) -> dict[str, Decimal]:
    """L3 — the `lag`-step change of an aligned series.

    Levels of a persistent series are nearly constant day to day, so a
    level is mostly a slow-moving constant and its change is the part that
    could plausibly carry news.
    """
    dates = sorted(series)
    return {
        dates[i]: series[dates[i]] - series[dates[i - lag]]
        for i in range(lag, len(dates))
    }


def as_datetime(date: str) -> datetime:
    return datetime.fromisoformat(date[:10]).replace(tzinfo=UTC)

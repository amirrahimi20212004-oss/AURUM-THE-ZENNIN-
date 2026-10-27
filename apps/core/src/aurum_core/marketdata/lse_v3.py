"""London Strategic Edge Data 3.0 client (`https://download.londonstrategicedge.com/v3`).

The `/vault`, `/iso` and `/v1` API that `dataset_vendor_lse` and
`adapters.london_strategic_edge` call was retired (HTTP 410, observed
2026-10-25; docs/84 §5.1). This module implements the successor, from the
vendor's own published reference (`lse-data` 3.0, `docs/api.md` in
github.com/londonstrategicedge/lse-data, read 2026-10-27) and the
behaviour of its reference client (`lse/data3.py`, read as source, never
imported or executed):

- base URL `https://download.londonstrategicedge.com`, every call a GET
  under `/v3`;
- the key in the `X-API-Key` header only — never in a URL, a log line, an
  exception message or a file; a server-supplied download address outside
  the base origin, or carrying a key parameter, is refused;
- redirects are never followed (a redirect could carry the header
  elsewhere);
- `/v3/export` answers 200 with the bytes (and `x-checksum-sha256` when the
  build finished first) or 202 with a job, polled at `/v3/jobs/{id}` and
  fetched from `/v3/jobs/{id}/file`; every file is checked by size and
  SHA-256 when the server states them;
- refusals carry the vendor's own code (`key-unknown`, `plan-required`,
  `history-limit`, ...), surfaced as `LSEv3Error.code` with the action the
  owner can take (`ACTIONS`).

Read-only: no endpoint here buys, subscribes, creates or regenerates
anything. Prices are not parsed here — files are saved byte-for-byte and
parsed downstream with `Decimal` (ADR-0024's no-float rule).
"""

from __future__ import annotations

import hashlib
import json
import time
import urllib.error
import urllib.parse
import urllib.request
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

BASE_URL = "https://download.londonstrategicedge.com"
USER_AGENT = "aurum-core-lse-v3/1.0 (+internal, historical research only)"
TIMEFRAMES = (
    "tick", "1s", "5s", "15s", "30s", "1m", "3m", "5m", "15m", "30m",
    "1h", "4h", "1d", "1w", "1mo",
)  # fmt: skip
_RETRY_STATUSES = frozenset((429, 500, 502, 503, 504))
_KEY_PARAMS = frozenset(("key", "api_key", "x-api-key"))

ACTIONS: dict[str, str] = {
    "key-missing": "No key was sent. Set AURUM_MARKETDATA_LSE_API_KEY (or LSE_API_KEY) in the environment.",
    "key-unknown": "LSE does not recognise this key. Create a new key on the LSE Data page (it works within a minute) and replace the stored one.",
    "account-required": "The key belongs to no account. Sign in on the LSE Data page and create a key from your account.",
    "plan-ended": "The subscription has ended; LSE keeps the key but withholds it. Renew the plan (owner decision).",
    "key-withheld": "The key is beyond the plan's key allowance. Delete an unused key on the LSE Data page.",
    "plan-required": "This market is a paid feed not in the plan; the response names the cheapest plan. Owner decision.",
    "market-not-in-plan": "The plan does not open this included market.",
    "level-required": "The tier does not sell this data level (e.g. quotes/book).",
    "history-limit": "The request starts before the plan's history window; the response names the earliest date.",
    "data-unavailable": "That data kind is not served for this market (forex/commodities have candles only, no trades or quotes on included markets).",
    "symbol-unknown": "Unknown symbol for this market; resolve it with /v3/pairs (forex symbols use EUR_USD, not EUR/USD).",
    "allowance-exhausted": "The free plan's 12.5 GiB weekly allowance is used; it resets Monday 00:00 UTC.",
    "calls-exhausted": "60 calls per minute exceeded (free plan); wait Retry-After seconds.",
    "connections-exhausted": "One download per key at a time; another download is running.",
}


class LSEv3Error(RuntimeError):
    """A refused or failed call. `status` 0 means no HTTP answer arrived.
    The message never contains the key."""

    def __init__(
        self,
        status: int,
        code: str,
        message: str,
        *,
        required_plan: object = None,
        body: dict[str, Any] | None = None,
    ) -> None:
        self.status = status
        self.code = code
        self.required_plan = required_plan
        self.body = body or {}
        self.action = ACTIONS.get(code, "")
        super().__init__(f"[{status} {code}] {message}")


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):  # type: ignore[no-untyped-def]
        raise urllib.error.HTTPError(
            req.full_url,
            code,
            "redirect refused (the key stays on its origin)",
            headers,
            fp,
        )


def _error(status: int, body: bytes) -> LSEv3Error:
    try:
        value = json.loads(body.decode("utf-8", "replace"))
    except ValueError:
        value = None
    if isinstance(value, dict):
        return LSEv3Error(
            status,
            str(value.get("code") or "request-failed"),
            str(
                value.get("message")
                or value.get("detail")
                or value.get("error")
                or "request failed"
            ),
            required_plan=value.get("required_plan"),
            body={k: v for k, v in value.items() if k.lower() not in _KEY_PARAMS},
        )
    text = body.decode("utf-8", "replace").strip()[:300]
    return LSEv3Error(status, "invalid-response", text or "unexpected response")


@dataclass(frozen=True, slots=True)
class ExportResult:
    path: Path
    bytes: int
    sha256: str
    checksum_verified: bool
    job_id: str | None
    url_path: str
    params: dict[str, str]


class LSEv3Client:
    def __init__(
        self,
        api_key: str,
        *,
        base_url: str = BASE_URL,
        timeout_seconds: float = 120.0,
        retries: int = 4,
        poll_seconds: float = 3.0,
        sleep_fn: Callable[[float], None] = time.sleep,
        opener: urllib.request.OpenerDirector | None = None,
    ) -> None:
        if not api_key or not api_key.strip():
            raise ValueError("an LSE API key is required")
        self._key = api_key.strip()
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout_seconds
        self.retries = retries
        self.poll_seconds = poll_seconds
        self._sleep = sleep_fn
        self._opener = opener or urllib.request.build_opener(_NoRedirect)

    # ------------------------------------------------------------ plumbing
    def _url(self, path: str, params: dict[str, Any] | None = None) -> str:
        url = urllib.parse.urljoin(self.base_url + "/", path.lstrip("/"))
        base = urllib.parse.urlsplit(self.base_url)
        target = urllib.parse.urlsplit(url)
        if (base.scheme, base.hostname, base.port) != (
            target.scheme,
            target.hostname,
            target.port,
        ):
            raise LSEv3Error(
                0, "invalid-origin", "download address outside the API origin"
            )
        if any(
            k.lower() in _KEY_PARAMS for k, _ in urllib.parse.parse_qsl(target.query)
        ):
            raise LSEv3Error(
                0, "invalid-address", "a key parameter in an address is refused"
            )
        query = urllib.parse.urlencode(
            {k: v for k, v in (params or {}).items() if v is not None}
        )
        return url + (("&" if target.query else "?") + query if query else "")

    def _open(self, url: str, headers: dict[str, str] | None = None) -> Any:
        req = urllib.request.Request(
            url,
            headers={
                "X-API-Key": self._key,
                "User-Agent": USER_AGENT,
                "Accept": "application/json, text/csv, */*",
                **(headers or {}),
            },
            method="GET",
        )
        return self._opener.open(req, timeout=self.timeout)

    def _get(
        self, path: str, params: dict[str, Any] | None = None
    ) -> tuple[int, dict[str, str], bytes]:
        url = self._url(path, params)
        for attempt in range(self.retries + 1):
            try:
                with self._open(url) as resp:
                    return (
                        resp.status,
                        {k.lower(): v for k, v in resp.headers.items()},
                        resp.read(),
                    )
            except urllib.error.HTTPError as exc:
                body = exc.read() if exc.fp is not None else b""
                if exc.code in _RETRY_STATUSES and attempt < self.retries:
                    retry_after = (
                        exc.headers.get("Retry-After") if exc.headers else None
                    )
                    try:
                        delay = (
                            min(float(retry_after), 120.0)
                            if retry_after
                            else 0.5 * 2**attempt
                        )
                    except ValueError:
                        delay = 0.5 * 2**attempt
                    self._sleep(delay)
                    continue
                raise _error(exc.code, body) from None
            except (urllib.error.URLError, OSError) as exc:
                if attempt < self.retries:
                    self._sleep(0.5 * 2**attempt)
                    continue
                reason = getattr(exc, "reason", None) or exc
                raise LSEv3Error(
                    0, "no-response", f"no HTTP answer: {reason}"
                ) from None
        raise LSEv3Error(0, "no-response", "request could not be completed")

    def _json(self, path: str, params: dict[str, Any] | None = None) -> Any:
        status, _, body = self._get(path, params)
        if status != 200:
            raise _error(status, body)
        try:
            return json.loads(body.decode("utf-8"))
        except ValueError:
            raise LSEv3Error(status, "invalid-response", "expected JSON") from None

    # ------------------------------------------------------------ service
    def health(self) -> dict[str, Any]:
        result: dict[str, Any] = self._json("/v3/health")
        return result

    def usage(self) -> dict[str, Any]:
        """Plan, markets, levels, history depth and allowance for this key.
        Any field naming the key itself is dropped before returning."""
        raw = self._json("/v3/usage")
        if not isinstance(raw, dict):
            raise LSEv3Error(200, "invalid-response", "usage is not an object")
        return {k: v for k, v in raw.items() if k.lower() not in _KEY_PARAMS}

    def markets(self) -> list[dict[str, Any]]:
        rows = self._json("/v3/markets").get("markets")
        if not isinstance(rows, list):
            raise LSEv3Error(200, "invalid-catalogue", "no market list")
        return rows

    def pairs(
        self, market: str, *, q: str | None = None, limit: int = 50
    ) -> list[dict[str, Any]]:
        page = self._json("/v3/pairs", {"market": market, "q": q, "limit": limit})
        rows = page.get("pairs") or page.get("underlyings") or []
        return list(rows)

    def overview(self, market: str, symbol: str) -> dict[str, Any]:
        result: dict[str, Any] = self._json(
            "/v3/overview", {"market": market, "symbol": symbol}
        )
        return result

    def preview(
        self,
        market: str,
        symbol: str,
        timeframe: str,
        *,
        start: str | None = None,
        end: str | None = None,
    ) -> Any:
        return self._json(
            "/v3/preview",
            {
                "market": market,
                "symbol": symbol,
                "timeframe": timeframe,
                "data": "candles",
                "from": start,
                "to": end,
            },
        )

    def estimate(
        self, market: str, symbol: str, timeframe: str, start: str, end: str
    ) -> dict[str, Any]:
        result: dict[str, Any] = self._json(
            "/v3/estimate", self._export_params(market, symbol, timeframe, start, end)
        )
        return result

    # ------------------------------------------------------------ export
    @staticmethod
    def _export_params(
        market: str, symbol: str, timeframe: str, start: str, end: str
    ) -> dict[str, str]:
        if timeframe not in TIMEFRAMES:
            raise ValueError(f"unsupported timeframe {timeframe!r}")
        return {
            "market": market,
            "symbol": symbol,
            "timeframe": timeframe,
            "data": "candles",
            "from": start,
            "to": end,
            "format": "csv",
            "adjusted": "1",
        }

    def export_candles(
        self,
        market: str,
        symbol: str,
        timeframe: str,
        start: str,
        end: str,
        dest: Path,
        *,
        deadline_seconds: float = 3600.0,
    ) -> ExportResult:
        """Candles for `[start, end]` (dates, both ends included) or
        `[start, end)` (UTC timestamps with seconds) saved as CSV at `dest`.
        The file is placed only after its size and checksum (when stated)
        match; a refusal leaves `dest` untouched."""
        params = self._export_params(market, symbol, timeframe, start, end)
        status, headers, body = self._get("/v3/export", params)
        job_id: str | None = headers.get("x-export-job")
        checksum = headers.get("x-checksum-sha256")
        expected: int | None = (
            int(headers["content-length"])
            if headers.get("content-length", "").isdigit()
            else None
        )
        if status == 202:
            try:
                job_id = str(json.loads(body.decode("utf-8"))["job_id"])
            except (ValueError, KeyError, UnicodeDecodeError):
                raise LSEv3Error(
                    202, "invalid-job", "the server did not identify the export job"
                ) from None
            info = self._wait_job(job_id, time.monotonic() + deadline_seconds)
            checksum = str(info["checksum"]).lower()
            expected = int(info["bytes"])
            download = str(info.get("download_url") or f"/v3/jobs/{job_id}/file")
            # An absolute address must stay on the API origin (`_url` refuses
            # any other host), so the key header never leaves it.
            status, _, body = self._get(download)
        if status != 200:
            raise _error(status, body)
        if (
            headers.get("content-type", "").startswith("application/json")
            and status == 200
            and not job_id
        ):
            # A JSON body where a file was expected is an answer, not data.
            raise _error(status, body)
        digest = hashlib.sha256(body).hexdigest()
        if expected is not None and len(body) != expected:
            raise LSEv3Error(
                0, "size-mismatch", f"got {len(body)} bytes, expected {expected}"
            )
        if checksum and digest != checksum.lower():
            raise LSEv3Error(
                0, "checksum-mismatch", "downloaded file failed its SHA-256 check"
            )
        dest.parent.mkdir(parents=True, exist_ok=True)
        tmp = dest.with_suffix(dest.suffix + ".part")
        tmp.write_bytes(body)
        tmp.replace(dest)
        return ExportResult(
            path=dest,
            bytes=len(body),
            sha256=digest,
            checksum_verified=bool(checksum),
            job_id=job_id,
            url_path="/v3/export",
            params=params,
        )

    def _wait_job(self, job_id: str, deadline: float) -> dict[str, Any]:
        if not job_id or not all(c in "0123456789abcdef" for c in job_id):
            raise LSEv3Error(0, "invalid-job", "invalid export job id")
        while time.monotonic() < deadline:
            info = self._json(f"/v3/jobs/{job_id}")
            state = info.get("status")
            if state == "ready":
                if len(str(info.get("checksum", ""))) != 64:
                    raise LSEv3Error(
                        0, "checksum-missing", "finished export has no SHA-256"
                    )
                result: dict[str, Any] = info
                return result
            if state in ("failed", "expired"):
                raise LSEv3Error(
                    410 if state == "expired" else 500,
                    f"export-{state}",
                    str(info.get("error") or state),
                )
            if state not in ("queued", "building"):
                raise LSEv3Error(0, "invalid-job", f"unknown export state {state!r}")
            self._sleep(self.poll_seconds)
        raise LSEv3Error(0, "timeout", "export still building; rerun to continue")

"""Shared mechanics for London Strategic Edge vendor integrations: HTTP
transport (retry/backoff/rate-limit) plus wire-format parsing (timestamp,
the confirmed XAU/USD precision correction).

Extracted from `dataset_vendor_lse.py` (Milestone 23/ADR-0024) so Milestone
65's real `adapters/london_strategic_edge.py` (the live L0-L1-L2 pipeline's
`HistoricalMarketDataAdapter`) reuses the exact same logic instead of
duplicating it — Milestone 65's own "avoid introducing duplicate
abstractions" requirement. Behavior-preserving: `dataset_vendor_lse.py`'s
pre-existing test suite is the regression guard for this extraction; every
retry/backoff numeric and `_sleep`-patch-point behaviour is unchanged, and
`dataset_vendor_lse.py` re-exports every name moved here so its own,
already-shipped public surface does not change.

Every numeric wire value is parsed directly to `Decimal`
(`json.loads(..., parse_float=Decimal)`) — a Python `float` is never
constructed for a price, even transiently, at the exact point one could
otherwise be born (ADR-0024).
"""

from __future__ import annotations

import json
import urllib.error
import urllib.parse
import urllib.request
from collections.abc import Callable
from datetime import UTC, datetime
from decimal import ROUND_HALF_UP, Decimal

GOLD_CANONICAL_INSTRUMENT = "XAU/USD"

XAU_USD_PRECISION = Decimal("0.001")

LSE_XAU_USD_NORMALIZATION_VERSION = "LSE_XAU_USD_ROUND_HALF_UP_3DP_v1"
"""Recorded verbatim on every dataset manifest/certification report
(`dataset_vendor_lse`) or data-quality report (`adapters.
london_strategic_edge`, Milestone 65) that applies this correction —
`None`/absent for every other instrument. Empirical basis: ADR-0024
(~13-25% of XAU/USD candle values on this vendor carry IEEE-754
float round-trip noise from the vendor's own server-side aggregation;
every noisy value rounds unambiguously to an exact 3-decimal-place
value). Bumping this version (a genuinely new investigation changing the
normalization rule itself) is a deliberate, auditable event — never a
silent behaviour change."""


def parse_lse_timestamp(text: str) -> datetime:
    """The vendor's raw candle timestamp carries no explicit timezone
    marker at all (confirmed directly against the raw wire bytes,
    ADR-0024). This function's UTC assumption is this **adapter family's
    own documented assumption** — not vendor-published, confirmed
    documentation — matching the `lse-data` SDK's own identical
    assumption (B-08 remains open)."""
    naive = datetime.strptime(text.strip(), "%Y-%m-%d %H:%M:%S.%f")
    return naive.replace(tzinfo=UTC)


def normalize_lse_price(canonical_instrument: str, value: Decimal) -> Decimal:
    """The one, explicitly-scoped normalisation this vendor family ever
    applies: `XAU/USD` candle prices only, `ROUND_HALF_UP` to 3 decimal
    places — empirically confirmed (ADR-0024) to recover this vendor's
    own exact intended tick, never to alter genuine market information.
    Every other instrument passes through completely unchanged."""
    if canonical_instrument != GOLD_CANONICAL_INSTRUMENT:
        return value
    return value.quantize(XAU_USD_PRECISION, rounding=ROUND_HALF_UP)


class LSERateLimitError(RuntimeError):
    """The vendor responded 429 (rate limited) more times than the
    caller's configured retry budget allows. Never silently swallowed or
    retried past that bound — a caller must see this and decide whether
    to try again later."""


class LSERequestError(RuntimeError):
    """A non-2xx, non-429 HTTP response, or a transport failure that
    persisted past every retry."""


def backoff_delay(
    *,
    attempt: int,
    retry_after: str | None,
    base_delay_seconds: float,
    max_delay_seconds: float,
) -> float:
    if retry_after is not None:
        try:
            return min(float(retry_after), max_delay_seconds)
        except ValueError:
            pass
    delay = base_delay_seconds * (2**attempt)
    return float(min(delay, max_delay_seconds))


def request_json(
    *,
    base_url: str,
    path: str,
    params: dict[str, str],
    api_key: str,
    user_agent: str,
    timeout_seconds: float,
    max_retries: int,
    retry_base_delay_seconds: float,
    retry_max_delay_seconds: float,
    sleep_fn: Callable[[float], None],
) -> list[dict[str, object]]:
    """One retried, rate-limit-aware GET against the vault. `sleep_fn` is
    always caller-supplied (never `time.sleep` called directly here) so a
    caller module can expose its own patchable `_sleep` name for its test
    suite, exactly as `dataset_vendor_lse._sleep` already does."""
    query = urllib.parse.urlencode(params)
    url = f"{base_url}{path}?{query}"
    attempt = 0
    while True:
        request = urllib.request.Request(
            url, headers={"x-api-key": api_key, "User-Agent": user_agent}
        )
        try:
            with urllib.request.urlopen(request, timeout=timeout_seconds) as response:
                raw = response.read()
        except urllib.error.HTTPError as exc:
            retryable = exc.code == 429 or exc.code >= 500
            if retryable and attempt < max_retries:
                delay = backoff_delay(
                    attempt=attempt,
                    retry_after=exc.headers.get("Retry-After"),
                    base_delay_seconds=retry_base_delay_seconds,
                    max_delay_seconds=retry_max_delay_seconds,
                )
                sleep_fn(delay)
                attempt += 1
                continue
            body = exc.read().decode("utf-8", "replace")[:500]
            if exc.code == 429:
                raise LSERateLimitError(
                    f"rate limited after {attempt} retr"
                    f"{'y' if attempt == 1 else 'ies'}: {body}"
                ) from exc
            raise LSERequestError(f"HTTP {exc.code}: {body}") from exc
        except OSError as exc:
            if attempt < max_retries:
                delay = backoff_delay(
                    attempt=attempt,
                    retry_after=None,
                    base_delay_seconds=retry_base_delay_seconds,
                    max_delay_seconds=retry_max_delay_seconds,
                )
                sleep_fn(delay)
                attempt += 1
                continue
            raise LSERequestError(
                f"request failed after {attempt} retries: {exc}"
            ) from exc
        result = json.loads(raw.decode("utf-8"), parse_float=Decimal)
        if not isinstance(result, list):
            raise LSERequestError(
                f"expected a JSON array from {path}, got {type(result).__name__}"
            )
        return result

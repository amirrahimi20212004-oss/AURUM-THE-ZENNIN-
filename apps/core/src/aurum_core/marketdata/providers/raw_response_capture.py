"""Generic raw HTTP-response capture (Milestone 15 Part F). Makes
exactly one HTTP GET against an operator-supplied URL with
operator-supplied headers and saves the raw response body, status code,
and response headers to a timestamped file *outside* this repository's
working tree — refusing outright if the caller-supplied output
directory resolves inside it.

Deliberately generic, not vendor-specific: `docs/28` §3 confirms
OANDA's base URL and historical-candles endpoint, but this project's own
research pass never independently confirmed its order/candle-request
*authentication header* format (bearer token vs. a custom header name).
Hardcoding an assumed header here would itself be exactly the kind of
unverified-fact invention Milestone 15 Part F prohibits. An operator who
holds a real credential supplies the exact URL and header their vendor's
own *current* documentation specifies, via `--url`/`--header` (see
`apps/core/scripts/inspect_provider_raw_response.py`, the thin CLI
wrapper around `capture_raw_response` below).

Never invoked by any application code path, by `make check`, or by any
automated test with a real network call — it exists solely for a human
operator to run by hand once they hold a real, independently-verified
credential. `tests/test_raw_response_capture.py` exercises only its pure
logic (path-safety refusal, response serialisation) against a mocked
transport, never a real network call.
"""

from __future__ import annotations

import base64
import json
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Protocol
from urllib.request import Request, urlopen


class _OpenedResponse(Protocol):
    """Structural shape this module needs from an opened HTTP response
    (`http.client.HTTPResponse`, or a test double standing in for one)."""

    status: int
    headers: Any

    def read(self) -> bytes: ...
    def __enter__(self) -> _OpenedResponse: ...
    def __exit__(self, *exc_info: object) -> None: ...


class OutputPathInsideRepositoryError(ValueError):
    """Raised when the caller-supplied output directory resolves inside
    this repository's working tree — refused outright, never silently
    redirected, so a captured real vendor payload can never accidentally
    end up tracked by git (Milestone 15 Part F: "storing output outside
    git")."""


@dataclass(frozen=True, slots=True, kw_only=True)
class CapturedResponse:
    url: str
    status_code: int
    headers: dict[str, str]
    captured_at: datetime
    output_path: Path


def _find_repository_root(start: Path) -> Path | None:
    for candidate in (start, *start.parents):
        if (candidate / ".git").exists():
            return candidate
    return None


def _is_inside_repository(path: Path) -> bool:
    repo_root = _find_repository_root(Path(__file__).resolve())
    if repo_root is None:
        return False
    resolved = path.resolve()
    return resolved == repo_root or repo_root in resolved.parents


def _serialise_body(body_bytes: bytes) -> dict[str, object]:
    """Best-effort human-readable serialisation for manual inspection —
    never itself a claim about the vendor's actual wire format (that is
    exactly what a human must check next, via the precision/timestamp
    gates in `marketdata.providers.activation`)."""
    try:
        text = body_bytes.decode("utf-8")
    except UnicodeDecodeError:
        return {
            "encoding": "base64",
            "body": base64.b64encode(body_bytes).decode("ascii"),
        }
    try:
        parsed = json.loads(text)
    except json.JSONDecodeError:
        return {"encoding": "utf-8-text", "body": text}
    return {"encoding": "json", "body": parsed}


def _default_opener(request: Request, timeout_seconds: float) -> _OpenedResponse:
    return urlopen(request, timeout=timeout_seconds)  # type: ignore[no-any-return]


def capture_raw_response(
    *,
    url: str,
    headers: Mapping[str, str],
    output_dir: Path,
    timeout_seconds: float = 10.0,
    opener: Callable[[Request, float], _OpenedResponse] | None = None,
) -> CapturedResponse:
    """Exactly one GET request; raises `OutputPathInsideRepositoryError`
    before making any network call if `output_dir` is unsafe. `opener`
    is a test seam only (defaults to `urllib.request.urlopen`) — never
    used by this module to fabricate a response; production callers
    never pass it.
    """
    if _is_inside_repository(output_dir):
        raise OutputPathInsideRepositoryError(
            f"output_dir {output_dir} resolves inside this repository's working "
            "tree -- refusing to write a captured raw response where it could "
            "be accidentally committed. Choose a path outside the repository."
        )
    output_dir.mkdir(parents=True, exist_ok=True)

    request = Request(url, headers=dict(headers), method="GET")
    open_request = opener or _default_opener
    with open_request(request, timeout_seconds) as opened:
        body_bytes = opened.read()
        status_code = opened.status
        response_headers = dict(opened.headers.items())

    captured_at = datetime.now(UTC)
    output_path = (
        output_dir / f"raw_response_{captured_at.strftime('%Y%m%dT%H%M%SZ')}.json"
    )
    output_path.write_text(
        json.dumps(
            {
                "url": url,
                "status_code": status_code,
                "headers": response_headers,
                "captured_at": captured_at.isoformat(),
                "body": _serialise_body(body_bytes),
            },
            indent=2,
        )
    )
    return CapturedResponse(
        url=url,
        status_code=status_code,
        headers=response_headers,
        captured_at=captured_at,
        output_path=output_path,
    )

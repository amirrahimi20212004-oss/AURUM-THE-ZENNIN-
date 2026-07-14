"""`marketdata.providers.raw_response_capture` tests (Milestone 15 Part
F). Pure — no real network call; the HTTP transport is a mocked test
double injected via the `opener` seam. No database required.
"""

import json
from collections.abc import Callable
from pathlib import Path
from urllib.request import Request

import pytest

from aurum_core.marketdata.providers.raw_response_capture import (
    OutputPathInsideRepositoryError,
    capture_raw_response,
)


class _FakeOpenedResponse:
    def __init__(self, *, status: int, headers: dict[str, str], body: bytes) -> None:
        self.status = status
        self.headers = headers
        self._body = body

    def read(self) -> bytes:
        return self._body

    def __enter__(self) -> "_FakeOpenedResponse":
        return self

    def __exit__(self, *exc_info: object) -> None:
        return None


def _fake_opener(
    *, status: int = 200, headers: dict[str, str] | None = None, body: bytes = b"{}"
) -> Callable[[Request, float], _FakeOpenedResponse]:
    def opener(_request: Request, _timeout: float) -> _FakeOpenedResponse:
        return _FakeOpenedResponse(status=status, headers=headers or {}, body=body)

    return opener


def test_refuses_to_write_inside_the_repository(tmp_path: Path) -> None:
    repo_root = Path(__file__).resolve().parents[3]
    assert (repo_root / ".git").exists(), "test assumption: repo root has .git"
    with pytest.raises(OutputPathInsideRepositoryError):
        capture_raw_response(
            url="https://example.invalid/candles",
            headers={},
            output_dir=repo_root / "some-subdir-that-neednt-exist",
            opener=_fake_opener(),
        )


def test_accepts_a_path_outside_the_repository(tmp_path: Path) -> None:
    captured = capture_raw_response(
        url="https://example.invalid/candles",
        headers={"Authorization": "Bearer not-a-real-token"},
        output_dir=tmp_path,
        opener=_fake_opener(status=200, headers={"Content-Type": "application/json"}),
    )
    assert captured.status_code == 200
    assert captured.output_path.exists()
    assert captured.output_path.parent == tmp_path


def test_saves_a_json_body_parsed_for_readability(tmp_path: Path) -> None:
    body = json.dumps({"candles": [{"o": "1900.12"}]}).encode("utf-8")
    captured = capture_raw_response(
        url="https://example.invalid/candles",
        headers={},
        output_dir=tmp_path,
        opener=_fake_opener(body=body),
    )
    saved = json.loads(captured.output_path.read_text())
    assert saved["body"]["encoding"] == "json"
    assert saved["body"]["body"]["candles"][0]["o"] == "1900.12"


def test_saves_a_non_json_text_body_verbatim(tmp_path: Path) -> None:
    captured = capture_raw_response(
        url="https://example.invalid/candles",
        headers={},
        output_dir=tmp_path,
        opener=_fake_opener(body=b"not json at all"),
    )
    saved = json.loads(captured.output_path.read_text())
    assert saved["body"]["encoding"] == "utf-8-text"
    assert saved["body"]["body"] == "not json at all"


def test_saves_a_non_utf8_body_as_base64(tmp_path: Path) -> None:
    captured = capture_raw_response(
        url="https://example.invalid/candles",
        headers={},
        output_dir=tmp_path,
        opener=_fake_opener(body=b"\xff\xfe\xfd"),
    )
    saved = json.loads(captured.output_path.read_text())
    assert saved["body"]["encoding"] == "base64"


def test_saved_file_records_url_status_and_headers(tmp_path: Path) -> None:
    captured = capture_raw_response(
        url="https://example.invalid/candles?x=1",
        headers={},
        output_dir=tmp_path,
        opener=_fake_opener(status=200, headers={"X-Test": "yes"}),
    )
    saved = json.loads(captured.output_path.read_text())
    assert saved["url"] == "https://example.invalid/candles?x=1"
    assert saved["status_code"] == 200
    assert saved["headers"] == {"X-Test": "yes"}


def test_never_makes_a_real_network_call_without_an_opener_override() -> None:
    """Guards the test-seam design itself: every test above must pass
    `opener=` explicitly. This test just documents that expectation —
    it does not call `capture_raw_response` without one, since doing so
    would attempt a real network call in the test suite, which must
    never happen."""
    import inspect

    from aurum_core.marketdata.providers import raw_response_capture

    signature = inspect.signature(raw_response_capture.capture_raw_response)
    assert "opener" in signature.parameters

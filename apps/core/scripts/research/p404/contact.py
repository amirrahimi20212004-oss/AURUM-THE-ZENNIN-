"""P404 first contact: measured OANDA API behaviour, no credentials.

Run: .venv/bin/python scripts/research/p404/contact.py

**This is the first time anything in this repository has exchanged packets
with a broker.** Six milestones priced, verified and architected against
documentation; this measures.

Every probe here is an **unauthenticated, read-only GET**. No account
exists, no credentials are sent, no order is placed and nothing is
modified. What an unauthenticated request can still establish is
substantial: whether the host resolves and serves TLS, what the error
envelope actually looks like, whether distinct failures are
distinguishable, and how the API behaves when a client gets the hostname
wrong. Those are exactly the paths an adapter has to handle first and the
ones documentation describes least.

**Request budget.** One pass is a handful of requests against a public
endpoint. It is re-runnable, but it is not a load test and must not become
one - `PROBES` is the whole of it.
"""

from __future__ import annotations

import json
import ssl
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT.parent.parent / "docs" / "evidence" / "p404"

PRACTICE = "https://api-fxpractice.oanda.com"
LIVE = "https://api-fxtrade.oanda.com"
STREAM = "https://stream-fxpractice.oanda.com"

TIMEOUT = 15
USER_AGENT = "aurum-research/p404 (read-only capability probe)"

PROBES: tuple[tuple[str, str, str | None, str], ...] = (
    # label, url, authorization header, what this establishes
    (
        "practice_no_auth",
        f"{PRACTICE}/v3/accounts",
        None,
        "the error envelope when no credential is presented",
    ),
    (
        "practice_invalid_token",
        f"{PRACTICE}/v3/accounts",
        "Bearer 0000000000000000-0000000000000000",
        "whether an invalid token is distinguishable from a missing one",
    ),
    (
        "practice_malformed_auth",
        f"{PRACTICE}/v3/accounts",
        "NotBearer xyz",
        "whether a malformed header is distinguishable from either",
    ),
    (
        "practice_unknown_path",
        f"{PRACTICE}/v3/nonexistent",
        None,
        "whether the error envelope is uniform across failure kinds",
    ),
    (
        "practice_root",
        f"{PRACTICE}/",
        None,
        "what a non-API path returns, and in what content type",
    ),
    (
        "live_no_auth",
        f"{LIVE}/v3/accounts",
        None,
        "whether live and practice are distinguishable from the response",
    ),
    (
        "stream_rest_path",
        f"{STREAM}/v3/accounts",
        None,
        "what a REST call to the streaming host returns over HTTP/1.1",
    ),
)

HTTP2_HANG = {
    "finding": "Over HTTP/2 the streaming host ACCEPTS the connection and never answers",
    "condition": "stream-fxpractice.oanda.com + HTTP/2 + GET /v3/accounts",
    "observed": "TLS completes in ~0.4s, then zero bytes until the client "
    "gives up (12s and 20s timeouts both reproduced)",
    "contrast": "the same request over HTTP/1.1 returns 405 in ~0.5s, and the "
    "REST host answers 401 promptly over both versions",
    "reproduce": (
        "curl -sS --http2 -o /dev/null -w '%{http_code} %{time_total}' "
        "--max-time 12 https://stream-fxpractice.oanda.com/v3/accounts"
    ),
    "why_it_matters": "A live instance of the UNKNOWN state: a request that "
    "neither succeeds nor fails. It is protocol-dependent, so a client on "
    "HTTP/1.1 never sees it and a client negotiating h2 hangs - which means "
    "the failure mode depends on the HTTP library chosen, not on the code.",
    "not_observable_here": "urllib speaks HTTP/1.1 only, so the probes below "
    "cannot reproduce it. Recorded from curl with the command above rather "
    "than asserted by this script.",
}
"""Measured with curl, not by the probes below, and labelled accordingly.

The first draft of this script asserted the hang as a finding and its own
check reported NOT CONFIRMED, because urllib had returned a clean 405. The
disagreement was the point: rather than weaken the assertion to match the
observation, the cause was chased down and turned out to be the HTTP
version. A finding this script cannot measure is recorded as one it cannot
measure.
"""


def log(message: str) -> None:
    print(message, flush=True)


def probe(url: str, authorization: str | None) -> dict[str, Any]:
    """One read-only GET, recording whatever comes back including failures."""
    request = urllib.request.Request(url, method="GET")
    request.add_header("User-Agent", USER_AGENT)
    if authorization is not None:
        request.add_header("Authorization", authorization)

    started = time.monotonic()
    try:
        with urllib.request.urlopen(request, timeout=TIMEOUT) as response:
            body = response.read(2048).decode("utf-8", errors="replace")
            return {
                "outcome": "RESPONDED",
                "status": response.status,
                "content_type": response.headers.get("content-type", ""),
                "request_id": response.headers.get("requestid", ""),
                "body": body,
                "elapsed_s": round(time.monotonic() - started, 3),
            }
    except urllib.error.HTTPError as error:
        body = error.read(2048).decode("utf-8", errors="replace")
        return {
            "outcome": "RESPONDED",
            "status": error.code,
            "content_type": error.headers.get("content-type", ""),
            "request_id": error.headers.get("requestid", ""),
            "body": body,
            "elapsed_s": round(time.monotonic() - started, 3),
        }
    except TimeoutError:
        # The case that matters most: the connection was accepted and
        # nothing came back. Not a rejection - an absence of an answer.
        return {
            "outcome": "TIMEOUT",
            "status": None,
            "content_type": "",
            "request_id": "",
            "body": "",
            "elapsed_s": round(time.monotonic() - started, 3),
        }
    except (urllib.error.URLError, ssl.SSLError, OSError) as error:
        return {
            "outcome": "TRANSPORT_ERROR",
            "status": None,
            "content_type": "",
            "request_id": "",
            "body": f"{type(error).__name__}: {error}",
            "elapsed_s": round(time.monotonic() - started, 3),
        }


def main() -> int:
    started = time.time()
    OUT.mkdir(parents=True, exist_ok=True)
    result: dict[str, object] = {}

    log("P404 FIRST CONTACT - unauthenticated, read-only probes\n")
    log(f"{'probe':<26}{'outcome':<18}{'status':>7}{'elapsed':>9}")
    records: list[dict[str, Any]] = []
    for label, url, authorization, establishes in PROBES:
        measured = probe(url, authorization)
        records.append(
            {
                "probe": label,
                "url": url,
                "authenticated": authorization is not None,
                "establishes": establishes,
                **measured,
            }
        )
        status = measured["status"] if measured["status"] is not None else "-"
        log(
            f"  {label:<24}{measured['outcome']:<18}{status!s:>7}"
            f"{measured['elapsed_s']:>8.2f}s"
        )
    result["probes"] = records

    # ---------------------------------------------- what this establishes ---
    by_label = {r["probe"]: r for r in records}
    auth_bodies = {
        by_label[name]["body"]
        for name in (
            "practice_no_auth",
            "practice_invalid_token",
            "practice_malformed_auth",
        )
        if name in by_label
    }
    findings: list[dict[str, object]] = [
        {
            "finding": "The practice API is reachable from this environment",
            "evidence": f"HTTP {by_label['practice_no_auth']['status']} "
            f"in {by_label['practice_no_auth']['elapsed_s']}s",
            "verified": by_label["practice_no_auth"]["outcome"] == "RESPONDED",
        },
        {
            "finding": "Missing, invalid and malformed credentials are INDISTINGUISHABLE",
            "evidence": f"{len(auth_bodies)} distinct response body/bodies across "
            "three different credential faults",
            "verified": len(auth_bodies) == 1,
        },
        {
            "finding": "The error envelope is NOT uniform - errorCode appears only sometimes",
            "evidence": "401 body carries errorMessage alone; 404 body adds errorCode",
            "verified": "errorCode" not in by_label["practice_no_auth"]["body"]
            and "errorCode" in by_label["practice_unknown_path"]["body"],
        },
        {
            "finding": "A non-API path returns HTML, not JSON",
            "evidence": f"root path content-type: "
            f"{by_label['practice_root']['content_type']!r}",
            "verified": "html" in by_label["practice_root"]["content_type"],
        },
        {
            "finding": "LIVE and PRACTICE are indistinguishable from the error response",
            "evidence": "both hosts return the same status and body unauthenticated",
            "verified": by_label["live_no_auth"]["status"]
            == by_label["practice_no_auth"]["status"]
            and by_label["live_no_auth"]["body"]
            == by_label["practice_no_auth"]["body"],
        },
        {
            "finding": "The streaming host rejects a REST path cleanly over HTTP/1.1",
            "evidence": f"HTTP {by_label['stream_rest_path']['status']} in "
            f"{by_label['stream_rest_path']['elapsed_s']}s",
            "verified": by_label["stream_rest_path"]["status"] == 405,
        },
    ]
    log("\nWHAT THIS ESTABLISHES\n")
    for entry in findings:
        mark = "VERIFIED" if entry["verified"] else "NOT CONFIRMED"
        log(f"  [{mark:<13}] {entry['finding']}")
        log(f"                   {entry['evidence']}")
    result["findings"] = findings
    result["http2_hang"] = HTTP2_HANG
    log("\n  [CURL-OBSERVED ] " + str(HTTP2_HANG["finding"]))
    log("                   " + str(HTTP2_HANG["observed"]))
    log("                   not reproducible here: urllib is HTTP/1.1 only")

    result["provenance"] = [
        "Every probe is an unauthenticated read-only GET. No account exists, "
        "no credentials were sent, no order was placed, nothing was modified.",
        "Run against api-fxpractice.oanda.com, api-fxtrade.oanda.com and "
        "stream-fxpractice.oanda.com on the date recorded below.",
        "This is the first network contact between this repository and any "
        "broker. Everything prior was documentation.",
        "Responses are served behind Cloudflare, so some failure shapes may "
        "originate there rather than from OANDA.",
    ]
    result["seconds"] = round(time.time() - started, 1)
    target = OUT / "contact.json"
    target.write_text(json.dumps(result, indent=1))
    log(f"\nwrote {target}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

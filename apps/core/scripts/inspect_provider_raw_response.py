#!/usr/bin/env python3
"""Operator CLI — captures one real raw HTTP response from a market-data
vendor and saves it outside this repository for manual inspection
(Milestone 15 Part F, `docs/23`-adjacent activation-readiness workflow).

**Run this by hand only, with a real credential you obtained yourself.**
This project never invents an endpoint, header, or credential on your
behalf — you supply the exact URL and header(s) your vendor's own
*current* documentation specifies (see `docs/28` for what this project
has independently confirmed so far, and its own explicit list of what it
could not confirm).

Example (illustrative only — replace with your vendor's actual,
currently-documented endpoint and your own real token):

    python scripts/inspect_provider_raw_response.py \\
        --url "https://api-fxpractice.oanda.com/v3/instruments/XAU_USD/candles?count=1&granularity=M1" \\
        --header "Authorization: Bearer <your-real-token>" \\
        --output-dir ~/aurum-raw-responses

After running, check the saved file's price/size and timestamp fields
with `aurum_core.marketdata.providers.activation.assert_wire_value_is_exact_decimal_string`
and `.assert_wire_timestamp_is_unambiguous_utc` before trusting anything
about this vendor's wire format.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from aurum_core.marketdata.providers.raw_response_capture import (
    OutputPathInsideRepositoryError,
    capture_raw_response,
)


def _parse_header(raw: str) -> tuple[str, str]:
    name, separator, value = raw.partition(":")
    if not separator:
        raise argparse.ArgumentTypeError(f"--header must be 'Name: Value', got {raw!r}")
    return name.strip(), value.strip()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", required=True, help="The exact vendor URL to GET.")
    parser.add_argument(
        "--header",
        action="append",
        default=[],
        type=_parse_header,
        help="A single 'Name: Value' header; repeat for multiple headers.",
    )
    parser.add_argument(
        "--output-dir",
        required=True,
        type=Path,
        help="Directory outside this repository to save the captured response.",
    )
    parser.add_argument("--timeout-seconds", type=float, default=10.0)
    args = parser.parse_args(argv)

    headers = dict(args.header)
    try:
        captured = capture_raw_response(
            url=args.url,
            headers=headers,
            output_dir=args.output_dir,
            timeout_seconds=args.timeout_seconds,
        )
    except OutputPathInsideRepositoryError as exc:
        print(f"Refusing to run: {exc}", file=sys.stderr)
        return 1

    print(f"Saved raw response ({captured.status_code}) to {captured.output_path}")
    print(
        "Next: manually verify every price/size field with "
        "assert_wire_value_is_exact_decimal_string and every timestamp field "
        "with assert_wire_timestamp_is_unambiguous_utc "
        "(aurum_core.marketdata.providers.activation) before trusting this "
        "vendor's wire format."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

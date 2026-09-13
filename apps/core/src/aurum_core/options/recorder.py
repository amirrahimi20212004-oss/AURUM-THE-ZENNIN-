"""Nightly option-chain recorder (M92 Part 9).

Open interest is a stock, published once a day. A day not recorded is a day
lost, which is why this exists before any analysis of it does.
"""

from __future__ import annotations

import json
import urllib.request
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from aurum_core.options.contracts import OptionContract
from aurum_core.options.exposure import build_exposure_profile

CBOE_BASE = "https://cdn.cboe.com/api/global/delayed_quotes/options"
USER_AGENT = "aurum-core-options-recorder/1.0"

CBOE_UNDERLYINGS: dict[str, str] = {
    "SPX": "_SPX",
    "SPY": "SPY",
    "QQQ": "QQQ",
    "GLD": "GLD",
}
"""Aurum name -> CBOE path segment. Index symbols carry a leading underscore."""


def _get(url: str, timeout: int = 60) -> Any:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.load(r)


@dataclass
class OptionChainRecorder:
    """Fetches one underlying's chain, stores every contract, derives structure.

    `fetch` is injectable so tests drive it from a fixture without network.
    """

    out_root: Path
    fetch: Callable[[str, int], Any] = _get
    skipped_unparseable: list[str] = field(default_factory=list)

    def poll(self, name: str) -> dict[str, Any]:
        if name not in CBOE_UNDERLYINGS:
            raise ValueError(
                f"unknown underlying {name!r}; known: {sorted(CBOE_UNDERLYINGS)}"
            )
        payload = self.fetch(f"{CBOE_BASE}/{CBOE_UNDERLYINGS[name]}.json", 60)
        return self.ingest(name, payload)

    def ingest(self, name: str, payload: dict[str, Any]) -> dict[str, Any]:
        data = payload["data"]
        spot = float(data["current_price"])
        as_of = payload.get("timestamp")

        contracts: list[OptionContract] = []
        for row in data.get("options", []):
            try:
                contracts.append(OptionContract.from_cboe(row))
            except ValueError:
                # Record and continue: one malformed symbol must not cost the
                # night's collection.
                self.skipped_unparseable.append(str(row.get("option")))

        profile = build_exposure_profile(contracts, spot, underlying=name)
        now = datetime.now(UTC)
        day = (as_of or now.isoformat())[:10]

        chain_path = self.out_root / "chains" / name / f"{day}.jsonl"
        chain_path.parent.mkdir(parents=True, exist_ok=True)
        with chain_path.open("w") as fh:
            for c in contracts:
                fh.write(json.dumps(c.as_dict(), separators=(",", ":")) + "\n")

        summary = {
            "underlying": name,
            "as_of": as_of,
            "recorded_at": now.isoformat(),
            "spot": spot,
            "contracts": len(contracts),
            "skipped_unparseable": len(self.skipped_unparseable),
            "total_open_interest": sum(c.open_interest for c in contracts),
            "exposure": profile.as_dict(),
            "chain_file": str(chain_path),
        }
        sum_path = self.out_root / "summaries" / name / f"{day}.json"
        sum_path.parent.mkdir(parents=True, exist_ok=True)
        sum_path.write_text(json.dumps(summary, indent=1))
        return summary

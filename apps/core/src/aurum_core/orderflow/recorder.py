"""Recorders for data that cannot be reconstructed later (M92 Parts 7-8).

A trade tape can be re-downloaded. The state of the order book at a past instant
cannot. Everything here therefore prioritises capturing a faithful record over
deriving anything from it, and makes no predictive claim.

The semantics guard is the part that matters most. `TradeRecorder` re-derives
the venue's maker-side convention from every batch it records and HALTS if the
convention inverts. A venue that quietly flips its `side` field would otherwise
keep producing plausible, sign-inverted order flow indefinitely.

Storage is newline-delimited JSON, date-partitioned, append-only. That is
deliberately unsophisticated: the recorder's failure mode should be "a file is
short", not "a database migration ate the history".
"""

from __future__ import annotations

import json
import urllib.error
import urllib.request
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from aurum_core.orderflow.depth import DepthSnapshot
from aurum_core.orderflow.semantics import (
    SemanticsCheck,
    verify_maker_side_semantics,
)
from aurum_core.orderflow.trades import Trade

COINBASE_BASE = "https://api.exchange.coinbase.com"
USER_AGENT = "aurum-core-orderflow-recorder/1.0"

MIN_SEPARATION = 0.30
"""Minimum sell-uptick minus buy-uptick rate before the tape is trusted.

Measured 0.839 on a 3,000-trade fixture and 0.618 on a 6,000-trade live sample.
0.30 sits far below both and far above the 0.0 a venue with inverted or
meaningless `side` would produce.
"""

MIN_TICKS_TO_JUDGE = 200
"""Below this many ticks the separation estimate is too noisy to halt on."""


class SemanticsViolationError(RuntimeError):
    """The venue's maker-side convention no longer matches what Aurum assumes."""


def _get(url: str, timeout: int = 30) -> Any:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.load(r)


@dataclass
class JsonlSink:
    """Append-only, date-partitioned JSONL writer."""

    root: Path
    name: str

    def path_for(self, when: datetime) -> Path:
        p = self.root / self.name / f"{when:%Y-%m-%d}.jsonl"
        p.parent.mkdir(parents=True, exist_ok=True)
        return p

    def write(self, records: Sequence[dict[str, Any]], when: datetime) -> int:
        if not records:
            return 0
        with self.path_for(when).open("a") as fh:
            for r in records:
                fh.write(json.dumps(r, separators=(",", ":")) + "\n")
        return len(records)


@dataclass
class TradeRecorder:
    """Records Coinbase trades, guarding the maker-side convention every batch.

    `fetch` is injectable so the recorder can be driven from a fixture in tests
    without touching the network.
    """

    product: str
    sink: JsonlSink
    fetch: Callable[[str, int], Any] = _get
    last_trade_id: int | None = None
    checks: list[SemanticsCheck] = field(default_factory=list)

    def poll(self, limit: int = 1000) -> int:
        """Fetch the newest trades, guard semantics, append the unseen ones."""
        raw = self.fetch(
            f"{COINBASE_BASE}/products/{self.product}/trades?limit={limit}", 30
        )
        rows = sorted(raw, key=lambda t: int(t["trade_id"]))
        if len(rows) < 2:
            return 0

        check = verify_maker_side_semantics(rows)
        self.checks.append(check)
        if check.ticks >= MIN_TICKS_TO_JUDGE and check.separation < MIN_SEPARATION:
            raise SemanticsViolationError(
                f"{self.product}: maker-side separation {check.separation:.3f} "
                f"below {MIN_SEPARATION} over {check.ticks} ticks "
                f"(sell->uptick {check.sell_uptick_rate:.3f}, "
                f"buy->uptick {check.buy_uptick_rate:.3f}). "
                f"The venue may have changed its `side` semantics; every signed "
                f"order-flow quantity would now be inverted. Recording halted."
            )

        fresh = [
            r
            for r in rows
            if self.last_trade_id is None or int(r["trade_id"]) > self.last_trade_id
        ]
        if not fresh:
            return 0
        trades = [Trade.from_coinbase(r) for r in fresh]
        records = [
            {
                "trade_id": t.trade_id,
                "ts": t.timestamp.isoformat(),
                "price": str(t.price),
                "size": str(t.size),
                "maker_side": t.maker_side,
                "aggressor": t.aggressor.value,
                "signed_size": str(t.signed_size),
            }
            for t in trades
        ]
        written = self.sink.write(records, datetime.now(UTC))
        self.last_trade_id = trades[-1].trade_id
        return written


@dataclass
class DepthRecorder:
    """Records Coinbase L2 snapshots. Collection is the point, not analysis."""

    product: str
    sink: JsonlSink
    levels: int = 20
    fetch: Callable[[str, int], Any] = _get

    def poll(self) -> DepthSnapshot:
        payload = self.fetch(
            f"{COINBASE_BASE}/products/{self.product}/book?level=2", 30
        )
        now = datetime.now(UTC)
        snap = DepthSnapshot.from_coinbase(
            self.product, payload, now, levels=self.levels
        )
        self.sink.write([snap.as_dict()], now)
        return snap

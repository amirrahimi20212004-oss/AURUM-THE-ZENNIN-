"""C3 signals-only audit: setup counts for power. NO OUTCOMES.

    python3 c3_signals.py   # writes docs/evidence/aree/c3_signals.json

For each partition (DISCOVERY 2016-2019, VALIDATION 2020-2022) it runs
the unchanged canonical strategy and regime engine through
`c3_adapter.Adapter` at every 5m close and records only:

* the regime distribution and the NoTrade reason codes;
* emitted candidates per year and direction, the duplicate-leg count;
* each candidate's PRE-ENTRY status per variant (`c3_exec.entry_status`):
  this uses the candidate's own timestamps and nothing after them;
* the decision-time availability audit (max close served <= t);
* a determinism check (the first 2,000 steps run twice);
* a sha256 of the candidate list, so the later run can prove it uses the
  identical candidates.

No price after any trigger is read for a candidate, no fill is simulated,
and no return is computed. Exposure: signal counts only, recorded in the
exposure ledger as X16. 2009-2015 is never fetched (family floor 2016),
so DISCOVERY 2016 starts cold: the 1h EMA needs 600 hourly candles, and
the regime is `uncertain` (R-01 NoTrade) until then.
"""

from __future__ import annotations

import hashlib
import json
import time
from collections import Counter
from datetime import UTC, date, datetime
from pathlib import Path

import aree_data
import c3_adapter as ad
import c3_exec as ex
import c3_guard
import guard2

EV = Path(__file__).resolve().parents[5] / "docs" / "evidence" / "aree"
SYMBOL = "XAU/USD"
PARTITIONS = {"discovery": range(2016, 2020), "validation": range(2020, 2023)}


def open_time_of(candle_id: str) -> datetime:
    """`<instrument>:<tf>:<open iso>` (adapter ids) -> open time."""
    return datetime.fromisoformat(candle_id.split(":", 2)[2])


def load(partition: str) -> tuple[dict[str, ad.Series], list[datetime]]:
    years = PARTITIONS[partition]
    c3_guard.check_partition(date(years.start, 1, 1), date(years.stop, 1, 1), partition)
    # warm-up history from the preceding (already-allowed) year only
    hist = range(max(2016, years.start - 1), years.stop)
    # ADR-0067 registry: an additional layer, over everything read
    guard2.check(
        family="C3",
        instrument=SYMBOL,
        start=date(hist.start, 1, 1),
        end=date(hist.stop, 1, 1),
        purpose=partition,
        resolution="intraday",
        tod_excluded=[c3_guard.REGISTRY_MASK],
    )
    series = {
        tf: ad.Series(
            ad.vendor_candles(aree_data.fetch(SYMBOL, tf, hist, 2016), SYMBOL, tf)
        )
        for tf in ("5m", "1h")
    }
    lo = datetime(years.start, 1, 1, tzinfo=UTC)
    hi = datetime(years.stop, 1, 1, tzinfo=UTC)
    steps = [t for t in series["5m"].closes if lo < t <= hi]
    return series, steps


def candidates(
    series: dict[str, ad.Series],
    steps: list[datetime],
    params: dict[str, ad.DecimalValue] | None = None,
) -> tuple[list[dict[str, object]], dict[str, object]]:
    a = ad.Adapter(SYMBOL, series, params or ad.default_parameters())
    regimes: Counter[str] = Counter()
    reasons: Counter[str] = Counter()
    status: Counter[str] = Counter()
    late = 0
    out: list[dict[str, object]] = []
    for t in steps:
        d = a.step(t)
        regimes[d.regime] += 1
        status[d.status] += 1
        if d.max_close_served is None or d.max_close_served > t:
            late += 1
        if d.status == "NO_TRADE":
            reasons["|".join(d.output.reason_codes)] += 1  # type: ignore[union-attr]
        if d.status != "EMITTED":
            continue
        c = d.output
        out.append(
            {
                "t": t.isoformat(),
                "direction": 1 if c.direction == "long" else -1,  # type: ignore[union-attr]
                "entry": str(c.entry_price.to_decimal()),  # type: ignore[union-attr]
                "stop": str(c.stop_price.to_decimal()),  # type: ignore[union-attr]
                "target": str(c.target_price.to_decimal()),  # type: ignore[union-attr]
                "trace": list(c.source_candle_ids),  # type: ignore[union-attr]
                "regime": d.regime,
                "atr": str(d.atr) if d.atr is not None else None,
            }
        )
    return out, {
        "regimes": dict(regimes),
        "no_trade_reasons": dict(reasons.most_common()),
        "decision_status": dict(status),
        "availability_violations": late,
    }


def summarise(cands: list[dict[str, object]]) -> dict[str, object]:
    by_year: Counter[str] = Counter(str(c["t"])[:4] for c in cands)
    by_dir: Counter[int] = Counter(int(c["direction"]) for c in cands)  # type: ignore[call-overload]
    pre: dict[str, dict[str, int]] = {}
    for v in ex.VARIANTS:
        cnt: Counter[str] = Counter(
            ex.entry_status(
                t=datetime.fromisoformat(str(c["t"])),
                trace_open_times=[open_time_of(x) for x in c["trace"]],  # type: ignore[attr-defined]
                variant=v,
            )
            for c in cands
        )
        pre[v] = dict(cnt)
    days = {str(c["t"])[:10] for c in cands}
    blob = json.dumps(cands, sort_keys=True).encode()
    return {
        "emitted": len(cands),
        "by_year": dict(sorted(by_year.items())),
        "by_direction": {"long": by_dir[1], "short": by_dir[-1]},
        "distinct_trigger_dates": len(days),
        "pre_entry_status": pre,
        "candidate_list_sha256": hashlib.sha256(blob).hexdigest(),
    }


def main() -> None:
    out: dict[str, object] = {
        "symbol": SYMBOL,
        "adapter": ad.ADAPTER_VERSION,
        "outcomes_computed": False,
    }
    for part in PARTITIONS:
        t0 = time.time()
        series, steps = load(part)
        cands, diag = candidates(series, steps)
        first = steps[:2000]
        rerun = ad.Adapter(SYMBOL, series).run(first)
        again = ad.Adapter(SYMBOL, series).run(first)
        det = [(d.t, d.status, d.output) for d in rerun] == [
            (d.t, d.status, d.output) for d in again
        ]
        out[part] = {
            "steps": len(steps),
            "first_step": steps[0].isoformat(),
            "last_step": steps[-1].isoformat(),
            **diag,
            **summarise(cands),
            "deterministic_first_2000": det,
            "seconds": round(time.time() - t0),
        }
        print(part, json.dumps(out[part])[:600], flush=True)
    (EV / "c3_signals.json").write_text(json.dumps(out, indent=1, default=str))


if __name__ == "__main__":
    main()

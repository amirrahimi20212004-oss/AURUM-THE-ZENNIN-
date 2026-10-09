"""P809 one-second study — the resolution ladder run to its end.

The vendor's sub-minute tape begins in late April 2026, so this covers
the last ~97 sessions of the sample rather than all 4,000. It is the
only place where the barrier race can be settled to the second, and it
answers one question the five-minute and one-minute runs cannot: does
the answer keep moving as resolution improves, or has it converged?
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "p804"))

import tape
from intrabar import census, resolve
from state import loaded, mean

CACHE1S = tape.SCRATCH / "cache1s"
START = "2026-04-27"


def main() -> int:
    pop = loaded()
    days = sorted({r.day for r in pop.rows if r.day >= START})
    one_min: dict[str, object] = {}
    for year in sorted({d[:4] for d in days}):
        one_min.update(
            tape.to_sessions(
                "QQQ", json.loads((tape.SCRATCH / "cache" / f"QQQ-1m-{year}.json").read_text())
            )
        )
    rows = [r for r in pop.rows if r.day in set(days)]
    out: dict[str, object] = {"start": START, "sessions": 0}
    acc = {
        side: {k: [] for k in ("m5s", "m5t", "m1s", "m1t", "s1s", "s1t")}
        for side in ("wide", "narrow")
    }
    amb = {side: {"m5": 0, "m1": 0, "s1": 0} for side in ("wide", "narrow")}
    used = 0
    for r in rows:
        raw = CACHE1S / f"QQQ-1s-{r.day}.json"
        if not raw.exists():
            continue
        fine1s = tape.to_sessions("QQQ", json.loads(raw.read_text())).get(r.day)
        fine1m = one_min.get(r.day)
        if fine1s is None or fine1m is None:
            continue
        session = pop.by_day[r.day]
        t0 = session.bars[1].ts
        b5 = session.bars[1:]
        b1 = [b for b in fine1m.bars if b.ts >= t0]
        bs = [b for b in fine1s.bars if b.ts >= t0]
        if not b1 or not bs:
            continue
        used += 1
        for side in ("wide", "narrow"):
            t = getattr(r, side)
            a = (t.entry, t.stop, t.target, t.direction)
            for bars, key, label in ((b5, "m5", "m5"), (b1, "m1", "m1"), (bs, "s1", "s1")):
                acc[side][f"{key}s"].append(resolve(bars, *a, order="stop_first").gross_r)
                acc[side][f"{key}t"].append(resolve(bars, *a, order="target_first").gross_r)
                if census(bars, *a)["ambiguous"]:
                    amb[side][label] += 1
    out["sessions"] = used
    for side in ("wide", "narrow"):
        d = acc[side]
        out[side] = {
            "five_minute_stop_first": round(mean(d["m5s"]), 6),
            "five_minute_target_first": round(mean(d["m5t"]), 6),
            "one_minute_stop_first": round(mean(d["m1s"]), 6),
            "one_minute_target_first": round(mean(d["m1t"]), 6),
            "one_second_stop_first": round(mean(d["s1s"]), 6),
            "one_second_target_first": round(mean(d["s1t"]), 6),
            "convention_width_5m": round(mean(d["m5t"]) - mean(d["m5s"]), 6),
            "convention_width_1m": round(mean(d["m1t"]) - mean(d["m1s"]), 6),
            "convention_width_1s": round(mean(d["s1t"]) - mean(d["s1s"]), 6),
            "ambiguous_trades": {k: amb[side][k] for k in ("m5", "m1", "s1")},
        }
    for res in ("five_minute", "one_minute", "one_second"):
        out[f"gap_{res}"] = round(
            out["wide"][f"{res}_stop_first"] - out["narrow"][f"{res}_stop_first"], 6
        )
    (tape.SCRATCH / "resolution-1s.json").write_text(json.dumps(out, indent=2))
    print(json.dumps(out, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

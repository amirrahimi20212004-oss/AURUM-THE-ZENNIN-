"""M83 cross-asset corpus: compact, contamination-free (label_start_offset=1)."""

import json
import time
from collections import Counter
from datetime import UTC, datetime

from lib import SC

from aurum_core.research_runner.state_sampler import sample_states

HOLDOUT = datetime(2024, 7, 1, tzinfo=UTC)
FROM = datetime(2021, 1, 1, tzinfo=UTC)
KEEP_F = (
    "distance_from_prev_low",
    "distance_from_prev_high",
    "candle_return",
    "atr",
    "close_price",
    "true_range",
    "candle_body",
    "candle_upper_wick",
    "candle_lower_wick",
    "rolling_range",
)
KEEP_H = ("1", "3", "6", "12", "24", "72")


def quarters(a, b):
    cur = a
    while cur < b:
        y, m = cur.year, cur.month + 3
        while m > 12:
            m -= 12
            y += 1
        nxt = min(cur.replace(year=y, month=m), b)
        yield cur, nxt
        cur = nxt


for inst, tag in (("EUR/USD", "eur"), ("NAS100", "nas")):
    rows = []
    counts = Counter()
    sessions = Counter()
    years = Counter()
    regimes = Counter()
    t0 = time.time()
    for a, b in quarters(FROM, HOLDOUT):
        st = sample_states(
            instrument=inst,
            timeframe="5m",
            start=a,
            end=b,
            holdout_start=HOLDOUT,
            label_start_offset=1,
        )
        counts["states"] += len(st)
        for s in st:
            regimes[s.regime or "UNRECORDED"] += 1
            years[s.evaluation_time.year] += 1
            sessions[s.session or "none"] += 1
            o = s.outcomes.get(12)
            if o is None or o.forward_return_atr is None:
                counts["dropped_no_primary_label"] += 1
                continue
            rows.append(
                {
                    "t": s.evaluation_time.isoformat(),
                    "regime": s.regime,
                    "session": s.session,
                    "f": {k: str(s.features[k]) for k in KEEP_F if k in s.features},
                    "y": {
                        h: str(s.outcomes[int(h)].forward_return_atr)
                        for h in KEEP_H
                        if int(h) in s.outcomes
                        and s.outcomes[int(h)].forward_return_atr is not None
                    },
                    "mfe": str(o.max_favourable_excursion),
                    "mae": str(o.max_adverse_excursion),
                }
            )
        print(
            f"  {inst} {a:%Y-%m}: states={len(st):,} usable={len(rows):,}", flush=True
        )
    with open(f"{SC}/m83_{tag}.json", "w") as fh:
        json.dump(
            {
                "instrument": inst,
                "counts": dict(counts),
                "regimes": dict(regimes),
                "years": dict(years),
                "sessions": dict(sessions),
                "rows": rows,
            },
            fh,
        )
    print(
        f"{inst}: wrote {len(rows):,} states in {time.time()-t0:.0f}s -> m83_{tag}.json",
        flush=True,
    )
print("M83 CORPUS COMPLETE")

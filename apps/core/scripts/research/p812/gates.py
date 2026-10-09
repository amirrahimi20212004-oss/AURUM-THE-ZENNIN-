"""P812 gates — proof that no feature can see the future.

Every result in this milestone rests on one claim: that each feature row
is knowable at 09:35 on its own day. Asserting that in a docstring is
worth nothing, so it is tested two ways, structurally, against the real
feature code rather than against a description of it.

**Gate one: no future days.** Rebuild one instrument's feature series
from a truncated history that ends on day i, and compare day i's row
against the row the full history produced. If any feature read day i+1
or later, the two disagree. Truncation is the only honest test of
lookahead: it cannot be passed by a feature that merely looks causal.

**Gate two: no same-day close.** Truncation still leaves day i's own
daily bar in view, and that bar closes at 16:00 - hours after entry. So
day i's high, low, close and volume are corrupted with absurd values
while its opening bar is left alone, and the row must not move. A
feature that used today's close fails here even though it passed gate
one.

Both gates run on every driver invocation. A failure is fatal: the run
stops rather than reporting numbers built on a leak.
"""

from __future__ import annotations

import math
import random
import sys
from dataclasses import replace
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import features

SEED = 812_2026


def _same(a: dict, b: dict) -> list[str]:
    """Feature names on which two rows disagree, NaN counted as equal."""
    bad = []
    for k in a:
        if k.startswith("_"):
            continue
        x, y = a[k], b.get(k)
        if not isinstance(x, (int, float)) or not isinstance(y, (int, float)):
            continue
        if math.isnan(x) and math.isnan(y):
            continue
        if math.isnan(x) != math.isnan(y) or abs(x - y) > 1e-12:
            bad.append(k)
    return bad


def no_future_days(panel, *, samples: int = 40, seed: int = SEED) -> dict:
    """Gate one. A row must not change when the days after it are removed."""
    rng = random.Random(seed)
    symbols = sorted(panel)
    checked, failures = 0, {}
    for _ in range(samples):
        sym = rng.choice(symbols)
        days = panel[sym]
        if len(days) < features.WARMUP + 50:
            continue
        i = rng.randrange(features.WARMUP, len(days) - 1)
        full = features.series(days)[i]
        truncated = features.series(days[: i + 1])[i]
        bad = _same(full, truncated)
        checked += 1
        if bad:
            failures.setdefault(f"{sym}@{days[i].day}", bad)
    return {
        "gate": "no future days",
        "rows_checked": checked,
        "rows_failing": len(failures),
        "offenders": failures,
        "passes": checked > 0 and not failures,
    }


def no_same_day_close(panel, *, samples: int = 40, seed: int = SEED + 1) -> dict:
    """Gate two. A row must not change when today's daily bar is corrupted."""
    rng = random.Random(seed)
    symbols = sorted(panel)
    checked, failures = 0, {}
    for _ in range(samples):
        sym = rng.choice(symbols)
        days = panel[sym]
        if len(days) < features.WARMUP + 50:
            continue
        i = rng.randrange(features.WARMUP, len(days) - 1)
        clean = features.series(days[: i + 1])[i]
        d = days[i]
        # The opening bar and the entry are left exactly as they are; the
        # rest of the session is replaced with a value it could not have.
        wrecked = replace(
            d,
            d_high=d.d_high * 3.0,
            d_low=d.d_low * 0.25,
            d_close=d.d_close * 2.5,
            d_volume=d.d_volume * 17.0,
        )
        dirty = features.series([*days[:i], wrecked])[i]
        bad = _same(clean, dirty)
        checked += 1
        if bad:
            failures.setdefault(f"{sym}@{d.day}", bad)
    return {
        "gate": "no same-day close",
        "rows_checked": checked,
        "rows_failing": len(failures),
        "offenders": failures,
        "passes": checked > 0 and not failures,
    }


def market_state_causal(panel, *, seed: int = SEED + 2) -> dict:
    """The cross-asset block is asked the same question as gate two.

    `market_state` reads the whole panel at once, so its own accumulators
    need checking separately: corrupting the market's daily bar on one
    date must not move that date's row.
    """
    rng = random.Random(seed)
    from panel import MARKET

    mkt = panel.get(MARKET)
    if not mkt:
        return {"gate": "market state causal", "passes": False, "reason": "no market"}
    i = rng.randrange(features.WARMUP, len(mkt) - 1)
    day = mkt[i].day
    clean = features.market_state(panel)[day]
    wrecked = dict(panel)
    d = mkt[i]
    wrecked[MARKET] = [
        *mkt[:i],
        replace(d, d_high=d.d_high * 3.0, d_low=d.d_low * 0.25,
                d_close=d.d_close * 2.5, d_volume=d.d_volume * 17.0),
        *mkt[i + 1:],
    ]
    dirty = features.market_state(wrecked)[day]
    bad = _same(clean, dirty)
    return {
        "gate": "market state causal",
        "date_checked": day,
        "offenders": bad,
        "passes": not bad,
    }


def run_all(panel) -> dict:
    out = {
        "no_future_days": no_future_days(panel),
        "no_same_day_close": no_same_day_close(panel),
        "market_state_causal": market_state_causal(panel),
    }
    out["all_pass"] = all(g.get("passes") for g in out.values() if isinstance(g, dict))
    return out

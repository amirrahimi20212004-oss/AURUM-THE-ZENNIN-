"""P810 window test — is the post-publication decline unusual?

The pooled edge falls from +0.099 before the paper's window to +0.017
after it, and the obvious reading is that publication competed it away.
The obvious reading has an obvious confound: three and a half years is
a short stretch, and a series this noisy throws up weak stretches on
its own.

So the decline is scored against the sample's own behaviour. Every
window of the same length is measured, and the actual post-publication
window is placed in that distribution. A decline that sits in the
ordinary run of windows is not evidence of decay; one in the far tail
is.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import edge as ed
import stability as st

OUT = Path(__file__).resolve().parents[5] / "docs" / "evidence" / "p810"
PAPER_END = "2023-02-17"


def ym(day: str) -> int:
    return int(day[:4]) * 12 + int(day[5:7]) - 1


def main() -> int:
    rows = ed.build_cached()
    out: dict[str, object] = {}
    for scope, sel in (
        ("pooled", rows),
        ("QQQ", [r for r in rows if r.symbol == "QQQ"]),
    ):
        sel = sorted(sel, key=lambda r: r.day)
        after = [r for r in sel if r.day > PAPER_END]
        if len(after) < 100:
            continue
        months = ym(sel[-1].day) - ym(after[0].day) + 1
        actual = st.mean(r.gross_r for r in after)
        keys = [ym(r.day) for r in sel]
        vals = [r.gross_r for r in sel]
        first, last = keys[0], keys[-1]
        placed = []
        start = first
        while start + months - 1 <= last:
            lo = next((i for i, k in enumerate(keys) if k >= start), None)
            hi = next((i for i, k in enumerate(keys) if k >= start + months), len(keys))
            if lo is not None and hi - lo >= 100:
                placed.append(
                    {
                        "start": f"{start // 12:04d}-{start % 12 + 1:02d}",
                        "trades": hi - lo,
                        "mean": round(st.mean(vals[lo:hi]), 6),
                    }
                )
            start += 1
        means = sorted(w["mean"] for w in placed)
        worse = sum(1 for m in means if m <= actual)
        out[scope] = {
            "window_months": months,
            "post_publication_start": after[0].day,
            "post_publication_trades": len(after),
            "post_publication_mean": round(actual, 6),
            "comparable_windows": len(placed),
            "windows_at_or_below_it": worse,
            "percentile": round(worse / len(placed), 4) if placed else None,
            "window_distribution": {
                "min": round(means[0], 6),
                "p10": round(means[len(means) // 10], 6),
                "median": round(means[len(means) // 2], 6),
                "p90": round(means[9 * len(means) // 10], 6),
                "max": round(means[-1], 6),
            },
            "reading": (
                "a percentile near zero would mean the post-publication "
                "stretch is among the worst the sample has produced; a "
                "percentile near the middle would mean it is ordinary"
            ),
        }
        print(
            f'{scope:7s} {months}-month windows: post-publication {actual:+.4f} '
            f'sits at the {out[scope]["percentile"]:.0%} percentile of '
            f'{len(placed)} comparable windows',
            flush=True,
        )
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "window.json").write_text(json.dumps(out, indent=2))
    print("written", OUT / "window.json", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())


def month_permutation(rows, *, months_back: int, seed: int = 20260930, draws: int = 5000):
    """Is the last stretch weak beyond what a constant edge would give?

    The percentile above is computed on overlapping windows, so it is a
    placement and not a p-value: nineteen years hold only about five
    independent forty-four month windows. This is the test that carries
    a p-value. Trades are grouped by calendar month, which keeps the
    cross-sectional correlation between fifteen instruments on the same
    day intact, and whole months are drawn at random under the null that
    the edge does not depend on when they happened.
    """
    import random

    by_month: dict[int, list[float]] = {}
    for r in rows:
        by_month.setdefault(ym(r.day), []).append(r.gross_r)
    keys = sorted(by_month)
    recent = keys[-months_back:]
    observed = st.mean(v for k in recent for v in by_month[k])
    rng = random.Random(seed)
    hits = 0
    for _ in range(draws):
        pick = rng.sample(keys, months_back)
        if st.mean(v for k in pick for v in by_month[k]) <= observed:
            hits += 1
    return {
        "months_in_the_window": months_back,
        "calendar_months_available": len(keys),
        "observed_mean": round(observed, 6),
        "p_one_sided": round((hits + 1) / (draws + 1), 5),
        "draws": draws,
        "null": (
            "the edge does not depend on when a month happened; whole "
            "months are resampled so that a day's fifteen instruments "
            "stay together"
        ),
    }

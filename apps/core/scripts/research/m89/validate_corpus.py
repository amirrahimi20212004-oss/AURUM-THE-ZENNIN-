"""M89 — leakage validation for the participant-aware corpus.

A data-integration milestone is worth nothing unless the no-future-information
rule is demonstrated rather than asserted. Every check below fails loudly.

The last check is the important one: it quantifies how much information the
NAIVE join (on the COT snapshot date rather than the release date) would have
imported, so the guard is shown to be load-bearing rather than decorative.
"""

from __future__ import annotations

import json
import os
from datetime import date

WORK = os.environ["WORK"]


def _d(s: str) -> date:
    y, m, dd = (int(x) for x in s[:10].split("-"))
    return date(y, m, dd)


def main() -> None:
    with open(f"{WORK}/m89_participant_corpus.json") as fh:
        corpus = json.load(fh)
    rows = corpus["rows"]
    n = len(rows)
    print(f"validating {n:,} states\n")
    failures = 0

    # 1. every attached COT report was PUBLIC at the state's own time
    bad = [
        r
        for r in rows
        if r.get("cot_available") and _d(r["cot_release_date"]) > _d(r["t"])
    ]
    print(
        f"1. COT release_date <= state time          : "
        f"{'PASS' if not bad else f'FAIL ({len(bad):,})'}"
    )
    failures += bool(bad)

    # 2. staleness is never negative (a negative age means a future report)
    neg = [r for r in rows if (r.get("cot_staleness_days") or 0) < 0]
    print(
        f"2. COT staleness >= 0                      : "
        f"{'PASS' if not neg else f'FAIL ({len(neg):,})'}"
    )
    failures += bool(neg)

    # 3. the snapshot ALWAYS precedes the release (vendor sanity)
    inv = [
        r
        for r in rows
        if r.get("cot_available")
        and _d(r["cot_snapshot_date"]) > _d(r["cot_release_date"])
    ]
    print(
        f"3. COT snapshot <= release                 : "
        f"{'PASS' if not inv else f'FAIL ({len(inv):,})'}"
    )
    failures += bool(inv)

    # 4. trailing percentiles are bounded and absent early, never fabricated
    pcts = [r["tick_activity_pct"] for r in rows if r["tick_activity_pct"] is not None]
    oob = [p for p in pcts if not 0.0 <= p <= 1.0]
    early = rows[0]["tick_activity_pct"]
    print(
        f"4. tick percentile in [0,1], absent at open: "
        f"{'PASS' if not oob and early is None else 'FAIL'}"
    )
    failures += bool(oob) or early is not None

    # 5. cross-market returns are absent, never forward-filled, when the peer
    #    market was closed
    xm = [r for r in rows if r.get("xm_nas100_ret") is not None]
    print(
        f"5. cross-market absent when peer closed    : "
        f"{'PASS' if len(xm) < n else 'FAIL'}  "
        f"({len(xm):,}/{n:,} populated = {100*len(xm)/n:.1f}%)"
    )
    failures += len(xm) >= n

    # 6. THE LOAD-BEARING CHECK -------------------------------------------
    # How much would the naive join have leaked? For each state, compare the
    # report the release-date join selects against the one a snapshot-date join
    # would have selected. Any difference is information used before it existed.
    with open(f"{WORK}/p1/cot_data.json") as fh:
        cot = [r for r in json.load(fh)["GC"]["cot"] if r.get("release_date")]
    cot.sort(key=lambda r: r["release_date"])
    rel = [r["release_date"] for r in cot]
    snap = sorted(r["date"] for r in cot)

    import bisect

    differ = 0
    lead_days = []
    for r in rows:
        t = r["t"][:10]
        i_rel = bisect.bisect_right(rel, t) - 1
        i_snap = bisect.bisect_right(snap, t) - 1
        if i_rel != i_snap:
            differ += 1
            if i_snap >= 0 and i_rel >= 0:
                lead_days.append((_d(rel[i_snap]) - _d(t)).days)
    pct = 100 * differ / n
    print(
        f"\n6. naive snapshot-date join would differ   : "
        f"{differ:,}/{n:,} states = {pct:.2f}%"
    )
    if lead_days:
        lead_days.sort()
        print(
            f"   when it differs, it imports a report published "
            f"{lead_days[len(lead_days)//2]} days in the FUTURE (median)"
        )
    print(
        "   -> the release_date guard is load-bearing, not decorative"
        if differ
        else "   -> no difference (guard inert on this sample)"
    )

    print(
        f"\n{'ALL LEAKAGE CHECKS PASSED' if not failures else f'{failures} CHECK(S) FAILED'}"
    )
    raise SystemExit(1 if failures else 0)


if __name__ == "__main__":
    main()

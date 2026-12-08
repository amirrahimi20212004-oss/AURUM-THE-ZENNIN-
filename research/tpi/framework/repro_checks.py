"""TPI Stage I reproducibility and reliability checks (outcome-blind; writes repro_checks.json, write-once).

1. Real-data causal-truncation check: for 200 seeded sessions, every catalogue row is recomputed with the session cut
   at that row's event bar (all later bars deleted). The row must be identical, and must equal the stored row.
2. E1 linkage diagnostic: why each of the 681 E1 signals did or did not match a catalogue VA failed breakout.
   This uses catalogue rows and signal keys only; no E1 outcome column is read.
No forward return, footprint or P&L is computed.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import build_catalogue as B  # noqa: E402
import tpi_catalogue as T  # noqa: E402

OUT = HERE / "repro_checks.json"
CMP = ["level", "side", "event_type", "event_idx", "breach_idx", "tv_beyond", "vwap_beyond", "penetration_u30",
       "dist_event_u30", "prior_touch_count", "test_number", "weakening", "tv_cohort", "underwater_u1", "subtype",
       "trap_role", "cohort", "event_close"]


def same(a, b):
    if isinstance(a, (float, np.floating)) and isinstance(b, (float, np.floating)):
        return (np.isnan(a) and np.isnan(b)) or abs(a - b) <= 1e-9 * max(1.0, abs(a))
    if a is None or (isinstance(a, float) and np.isnan(a)):
        return b is None or (isinstance(b, float) and np.isnan(b))
    return a == b


def main():
    if OUT.exists():
        raise SystemExit("REFUSED: exists (write-once)")
    E = pd.read_parquet(HERE / "tpi_catalogue.parquet")
    res = {}
    # ---- 1. causal truncation on real data
    nq_a, nq_b = B.load_nq()
    rng = np.random.default_rng(20261117)
    checked, mismatches, stored_mismatch, examples = 0, 0, 0, []
    for seg, df in (("2010-2016", nq_a), ("2017-2021", nq_b)):
        S = B.build_sessions(df)
        days = sorted(S)
        included = {d: (S[d]["n_bars"] >= 380) and not S[d]["multi_contract"] for d in days}
        U = B.vol_units(S, days, included)
        elig = [d for d in days if included[d] and d in U]
        for d in rng.choice(elig, 100, replace=False):
            d = pd.Timestamp(d)
            i = days.index(d)
            s = S[d]
            fx, _ = B.fixed_levels(S, days, i, included)
            u30, u1 = U[d]
            full = T.detect_session(s["o"], s["h"], s["l"], s["c"], s["v"], s["imp"], fx, u30, u1)
            stored = E[E.session == str(d.date())]
            key = lambda r: (r["level_name"], r["side"], r["event_type"], r["event_idx"], r["breach_idx"])
            sk = {key(r): r for r in stored.to_dict("records")}
            for r in full:
                if r["event_type"].endswith("CENSORED"):
                    continue
                cut = r["event_idx"]
                part = T.detect_session(*(s[k][:cut + 1] for k in ("o", "h", "l", "c", "v", "imp")), fx, u30, u1)
                pm = {key(x): x for x in part}
                q = pm.get(key(r))
                checked += 1
                bad = q is None or any(not same(r.get(f), q.get(f)) for f in CMP)
                mismatches += bad
                st = sk.get(key(r))
                sbad = st is None or any(not same(r.get(f), st.get(f)) for f in CMP)
                stored_mismatch += sbad
                if (bad or sbad) and len(examples) < 10:
                    examples.append(dict(session=str(d.date()), key=[str(x) for x in key(r)], truncation=bool(bad), stored=bool(sbad)))
    res["causal_truncation"] = dict(sessions=200, rows_checked=checked, truncation_mismatches=int(mismatches),
                                    stored_row_mismatches=int(stored_mismatch), examples=examples)
    # ---- 2. E1 linkage diagnostic
    sig = pd.read_csv(HERE / "e1_exposed_signals.csv")
    va = E[E.level_type == "VA"].assign(fade=lambda x: -x.side, minute=lambda x: x.event_idx + 1)
    va_sess = set(E[E.level_type == "VA"].session)
    pdva_on = set(pd.read_csv(HERE / "session_audit.csv").query("pd_va_enabled").session)
    reason = []
    for _, r in sig.iterrows():
        if isinstance(r.matched_event_id, str):
            reason.append("MATCHED_FAILED_BREAKOUT")
            continue
        if r.date not in pdva_on:
            reason.append("SESSION_EXCLUDED_OR_PD_VA_DISABLED")
            continue
        g = va[(va.session == r.date) & (va.fade == r["dir"])]
        near = g[(g.minute - r.k).abs() <= 5]
        if len(near):
            reason.append("NEAR_VA_ROW_OF_OTHER_TYPE:" + "/".join(sorted(set(near.event_type))))
        elif len(g[g.event_type != "REPEATED_TEST"]):
            reason.append("VA_EPISODE_SAME_DAY_DIFFERENT_TIME")
        else:
            reason.append("NO_VA_EPISODE_SAME_SIDE_THAT_DAY (arming/level/definition differs)")
    sig["reason"] = reason
    res["e1_linkage"] = {k: int(v) for k, v in pd.Series(reason).value_counts().items()}
    res["e1_linkage_note"] = ("E1 BV2-VA signals use 5-minute bars, a uniform-in-range volume profile and BV2's own beyond/close-back "
                              "rule with no 0.5u30 arming; the catalogue's VA failed breakout is a different, frozen definition. "
                              "All 681 remain listed as previously selected and outcome-exposed.")
    OUT.write_text(json.dumps(res, indent=1))
    sig[["s", "k", "dir", "date", "matched_event_id", "reason"]].to_csv(HERE / "e1_linkage_reasons.csv", index=False)
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()

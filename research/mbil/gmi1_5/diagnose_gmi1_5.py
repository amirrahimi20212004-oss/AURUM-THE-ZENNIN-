"""GMI-1.5: descriptive post-hoc diagnostics of the EXISTING D2 output records (no engine call, no market-data file,
no rerun, no definition or threshold change). Inputs: /home/user/aurum_data/mbil/sui1_d2/*.jsonl.gz, verified against
the SHA-256 values in research/mbil/sui1/out_d2/d2_results.json before reading. Output: diagnostics.json (write-once).
"""
from __future__ import annotations

import gzip
import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
BIG = Path("/home/user/aurum_data/mbil/sui1_d2")
OUT = Path(__file__).resolve().parent / "diagnostics.json"
SUMMARY = ROOT / "research/mbil/sui1/out_d2/d2_results.json"


def load(name):
    with gzip.open(BIG / name, "rt") as f:
        return [json.loads(x) for x in f]


def q(a, ps=(0.05, 0.25, 0.5, 0.75, 0.95)):
    a = np.asarray([x for x in a if x is not None], float)
    return {str(p): float(np.quantile(a, p)) for p in ps} if len(a) else None


def main():
    if OUT.exists():
        raise SystemExit("write-once")
    summ = json.loads(SUMMARY.read_text())
    for n, h in summ["large_outputs"]["sha256"].items():
        assert hashlib.sha256((BIG / n).read_bytes()).hexdigest() == h, n
    res = {}
    for lab in ("A_2010_2016", "B_2017_2021"):
        recs = load(f"records_{lab}.jsonl.gz")
        retro = {x["candidate_id"]: x for x in load(f"retro_{lab}.jsonl.gz")}
        ev = {s for s in {r["session"] for r in recs}}
        # evaluation set = sessions whose records do not carry NO_BASELINE and that are included: use the D2 counts
        st = [r for r in recs if r["kind"] == "STATE"]
        nob = {r["session"] for r in st if "NO_BASELINE" in r["quality_flags"]}
        # chain order index
        pos = {(r["session"], r["b"]): i for i, r in enumerate(st)}
        evst = [r for r in st if r["session"] not in nob]
        out = {}
        # ---------------- issue 1: C->E scarcity / source condition
        cv = Counter(r["vol_change_confirmed"] for r in evst)
        rv = Counter(r["vol_change_raw"] for r in evst)
        S = [r["S"] for r in evst]
        rho = [r["rho"] for r in evst if r["rho"] is not None]
        sig = [r for r in recs if r["kind"] == "SIGNAL" and r["type"] == "C->E" and r["session"] not in nob]
        nosrc = [r for r in sig if r["disposition"] == "NO_SOURCE_CONDITION"]
        why = Counter()
        for r in nosrc:
            k = pos[(r["session"], r["b"])]
            win = [st[j] for j in range(max(0, k - 13), k) if st[j]["chain_id"] == r["chain_id"]]
            vals = [w["vol_change_confirmed"] for w in win]
            why["no_confirmed_contracting_in_13" if "contracting" not in vals else "contracting_then_expanding"] += 1
        conf_at_trig = Counter(st[pos[(r["session"], r["b"])]]["vol_change_confirmed"] for r in nosrc)
        out["issue1_ce"] = dict(
            evaluations=len(evst), confirmed_vol_change_share={k: v / len(evst) for k, v in cv.items()},
            raw_vol_change_share={k: v / len(evst) for k, v in rv.items()},
            S_quantiles=q(S), share_S_le_0_70=float(np.mean([s <= 0.70 for s in S if s is not None])),
            share_S_ge_1_50=float(np.mean([s >= 1.50 for s in S if s is not None])),
            rho_quantiles=q(rho), share_rho_ge_1_50=float(np.mean(np.array(rho) >= 1.5)),
            triggers=len(sig), triggers_per_session=len(sig) / len({r["session"] for r in evst}),
            dispositions=dict(Counter(r["disposition"] for r in sig)), no_source_reason=dict(why),
            confirmed_state_at_no_source_trigger=dict(conf_at_trig))
        # ---------------- issue 2: neutral returns / failure subtypes
        term = {r["candidate_id"]: r for r in recs if r["kind"] == "TRANSITION" and r["version"] == 1}
        cands = [r for r in recs if r["kind"] == "TRANSITION" and r["version"] == 0 and r["session"] not in nob]
        fo = defaultdict(Counter)
        raw_seq = Counter()
        cens_t1 = defaultdict(Counter)
        for c in cands:
            t = term[c["candidate_id"]]
            dim = "vol_change" if c["type"] == "C->E" else "directionality"
            if t["status"] == "FAILED_OTHER":
                fo[c["type"]][st[pos[(t["session"], t["b"])]][f"{dim}_confirmed"]] += 1
                if c["type"] == "C->E":
                    seq = tuple(st[pos[(c["session"], b)]]["vol_change_raw"][:3] for b in range(c["t1_b"], t["b"] + 1))
                    raw_seq[("max_consecutive_expanding",
                             max((sum(1 for _ in g) for k, g in __import__("itertools").groupby(seq) if k == "exp"), default=0))] += 1
            if t["status"] == "CENSORED":
                cens_t1[c["type"]][c["t1_b"]] += 1
        out["issue2_failures"] = dict(
            failed_other_confirmed_state_at_decision={k: dict(v) for k, v in fo.items()},
            ce_failed_other_max_consecutive_raw_expanding={str(k[1]): v for k, v in sorted(raw_seq.items())},
            censored_t1_bar={k: {str(b): v[b] for b in range(13)} for k, v in cens_t1.items()},
            confirmed_directionality_share={k: v / len(evst) for k, v in Counter(r["directionality_confirmed"] for r in evst).items()})
        # ---------------- issue 3: negative delays
        dl = defaultdict(list)
        for c in cands:
            if term[c["candidate_id"]]["status"] != "CONFIRMED":
                continue
            rr = retro.get(c["candidate_id"])
            if rr is None or rr.get("t0_b") is None:
                continue
            nvalid = sum(1 for b in range(max(0, c["t1_b"] - 6), min(12, c["t1_b"] + 6) + 1)
                         if st[pos[(c["session"], b)]]["valid"])
            dl[c["type"]].append(dict(t1=c["t1_b"], t0=rr["t0_b"], d=c["t1_b"] - rr["t0_b"], nvalid=nvalid,
                                      t2=term[c["candidate_id"]]["b"]))
        i3 = {}
        for t, xs in dl.items():
            d = np.array([x["d"] for x in xs])
            early = [x for x in xs if x["t1"] <= 5]
            late = [x for x in xs if x["t1"] >= 6]
            i3[t] = dict(n=len(xs), share_negative=float((d < 0).mean()), share_0_2=float(((d >= 0) & (d <= 2)).mean()),
                         share_gt2=float((d > 2).mean()), share_abs_le2=float((np.abs(d) <= 2).mean()),
                         share_negative_t1_le5=(float(np.mean([x["d"] < 0 for x in early])) if early else None), n_t1_le5=len(early),
                         share_negative_t1_ge6=(float(np.mean([x["d"] < 0 for x in late])) if late else None), n_t1_ge6=len(late),
                         t0_minus_t2=dict(Counter(int(x["t0"] - x["t2"]) for x in xs)),
                         share_t0_after_t2=float(np.mean([x["t0"] > x["t2"] for x in xs])),
                         window_valid_bars=dict(Counter(x["nvalid"] for x in xs)))
        out["issue3_delays"] = i3
        # ---------------- issue 4: chain lengths
        chains = Counter(r["chain_id"] for r in st)
        lens = np.array(list(chains.values()))
        out["issue4_chains"] = dict(n_chains=len(chains), bars_per_chain_quantiles=q(lens),
                                    share_chains_ge_600=float((lens >= 600).mean()),
                                    share_evaluations_with_chain_pos_ge_599=float(np.mean([r["chain_pos"] >= 599 for r in evst])),
                                    sessions_per_chain_median=float(np.median(lens / 13)))
        res[lab] = out
    OUT.write_text(json.dumps(res, indent=1, default=str) + "\n")
    print(json.dumps(res, indent=1, default=str))


if __name__ == "__main__":
    main()

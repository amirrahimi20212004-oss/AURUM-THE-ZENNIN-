"""SUI-1 D2: the single preregistered historical evaluation (SUI1_D2_EXECUTION_SPEC.md).

Order:
  0. Write-once checks.
  1. Frozen records: v1.1 files, D1 code, v1.2 files, D2 code (all hashes).
  2. Data-file hashes + the common guard.
  3. D2 isolation hook (only the two pinned files and the D2 output directory under /home/user/aurum_data).
  4. Load via the frozen loader; build sessions; session-count verification (STOP on mismatch).
  5. Engine per segment.
  6. Metrics, F1-F6, M8.
  7. Independent second pipeline (F5).
  8. A4 verdict.
  9. Outputs.
Exit 0 = evaluation completed (any verdict); 3 = STOP (integrity).
"""
from __future__ import annotations

import gzip
import json
import platform
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))

from sui1 import guards as G  # noqa: E402

OUT = HERE / "out_d2"
BIG = Path("/home/user/aurum_data/mbil/sui1_d2")
RECORDS = ["FREEZE_RECORD_GMI1_D1_CODE.json", "FREEZE_RECORD_SUI1_V1_2.json", "FREEZE_RECORD_SUI1_D2_CODE.json"]
F_A = Path("/home/user/aurum_data/databento/ohlcv-1m/NQ_FUT_ohlcv1m_20100606_20170101.dbn.zst")
F_B = Path("/home/user/aurum_data/databento/ohlcv-1m/NQ_c0_ohlcv1m_DEV_20170402_20220101.dbn.zst")
EXPECTED = {"A_2010_2016": dict(total=1684, included=1591, evaluation=1571),
            "B_2017_2021": dict(total=1228, included=1163, evaluation=1143)}
AUDIT_SEG = {"A_2010_2016": "2010-2016", "B_2017_2021": "2017-2021"}
CHECK_INTEGRITY = True                       # the real run: always True (a synthetic smoke test sets False)
LOADER = lambda: G.BC.load_nq()              # noqa: E731  (FROZEN loader)


def TPI_SETS(lab):
    import pandas
    audit = pandas.read_csv(G.ROOT / "research/tpi/framework/session_audit.csv")
    return set(audit[(audit.segment == AUDIT_SEG[lab]) & audit.excluded.isna()].session)

_opens: list[str] = []
_refused: list[str] = []
_active = {"on": False}


def _hook(event, args):
    if not _active["on"] or event != "open" or not args or isinstance(args[0], int):
        return
    s = str(args[0])
    if not s.startswith(G.DATA_ROOT):
        return
    if s in (str(F_A), str(F_B)) or s.startswith(str(BIG)):
        _opens.append(s)
        return
    _refused.append(s)
    raise G.ProtectedDataError(f"D2 isolation: refused {s}")


def stop(reason: str, meta: dict) -> int:
    OUT.mkdir(exist_ok=False)
    (OUT / "STOP.json").write_text(json.dumps(dict(stop=reason, **meta), indent=1, default=str) + "\n")
    print("STOP:", reason)
    return 3


def main() -> int:
    if OUT.exists() or BIG.exists():
        print("REFUSED: outputs exist (write-once)")
        return 3
    t_start = time.time()
    meta = dict(started_utc=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()))
    meta["frozen_v11"] = G.frozen_hash_check()
    for rp in (RECORDS if CHECK_INTEGRITY else []):
        rec = json.loads((HERE.parent / rp).read_text())
        for group in ("code", "files"):
            for rel, want in rec.get(group, {}).items():
                if G.sha256(G.ROOT / rel) != want:
                    return stop(f"changed after freeze: {rel}", meta)
        meta[rp] = G.sha256(HERE.parent / rp)
    pins = json.loads((HERE.parent / "FREEZE_RECORD_SUI1_PREREG.json").read_text())["data_files"]
    for p in ((F_A, F_B) if CHECK_INTEGRITY else ()):
        G.refuse(p)
        if G.sha256(p) != pins[str(p)]:
            return stop(f"data hash mismatch: {p.name}", meta)
    meta["data_hashes"] = {p.name: pins[str(p)] for p in (F_A, F_B)}

    import numpy as np  # noqa: E402
    import pandas  # noqa: E402
    from sui1 import d2 as D  # noqa: E402
    from sui1 import engine as EN  # noqa: E402
    from sui1 import retro as RT  # noqa: E402
    from sui1.availability import RecordStore, SideStore  # noqa: E402

    sys.addaudithook(_hook)
    _active["on"] = True
    try:
        t0 = time.time()
        nq_a, nq_b = LOADER()                                     # FROZEN loader (guard inside)
        for df in (nq_a, nq_b):
            G.assert_before_2022(df.ts.astype("int64").to_numpy())
        segs = {"A_2010_2016": D.session_list(nq_a), "B_2017_2021": D.session_list(nq_b)}
        meta["load_and_sessions_s"] = round(time.time() - t0, 1)
        # session-count verification
        counts, ev_sets = {}, {}
        for lab, ss in segs.items():
            ev, c = D.evaluation_set(ss)
            counts[lab], ev_sets[lab] = c, ev
            tpi = TPI_SETS(lab)
            c["equal_to_tpi_audit_session_by_session"] = (tpi == ev)
            for k, v in EXPECTED[lab].items():
                if c[k] != v:
                    return stop(f"session count mismatch {lab} {k}: {c[k]} != {v}", dict(meta, counts=counts))
            if tpi != ev:
                return stop(f"evaluation set differs from TPI audit ({lab})", dict(meta, counts=counts))
        meta["session_counts"] = counts
        # engine (frozen)
        t0 = time.time()
        recs = {lab: EN.run(ss, instrument="NQ", segment=lab) for lab, ss in segs.items()}
        hashes = {lab: RecordStore(lab).extend(r).seal().content_hash() for lab, r in recs.items()}
        meta["engine_s"] = round(time.time() - t0, 1)
        # retrospective t0 (separate store)
        retro = {}
        for lab, r in recs.items():
            side = SideStore("retro")
            RT.compute(r, side)
            retro[lab] = side.rows
        # metrics
        boot_rng = D._child(11)
        results, cells = {}, {}
        for lab, r in recs.items():
            ev = ev_sets[lab]
            cands = D.candidates(r, ev)
            chg = D.per_session_changes(r, ev)
            t0map = {x["candidate_id"]: x["t0_b"] for x in retro[lab]}
            cnt = D.resample_counts(len(ev), boot_rng)
            strata = D.vol_strata(segs[lab])
            for t in D.TYPES:
                cells[f"{t}|{lab}"] = D.cell_metrics(cands, chg, ev, t0map, t, cnt)
            results[lab] = dict(by_year=D.by_year(cands, ev), by_vol_stratum=D.by_stratum(cands, strata),
                                vol_stratum_sessions={k: int(v) for k, v in pandas.Series([strata[s] for s in ev]).value_counts().items()},
                                t1_by_bar=D.t1_by_bar(cands), quality=D.quality(r, ev), signals=D.signals(r, ev),
                                reversions=D.reversions(r, cands, ev),
                                F3_mean_confirmed_changes={dim: float(np.mean([v[f"{dim}_confirmed"] for v in chg.values()]))
                                                           for dim in ("vol_change", "directionality")},
                                n_records=len(r), content_hash=hashes[lab])
        # F1 truncation
        t0 = time.time()
        pick_rng = D._child(12)
        f1 = {}
        for lab, ss in segs.items():
            idx = [i for i, s in enumerate(ss) if str(s["date"].date()) in ev_sets[lab]]
            picks = sorted(int(x) for x in pick_rng.choice(idx, size=100, replace=False))
            f1[lab] = D.truncation_check(ss, recs[lab], lab, picks)
        meta["F1_s"] = round(time.time() - t0, 1)
        # F6 leakage
        here = Path(G.__file__).resolve().parent
        allow = {m: G.allowlist_violations(here / f"{m}.py") for m in ("state", "transitions", "engine", "bars30")}
        mut_rng = np.random.default_rng(np.random.SeedSequence(20261119).spawn(15)[14])
        f6_mut = {lab: D.mutation_check(segs[lab], lab, recs[lab], mut_rng) for lab in segs}
        # M8
        t0 = time.time()
        m8_rng = D._child(13)
        m8 = {lab: D.m8(recs[lab], ev_sets[lab], m8_rng) for lab in segs}
        meta["M8_s"] = round(time.time() - t0, 1)
        # write large outputs (before F5 so the pipeline is complete)
        BIG.mkdir(parents=True)
        big_hashes = {}
        for lab, r in recs.items():
            p = BIG / f"records_{lab}.jsonl.gz"
            with gzip.open(p, "wt") as f:
                for x in r:
                    f.write(json.dumps(x, sort_keys=True) + "\n")
            q = BIG / f"retro_{lab}.jsonl.gz"
            with gzip.open(q, "wt") as f:
                for x in retro[lab]:
                    f.write(json.dumps(x, sort_keys=True) + "\n")
        # F5 independent second pipeline
        t0 = time.time()
        a2, b2 = LOADER()
        segs2 = {"A_2010_2016": D.session_list(a2), "B_2017_2021": D.session_list(b2)}
        hashes2 = {lab: RecordStore(lab).extend(EN.run(ss, instrument="NQ", segment=lab)).seal().content_hash()
                   for lab, ss in segs2.items()}
        meta["F5_s"] = round(time.time() - t0, 1)
    finally:
        _active["on"] = False
    for p in sorted(BIG.glob("*.gz")):
        big_hashes[p.name] = G.sha256(p)
    # A4
    F1 = all(v["mismatches"] == 0 for v in f1.values())
    F5 = hashes == hashes2
    F6 = (sum(len(x) for x in allow.values()) == 0 and all(v["hash_identical"] and v["side_rows_visible_as_of_last"] == 0
                                                          for v in f6_mut.values()) and F1)
    integrity = F1 and F5 and F6 and not _refused
    f2_all = all(c["F2_sufficient"] for c in cells.values())
    f4_all = all(c["F4_pass"] for c in cells.values() if c["F2_sufficient"])
    verdict = ("NOT_FEASIBLE" if not integrity else "INSUFFICIENT_EVIDENCE" if not f2_all else
               "PARTIAL" if not f4_all else "FEASIBLE")
    summary = dict(verdict=verdict,
                   F=dict(F1=f1, F2={k: c["F2_sufficient"] for k, c in cells.items()},
                          F3_diagnostic={lab: results[lab]["F3_mean_confirmed_changes"] for lab in results},
                          F4={k: c["F4_pass"] for k, c in cells.items()}, F5=dict(pass_=F5, first=hashes, second=hashes2),
                          F6=dict(pass_=F6, allowlist=allow, mutation=f6_mut)),
                   cells=cells, segments=results, M8=m8,
                   isolation=dict(allowed_opens=sorted(set(_opens)), refused=_refused,
                                  limitation="Python-level opens only; native-library reads not observable"),
                   large_outputs=dict(dir=str(BIG), sha256=big_hashes),
                   governance_disclosure="D1 synthetic validation was NOT entirely blind: the SYN-4 v1.2 expectation was "
                                         "derived after the v1.1 observed value (0.734) was known (independent code and seed).",
                   meta=dict(meta, runtime_s=round(time.time() - t_start, 1),
                             environment=dict(python=platform.python_version(), numpy=np.__version__,
                                              pandas=pandas.__version__)))
    OUT.mkdir()
    (OUT / "d2_results.json").write_text(json.dumps(summary, indent=1, default=str) + "\n")
    print("verdict:", verdict, {k: (c["status_counts"]["CONFIRMED"], c["F4_pass"]) for k, c in cells.items()},
          "F1", F1, "F5", F5, "F6", F6, "refused", len(_refused))
    return 0


if __name__ == "__main__":
    sys.exit(main())

"""Descriptive tables from the catalogue (metadata only; no outcome). Writes pool_tables.json (write-once)."""
import json
from pathlib import Path
import pandas as pd
HERE = Path(__file__).resolve().parent
OUT = HERE / "pool_tables.json"
if OUT.exists():
    raise SystemExit("REFUSED: exists")
E = pd.read_parquet(HERE / "tpi_catalogue.parquet")
E["year"] = E.session.str[:4].astype(int)
tr = E[E.trap_role == "TRAP"]
n_sess = pd.read_csv(HERE / "session_audit.csv").query("excluded != excluded or excluded == ''") if False else None
A = pd.read_csv(HERE / "session_audit.csv").fillna({"excluded": ""})
inc = A[A.excluded == ""].groupby("segment").size().to_dict()
res = {}
res["trap_rows_by_type_segment_per_session"] = {f"{t}|{s}": round(float(v / inc[s]), 3) for (t, s), v in tr.groupby(["event_type", "segment"]).size().items()}
res["displacement_rejection_share"] = float((E.event_type == "RAPID_REJECTION").sum() / (E.event_type == "DISPLACEMENT").sum())
fixed = tr[tr.level_type.isin(["PD", "ON", "VA", "OR30"]) & tr.event_type.isin(["FAILED_BREAKOUT", "FAILED_ACCEPTANCE"])]
res["fixed_level_failures"] = dict(all=int(len(fixed)), primary=int(fixed.is_primary.sum()),
                                   primary_no_overlap=int((fixed.is_primary & (fixed.overlap_count == 0)).sum()),
                                   by_type_level={f"{a}|{b}": int(v) for (a, b), v in fixed[fixed.is_primary].groupby(["event_type", "level_type"]).size().items()},
                                   by_segment={k: int(v) for k, v in fixed[fixed.is_primary].segment.value_counts().items()})
cov = fixed[fixed.is_primary & (fixed.cov_post_s >= 300) & (fixed.cov_pre_s >= 300)]
res["fixed_level_failures_covered_5min_pre_post"] = dict(total=int(len(cov)), by_source={k: int(v) for k, v in cov.cov_source.value_counts().items()},
                                                        by_exposure={(k or "none"): int(v) for k, v in cov.exposure.value_counts().items()},
                                                        not_e1_signal=int((~cov.e1_signal_match).sum()),
                                                        by_type_level={f"{a}|{b}": int(v) for (a, b), v in cov.groupby(["event_type", "level_type"]).size().items()},
                                                        sessions=int(cov.session.nunique()))
res["trap_rows_by_year_per_session"] = {int(y): round(float(v / A[(A.excluded == "") & (A.session.str[:4].astype(int) == y)].shape[0]), 2) for y, v in tr.groupby("year").size().items()}
res["sweep_share_of_failed_breakouts"] = float((tr.subtype == "LIQUIDITY_SWEEP").sum() / (tr.event_type == "FAILED_BREAKOUT").sum())
res["coincident_cluster_level_pairs_top"] = {k: int(v) for k, v in E[E.cluster_id != ""].groupby("cluster_id").level_type.apply(lambda s: "+".join(sorted(s))).value_counts().head(10).items()}
res["u30_median_by_segment"] = {k: float(v) for k, v in E.groupby("segment").u30.median().items()}
res["u1_median_by_segment"] = {k: float(v) for k, v in E.groupby("segment").u1.median().items()}
OUT.write_text(json.dumps(res, indent=1))
print(json.dumps(res, indent=1))

"""Stage I.5 taxonomy + causal episode clustering + overlap edges + effective sample size (STAGE_I5_SPEC.md 1, 2, 5).

Reads only the Stage I catalogue (read-only). Writes derived files (write-once). No market data, no outcome.
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import s15lib as S  # noqa: E402

CAT = HERE.parent / "framework/tpi_catalogue.parquet"
CAT_SHA = "dc225a139cfc04624884ec4e1136472c1fce24b673e7b65bce5ed8e5d2dddcbd"
OUTS = ["s15_classes.parquet", "s15_episodes.parquet", "s15_overlap_edges.parquet", "taxonomy_cluster.json"]


def neff(ep, icc):
    per = ep.groupby("session").size()
    m = per.mean()
    return float(len(ep) / (1 + (m - 1) * icc)) if len(ep) else 0.0


def episode_table(pop, excl):
    g = pop.groupby("episode_id")
    ep = pd.DataFrame(dict(session=g.session.first(), side=g.side.first(), n_signals=g.size(),
                           first_breach=g.breach_idx.min(), last_event=g.event_idx.max(),
                           leader=g.apply(lambda x: x.sort_values("episode_rank").event_id.iloc[0]),
                           level_types=g.level_type.apply(lambda s: "+".join(sorted(set(s)))),
                           event_types=g.event_type.apply(lambda s: "+".join(sorted(set(s)))),
                           has_primary=g.research_class.apply(lambda s: bool((s == "PRIMARY").any())),
                           exploratory=g.exploratory_label.apply(lambda s: bool((s == "PREVIOUSLY_EXAMINED_EXPLORATORY_ONLY").any())),
                           segment=g.segment.first())).reset_index()
    ex = excl.groupby("session")
    conc = []
    for r in ep.itertuples(index=False):
        if r.session in ex.groups:
            x = ex.get_group(r.session)
            conc.append(int(((x.breach_idx <= r.last_event) & (x.event_idx >= r.first_breach)).sum()))
        else:
            conc.append(0)
    ep["concurrent_excluded_trap_rows"] = conc
    return ep


def main():
    for n in OUTS:
        if (HERE / n).exists():
            raise SystemExit(f"REFUSED: {n} exists (write-once)")
    E = pd.read_parquet(CAT)
    canon = E.sort_values("event_id").to_csv(index=False, float_format="%.10g").encode()
    assert hashlib.sha256(canon).hexdigest() == CAT_SHA, "Stage I catalogue changed"
    E["research_class"] = [S.research_class(a, b, c) for a, b, c in zip(E.event_type, E.level_type, E.subtype)]
    E["coincident_duplicate"] = ~E.is_primary
    cov5 = (E.cov_pre_s >= 300) & (E.cov_post_s >= 300)
    E["exploratory_label"] = np.where(cov5, "PREVIOUSLY_EXAMINED_EXPLORATORY_ONLY",
                                      np.where(E.exposure.fillna("") != "", "EXPOSED_CONTEXT", ""))
    pop = E[E.research_class.isin(["PRIMARY", "SECONDARY"]) & E.is_primary].copy()
    pop = S.cluster_events(pop)
    excl = E[(E.research_class == "EXCLUDED_CLASS") & (E.trap_role == "TRAP")]
    ep = episode_table(pop, excl)
    edges = S.interval_overlap_edges(pop)
    # parent-child and coincident edges
    rc = pop[pop.event_type == "RECLAIM"]
    fa = pop[pop.event_type == "FAILED_ACCEPTANCE"].set_index(["session", "level_name", "side", "episode"]).event_id
    pc = [(r.session, fa.get((r.session, r.level_name, r.side, r.episode)), r.event_id, "PARENT_CHILD")
          for r in rc.itertuples(index=False) if (r.session, r.level_name, r.side, r.episode) in fa.index]
    co = E[E.research_class.isin(["PRIMARY", "SECONDARY"]) & (E.cluster_id != "")]
    cc = []
    for cid, g in co.groupby("cluster_id"):
        prim = g[g.is_primary].event_id
        for x in g[~g.is_primary].event_id:
            cc.append((g.session.iloc[0], prim.iloc[0] if len(prim) else None, x, "COINCIDENT_LEVEL"))
    edges = pd.concat([edges, pd.DataFrame(pc + cc, columns=edges.columns)], ignore_index=True)
    # outputs
    cls = E[["event_id", "research_class", "coincident_duplicate", "exploratory_label"]].merge(
        pop[["event_id", "episode_id", "episode_rank"]], on="event_id", how="left")
    cls.to_parquet(HERE / "s15_classes.parquet", index=False)
    ep.to_parquet(HERE / "s15_episodes.parquet", index=False)
    edges.to_parquet(HERE / "s15_overlap_edges.parquet", index=False)
    # summary
    res = dict(catalogue_sha256_verified=CAT_SHA,
               class_counts={k: int(v) for k, v in E.research_class.value_counts().items()},
               class_counts_is_primary={k: int(v) for k, v in E[E.is_primary].research_class.value_counts().items()},
               population=dict(rows=int(len(pop)), by_type_level={f"{a}|{b}": int(v) for (a, b), v in pop.groupby(["event_type", "level_type"]).size().items()},
                               by_class_segment={f"{a}|{b}": int(v) for (a, b), v in pop.groupby(["research_class", "segment"]).size().items()},
                               coincident_duplicates_removed=int((E.research_class.isin(["PRIMARY", "SECONDARY"]) & ~E.is_primary).sum())),
               episodes=dict(total=int(len(ep)), with_primary=int(ep.has_primary.sum()),
                             signals_per_episode={int(k): int(v) for k, v in ep.n_signals.clip(upper=8).value_counts().sort_index().items()},
                             multi_signal_share=float((ep.n_signals > 1).mean()),
                             by_segment={k: int(v) for k, v in ep[ep.has_primary].segment.value_counts().items()},
                             sessions_with_primary_episode={k: int(v) for k, v in ep[ep.has_primary].groupby("segment").session.nunique().items()},
                             primary_episodes_per_session_mean={k: float(g.groupby("session").size().mean()) for k, g in ep[ep.has_primary].groupby("segment")},
                             level_type_combos_top={k: int(v) for k, v in ep.level_types.value_counts().head(8).items()},
                             share_with_concurrent_excluded_trap=float((ep.concurrent_excluded_trap_rows > 0).mean()),
                             share_primary_with_concurrent_excluded_trap=float((ep[ep.has_primary].concurrent_excluded_trap_rows > 0).mean())),
               overlap_edges={k: int(v) for k, v in edges.relation.value_counts().items()},
               population_rows_with_any_interval_overlap=float(pop.event_id.isin(set(edges[edges.relation != "COINCIDENT_LEVEL"].event_a) | set(edges[edges.relation != "COINCIDENT_LEVEL"].event_b)).mean()),
               episodes_with_cross_side_overlap=int(len(set(pop.set_index("event_id").episode_id.reindex(edges[edges.relation == "OPPOSITE_SIDE"].event_a)))),
               exploratory=dict(primary_rows=int(((pop.research_class == "PRIMARY") & (pop.exploratory_label == "PREVIOUSLY_EXAMINED_EXPLORATORY_ONLY")).sum()),
                                all_population_rows=int((pop.exploratory_label == "PREVIOUSLY_EXAMINED_EXPLORATORY_ONLY").sum()),
                                episodes=int(ep.exploratory.sum()), primary_episodes=int((ep.exploratory & ep.has_primary).sum()),
                                sessions=int(ep[ep.exploratory].session.nunique())),
               n_eff={}, sensitivity={})
    for seg in ("2010-2016", "2017-2021", "all"):
        e = ep[ep.has_primary] if seg == "all" else ep[ep.has_primary & (ep.segment == seg)]
        res["n_eff"][seg] = dict(primary_episodes=int(len(e)), sessions=int(e.session.nunique()),
                                 mean_episodes_per_session=float(e.groupby("session").size().mean()),
                                 icc0_05=neff(e, 0.05), icc0_20=neff(e, 0.20))
    xe = ep[ep.exploratory & ep.has_primary]
    res["n_eff"]["exploratory_covered"] = dict(primary_episodes=int(len(xe)), sessions=int(xe.session.nunique()),
                                               icc0_05=neff(xe, 0.05), icc0_20=neff(xe, 0.20))
    base = E[E.research_class.isin(["PRIMARY", "SECONDARY"]) & E.is_primary]
    for G in (15, 30, 60):
        for D in (0.25, 0.5, 1.0):
            c = S.cluster_events(base, G, D)
            res["sensitivity"][f"G{G}_D{D}"] = int(c.episode_id.nunique())
    (HERE / "taxonomy_cluster.json").write_text(json.dumps(res, indent=1, default=str))
    print(json.dumps(res, indent=1, default=str))


if __name__ == "__main__":
    main()

"""Unit construction for Stage II design scripts: an exact copy of the unit/covariate block of matching_balance.main()
(frozen at commit bcd87c7), factored out so Amendment A1 uses identical units. No order-flow data, no outcome."""
from matching_balance import *  # noqa: F401,F403
from matching_balance import B, M, S, T, TPI, FIXED, family, causal_clear, covered, np, pd  # noqa: F401


def build_units():
    E = pd.read_parquet(TPI / "framework/tpi_catalogue.parquet")
    C = pd.read_parquet(TPI / "stage1_5/s15_classes.parquet")
    E = E.merge(C[["event_id", "research_class", "episode_id", "episode_rank"]], on="event_id")
    pop = E[E.research_class.isin(["PRIMARY", "SECONDARY"])]
    prim = E[(E.research_class == "PRIMARY") & E.is_primary & E.episode_id.notna()]
    real = prim.sort_values(["episode_id", "episode_rank"]).groupby("episode_id").head(1).copy()
    real["level_family"] = real.level_type
    real["avail"] = np.where(real.level_type == "OR30", 30, 0)
    P = pd.read_parquet(TPI / "stage1_5/placebo_events.parquet")
    PP = P[P.event_type.isin(["FAILED_BREAKOUT", "FAILED_ACCEPTANCE"])].copy()
    PP = S.cluster_events(PP.assign(level_type="PLACEBO"))
    plc = PP[PP.episode_rank == 1].copy()
    plc["level_family"] = plc.level_name.map(family)
    plc["avail"] = np.where(plc.level_family == "OR30", 30, 0)
    plc["eligible"] = causal_clear(plc, pop)
    acc = E[(E.event_type == "ACCEPTANCE") & E.level_type.isin(FIXED) & E.is_primary].copy()
    acc["level_family"] = acc.level_type
    acc["avail"] = np.where(acc.level_type == "OR30", 30, 0)
    fails = E[(E.research_class == "PRIMARY")]
    rb = {s: g.event_idx.values for s, g in fails.groupby("session")}
    acc["eligible"] = [not ((rb.get(s, np.array([])) >= b - 30) & (rb.get(s, np.array([])) <= e)).any()
                       for s, b, e in zip(acc.session, acc.breach_idx, acc.event_idx)]
    fi = {s: g[["breach_idx", "event_idx"]].values for s, g in fails.groupby("session")}
    acc["contam_interval"] = [bool(s in fi and ((fi[s][:, 0] <= e) & (fi[s][:, 1] >= b)).any()) for s, b, e in zip(acc.session, acc.breach_idx, acc.event_idx)]
    # covariates from price bars (bars <= event bar; X1-X3 use bars < breach)
    nq_a, nq_b = B.load_nq()
    sess = {}
    for seg, df in (("2010-2016", nq_a), ("2017-2021", nq_b)):
        Ss = B.build_sessions(df)
        for d, s in Ss.items():
            sess[str(d.date())] = s
    for X in (real, plc, acc):
        x1, x2, x3 = [], [], []
        for r in X.itertuples():
            s = sess[r.session]
            b, L, sd, u30 = int(r.breach_idx), float(r.level), int(r.side), float(r.u30)
            x1.append(M.pre_range(s["h"], s["l"], b, u30))
            x2.append(M.approach(s["c"], b, sd, u30))
            x3.append(M.touches_post_avail(s["h"], s["l"], s["c"], L, sd, 0.5 * u30, int(r.avail), b, T.touch_episodes))
        X["X1_pre_range"], X["X2_approach"], X["X3_touches"] = x1, x2, x3
        X["X4_log_u30"] = np.log(X.u30.astype(float))
        X["X5_log_pen"] = np.log1p(X.penetration_u30.astype(float))
        X["X6_log_bars"] = np.log1p(X.bars_breach_to_event.astype(float))
        X["X7_minute"] = X.breach_idx.astype(float)
        X["X8_year"] = X.session.str[:4].astype(int)
        X["time_band"] = [M.time_band(int(b)) for b in X.breach_idx]
    for X in (real, plc, acc):
        X["vol_tercile"] = X.groupby("segment").u30.transform(lambda s: pd.qcut(s.rank(method="first"), 3, labels=False))
    real["ctrl_id"] = real.event_id
    plc["ctrl_id"] = plc.event_id
    acc["ctrl_id"] = acc.event_id
    cov, _ = B.coverage_windows()
    for X in (real, plc, acc):
        X["covered"] = covered(X, cov)
    real["exploratory"] = real.covered
    return real, plc, acc

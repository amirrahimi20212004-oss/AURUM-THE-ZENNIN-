"""Hand-constructed tests of the frozen definitions (prereg v1.1 §2.1-§2.4). No generator statistics."""
import numpy as np

from sui1 import state as ST
from sui1 import transitions as TR

INS = ST.INSUF


# ---------------------------------------------------------------- state
def test_thresholds_inclusive():
    assert ST.raw_vol(0.70) == "contracting" and ST.raw_vol(1.50) == "expanding" and ST.raw_vol(1.0) == "neutral"
    assert ST.raw_vol(None) == INS
    assert ST.raw_dir(2.0) == "directional_up" and ST.raw_dir(-2.0) == "directional_down"
    assert ST.raw_dir(0.5) == "balanced" and ST.raw_dir(-0.5) == "balanced" and ST.raw_dir(1.0) == "intermediate"


def test_confirmation_rule():
    seq = ["neutral", "contracting", "contracting", "neutral", "contracting", "expanding", "expanding", INS, INS]
    conf, raw = [], []
    for x in seq:
        raw.append(x)
        conf.append(ST.confirm(raw, conf[-1] if conf else None))
    assert conf == [INS, INS, "contracting", "contracting", "contracting", "contracting", "expanding", "expanding", INS]


def test_fixed_windows_undefined_if_any_invalid():
    h = [(True, 1.0, 0.001, 0.002)] * 3 + [(False, None, None, None)] + [(True, 0.5, 0.0, 0.002)] * 3
    assert ST.window_S(h) is None                       # positions k-3..k include the invalid one
    assert ST.window_S(h + [(True, 0.6, 0.0, 0.002)]) == float(np.median([0.5, 0.5, 0.5, 0.6]))
    assert ST.window_D(h + [(True, 0.6, 0.0, 0.002)] * 2) is None
    assert ST.window_F(h[:4]) is None


def test_D_and_F_formula():
    h = [(True, 1.0, 0.001, 0.002)] * 6
    assert abs(ST.window_D(h) - 0.006 / np.sqrt(6 * 0.002 ** 2)) < 1e-12
    assert abs(ST.window_F(h) - 0.002 / np.sqrt(2 * 0.002 ** 2)) < 1e-12


def _bars(ok=True, H=101.0, L=100.0, O=100.0, C=100.5):
    n = 13
    return dict(basic_ok=np.full(n, ok), H=np.full(n, H), L=np.full(n, L), O=np.full(n, O), C=np.full(n, C))


def test_baseline_requires_20_sessions_and_15_usable():
    assert not ST.baseline([_bars()] * 19)["has"]
    b = ST.baseline([_bars(C=100.0)] * 20)
    assert b["has"] and not b["ok"].any()                # r = 0 exactly -> sd = 0 -> invalid
    mix = [_bars(C=100.0 + 0.1 * i) for i in range(15)] + [_bars(ok=False)] * 5
    assert ST.baseline(mix)["ok"].all()
    mix14 = [_bars(C=100.0 + 0.1 * i) for i in range(14)] + [_bars(ok=False)] * 6
    assert not ST.baseline(mix14)["ok"].any()


# ---------------------------------------------------------------- transitions
def drive(tt, confs, trigs, bs=None, sess="S"):
    """Feed one session of evaluations. confs[k] = confirmed at k; trigs[k] = trigger value or None."""
    trk = TR.TypeTracker(tt)
    out, hist = [], []
    bs = bs if bs is not None else list(range(len(confs)))
    for k, (c, t) in enumerate(zip(confs, trigs)):
        out += trk.step(k_pos=k, sess=sess, b=bs[k], t_ns=1000 + k, conf_hist_prev=list(hist), conf_k=c,
                        trig_value=t, base_rec={})
        hist.append(c)
    return out


def statuses(out):
    return [(r["kind"], r.get("status") or r.get("disposition"), r["b"]) for r in out]


def test_ce_confirmed_within_window():
    confs = ["contracting"] * 6 + ["contracting", "neutral", "expanding"] + ["expanding"] * 4
    trigs = [None] * 6 + [2.0] + [None] * 6
    s = statuses(drive(TR.CE, confs, trigs))
    assert ("SIGNAL", "OPENED", 6) in s and ("TRANSITION", "CANDIDATE", 6) in s and ("TRANSITION", "CONFIRMED", 8) in s


def test_ce_failed_reverted_and_other():
    confs = ["contracting"] * 13
    trigs = [None] * 5 + [1.6] + [None] * 7
    assert ("TRANSITION", "FAILED_REVERTED", 8) in statuses(drive(TR.CE, confs, trigs))
    confs2 = ["contracting"] * 6 + ["neutral"] * 7
    assert ("TRANSITION", "FAILED_OTHER", 8) in statuses(drive(TR.CE, confs2, trigs))


def test_no_source_and_suppressed_and_same_eval_terminal():
    confs = ["neutral"] * 13
    s = statuses(drive(TR.CE, confs, [None] * 3 + [1.7] + [None] * 9))
    assert ("SIGNAL", "NO_SOURCE_CONDITION", 3) in s and not any(x[1] == "CANDIDATE" for x in s)
    confs = ["contracting"] * 13
    trigs = [None] * 2 + [1.6, 1.6, None, 1.6] + [None] * 7        # t1=2; open through t1+3=5 (closed interval)
    s = statuses(drive(TR.CE, confs, trigs))
    assert ("SIGNAL", "SUPPRESSED_CANDIDATE_OPEN", 3) in s
    assert ("TRANSITION", "FAILED_REVERTED", 5) in s and ("SIGNAL", "SUPPRESSED_CANDIDATE_OPEN", 5) in s


def test_source_blocked_by_intervening_target_and_window_13():
    hist = ["contracting", "expanding"]
    assert not TR.source_holds(hist, TR.CE)
    assert TR.source_holds(["contracting"] + ["neutral"] * 12, TR.CE)
    assert not TR.source_holds(["contracting"] + ["neutral"] * 13, TR.CE)


def test_censored_at_session_end_including_t1_at_12():
    confs = ["contracting"] * 13
    s = statuses(drive(TR.CE, confs, [None] * 11 + [1.6, None]))
    assert ("TRANSITION", "CENSORED", 12) in s
    s = statuses(drive(TR.CE, confs, [None] * 12 + [1.6]))
    assert s[-2:] == [("TRANSITION", "CANDIDATE", 12), ("TRANSITION", "CENSORED", 12)]


def test_bd_sign_and_opposite_direction_failed_other():
    confs = ["balanced"] * 6 + ["intermediate", "directional_up", "directional_up"] + ["directional_up"] * 4
    out = drive(TR.BD, confs, [None] * 6 + [2.3] + [None] * 6)
    conf = [r for r in out if r.get("status") == "CONFIRMED"]
    assert conf and conf[0]["sign"] == 1 and conf[0]["b"] == 7
    out = drive(TR.BD, ["balanced"] * 6 + ["directional_down"] * 7, [None] * 6 + [2.3] + [None] * 6)
    assert [r["status"] for r in out if r["kind"] == "TRANSITION"] == ["CANDIDATE", "FAILED_OTHER"]


def test_reversion_after_confirmation():
    confs = ["contracting"] * 4 + ["neutral", "expanding", "neutral", "contracting"] + ["neutral"] * 5
    out = drive(TR.CE, confs, [None] * 4 + [1.9] + [None] * 8)
    s = statuses(out)
    assert ("TRANSITION", "CONFIRMED", 5) in s and ("REVERSION", "REVERTED_AFTER_CONFIRMATION", 7) in s
    assert sum(1 for x in s if x[0] == "REVERSION") == 1

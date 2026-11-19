"""Transition lifecycle (prereg v1.1 §2.4): versioned candidates, signal events, post-confirmation reversions.

A TypeTracker is fed one evaluation at a time (causal). It never sees future evaluations.
"""
from __future__ import annotations

from dataclasses import dataclass, field

SOURCE_WIN = 13


@dataclass(frozen=True)
class TType:
    name: str
    C: int
    source: str
    targets: tuple
    threshold: float
    signed: bool


CE = TType("C->E", 3, "contracting", ("expanding",), 1.50, False)
BD = TType("B->D", 6, "balanced", ("directional_up", "directional_down"), 2.0, True)


def source_holds(conf_hist: list[str], tt: TType) -> bool:
    """conf_hist: chain confirmed values for positions < k (i.e. up to k-1). Window [k-13, k-1] within the chain."""
    w = conf_hist[-SOURCE_WIN:]
    jstar = None
    for j in range(len(w) - 1, -1, -1):
        if w[j] == tt.source:
            jstar = j
            break
    if jstar is None:
        return False
    return not any(x in tt.targets for x in w[jstar + 1:])


def _target_hit(conf: str, tt: TType, sign: int) -> bool:
    if conf not in tt.targets:
        return False
    if not tt.signed:
        return True
    return (conf == "directional_up") == (sign > 0)


@dataclass
class TypeTracker:
    tt: TType
    open: dict | None = None
    confirmed_watch: list = field(default_factory=list)       # candidates confirmed this session, awaiting reversion
    terminal_at_k: str | None = None

    def step(self, *, k_pos: int, sess: str, b: int, t_ns: int, conf_hist_prev: list[str], conf_k: str,
             trig_value: float | None, base_rec: dict) -> list[dict]:
        """One evaluation. conf_hist_prev = confirmed values at chain positions < k; conf_k = confirmed at k."""
        tt, out = self.tt, []
        ev = dict(base_rec, type=tt.name, session=sess, b=b, event_time=t_ns, available_time=t_ns)
        # 2. open candidate: confirm / fail
        closed_here = False
        if self.open is not None and self.open["session"] == sess and self.open["t1_pos"] < k_pos:
            c = self.open
            if k_pos <= c["t1_pos"] + tt.C and _target_hit(conf_k, tt, c["sign"]):
                out.append(dict(ev, kind="TRANSITION", candidate_id=c["id"], version=1, status="CONFIRMED",
                                t1_b=c["t1_b"], sign=c["sign"], duration=k_pos - c["t1_pos"]))
                self.confirmed_watch.append(dict(id=c["id"], t2_pos=k_pos, session=sess))
                self.open, closed_here = None, True
            elif k_pos == c["t1_pos"] + tt.C:
                st = "FAILED_REVERTED" if conf_k == tt.source else "FAILED_OTHER"
                out.append(dict(ev, kind="TRANSITION", candidate_id=c["id"], version=1, status=st,
                                t1_b=c["t1_b"], sign=c["sign"], duration=None))
                self.open, closed_here = None, True
        # 3. trigger -> signal event (+ candidate)
        if trig_value is not None and abs(trig_value) >= tt.threshold and (tt.signed or trig_value >= tt.threshold):
            if self.open is not None or closed_here:
                disp = "SUPPRESSED_CANDIDATE_OPEN"
            elif not source_holds(conf_hist_prev, tt):
                disp = "NO_SOURCE_CONDITION"
            else:
                disp = "OPENED"
            cid = f"{tt.name}|{sess}|{b}" if disp == "OPENED" else None
            out.append(dict(ev, kind="SIGNAL", value=float(trig_value), disposition=disp, candidate_id=cid))
            if disp == "OPENED":
                sign = (1 if trig_value > 0 else -1) if tt.signed else 0
                self.open = dict(id=cid, t1_pos=k_pos, t1_b=b, sign=sign, session=sess)
                out.append(dict(ev, kind="TRANSITION", candidate_id=cid, version=0, status="CANDIDATE",
                                t1_b=b, sign=sign, duration=None))
        # 4. post-confirmation reversion (diagnostic)
        keep = []
        for w in self.confirmed_watch:
            if w["session"] != sess:
                continue
            if w["t2_pos"] < k_pos and conf_k == tt.source:
                out.append(dict(ev, kind="REVERSION", candidate_id=w["id"], status="REVERTED_AFTER_CONFIRMATION",
                                delay=k_pos - w["t2_pos"]))
            else:
                keep.append(w)
        self.confirmed_watch = keep
        # 5. session end
        if b == 12 and self.open is not None:
            c = self.open
            out.append(dict(ev, kind="TRANSITION", candidate_id=c["id"], version=1, status="CENSORED",
                            t1_b=c["t1_b"], sign=c["sign"], duration=None))
            self.open = None
        if b == 12:
            self.confirmed_watch = []
        return out

    def is_open(self) -> bool:
        return self.open is not None

    def reset_chain(self):
        """Candidates never cross sessions; at a chain break any open candidate was already censored at b = 12."""
        self.open, self.confirmed_watch = None, []

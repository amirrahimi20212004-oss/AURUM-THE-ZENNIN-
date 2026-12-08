"""M-R1 replay engine: strictly advancing clock; each step sees only store.view(now).

Steps: a DECISION step at each session's RTH close + 2 s; an EVALUATION step when that decision's outcome becomes
available (next 09:30 bar end + 1 s). At evaluation steps the evaluator and investigator run; records go to
separate hash-chained logs. Nothing is ever rewritten. Rerunning with identical inputs yields identical log heads.
"""
from __future__ import annotations

import json
from pathlib import Path

import cycle
import investigate as INV
import outcomes as OUT
from knowledge import KnowledgeBase
from ledger import ChainLog
from pit_store import NS, PITStore


class ReplayClock:
    def __init__(self, steps: list[tuple[int, str, str]]):
        self.steps = sorted(steps)
        self.now = None

    def __iter__(self):
        for t, kind, key in self.steps:
            if self.now is not None and t < self.now:
                raise RuntimeError("clock cannot move backwards")
            self.now = t
            yield t, kind, key


def run(store: PITStore, sessions: list[str], out_dir: Path, code_version: str = "unversioned",
        policy: dict | None = None, kb: KnowledgeBase | None = None) -> dict:
    """`kb` is the research knowledge base. It is read only through kb.advise(t, ...) / kb.check_proposal(t, ...), so
    a finding learned after the replay clock's current time is invisible. Advisories never change the action."""
    policy = policy or cycle.POLICY
    kb = KnowledgeBase.load() if kb is None else kb
    out_dir = Path(out_dir)
    for f in out_dir.glob("*.jsonl"):
        f.unlink()
    logs = {k: ChainLog(out_dir / f"{k}.jsonl") for k in ("decisions", "evaluations", "investigations", "proposals")}
    store_hash = store.content_hash()
    sess_facts = {f.event_time: f for f in store.facts if f.series == "cme.rth_session"}
    steps = []
    for s in sessions:
        f = sess_facts[s]
        t0 = int(f.value)
        steps.append((t0 + 390 * 60 * NS + 2 * NS, "1_DECIDE", s))
        nxt = json.loads(f.payload)["next_t0"]
        if nxt:
            steps.append((OUT.exit_time(nxt), "2_EVALUATE", s))
    clock = ReplayClock(steps)
    pending: dict[str, dict] = {}
    summary = dict(decisions=0, actions={}, evaluations=0, investigations=0, proposals=0)
    for t, kind, s in clock:
        v = store.view(t)
        if kind == "1_DECIDE":
            obs = cycle.observe(v, s)
            rel = cycle.relevance(v, obs)
            fc = cycle.forecast(obs, rel)
            if fc.get("status") == "OK":
                fc["cost_stress"] = cycle.cost_points(int(s[:4]), stress=True)
            dec = cycle.decide(obs, fc, policy)
            know = kb.advise(t, cycle.knowledge_context(obs))
            obs_rec = {k: v_ for k, v_ in obs.data.items() if k not in ("overnight_history", "overnight_history_dates")}
            obs_rec["overnight_history_n"] = len(obs.data.get("overnight_history", []))
            rec = logs["decisions"].append(dict(
                kind="DECISION", t=t, t_et=str(__import__("pandas").Timestamp(t, tz="UTC").tz_convert("America/New_York")),
                session=s, session_t0=int(sess_facts[s].value), next_t0=obs.data.get("next_t0"),
                exit_available_at=OUT.exit_time(obs.data["next_t0"]) if obs.data.get("next_t0") else None,
                instrument="NQ.c.0 (CME, continuous front month)", horizon="overnight: RTH close -> next RTH open",
                store_hash=store_hash, as_of=v.as_of, observation=obs_rec, unavailable=obs.unavailable,
                evidence_fact_ids=obs.used_fact_ids, relevance=rel, forecast=fc, decision=dec, knowledge=know,
                policy=policy, code_version=code_version, ai_note=None))
            pending[s] = rec
            summary["decisions"] += 1
            summary["actions"][dec["action"]] = summary["actions"].get(dec["action"], 0) + 1
        else:
            dec = pending.pop(s)
            if dec["forecast"].get("status") != "OK":
                continue
            ev = OUT.evaluate(v, dec)
            erec = logs["evaluations"].append(dict(kind="EVALUATION", t=t, **ev))
            summary["evaluations"] += 1
            trig = INV.triggered(dec, ev)
            if trig:
                attr = INV.attribute(v, dec, ev)
                irec = logs["investigations"].append(dict(kind="INVESTIGATION", t=t, decision_id=dec["record_hash"],
                                                          evaluation_id=erec["record_hash"], session=s,
                                                          triggers=trig, **attr))
                summary["investigations"] += 1
                prop = INV.propose(dec, ev, attr)
                if prop:
                    prop["knowledge_check"] = kb.check_proposal(
                        t, prop.get("tags", []), "NQ", cycle.CND.labels(dec["observation"].get("conditions", {})))
                    logs["proposals"].append(dict(kind="PROPOSAL", t=t, investigation_id=irec["record_hash"], **prop))
                    summary["proposals"] += 1
    summary["log_heads"] = {k: lg.head() for k, lg in logs.items()}
    return summary


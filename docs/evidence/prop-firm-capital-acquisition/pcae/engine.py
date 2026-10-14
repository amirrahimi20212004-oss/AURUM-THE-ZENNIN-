"""Vectorised stochastic lifecycle and cash-flow engine.

All Monte Carlo paths (and, within a path, all parallel account slots) are
advanced together, one trading day at a time, one trade at a time within the
day. Account equity and real cash are kept strictly apart: only fees paid and
payouts actually received move the cash ledger.

    ACTUAL NET CASH = PAYOUTS RECEIVED (incl. fee refunds) - FEES PAID

State codes per slot: -1 = no account (AVAILABLE), 0..E-1 = evaluation stage,
E = FUNDED_ACTIVE (payout eligibility, request, pending and receipt are flags
inside the funded state).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

import numpy as np

from .models import Scenario, Stage

DD_CODE = {"static": 0, "eod_trailing": 1, "intraday_trailing": 2, "closed_trailing": 3}
DLL_CODE = {"none": 0, "hard_breach": 1, "soft_day_stop": 2}
INF = np.inf


@dataclass
class Result:
    scenario: Scenario
    fees: np.ndarray  # (N,) total fees paid
    received: np.ndarray  # (N,) cash received (trader share of payouts + refunds)
    refunds: np.ndarray  # (N,) part of ``received`` that is a fee refund
    purchases: np.ndarray  # (N,)
    payouts_received: np.ndarray  # (N,) count
    payouts_requested: np.ndarray  # (N,) count
    payouts_denied: np.ndarray  # (N,) count
    first_payout_day: np.ndarray  # (N,) trading day the first payout cash arrived, -1 = never
    stage_passes: np.ndarray  # (N, E) passes per evaluation stage
    funded_activations: np.ndarray  # (N,)
    eval_breaches: np.ndarray
    eval_expiries: np.ndarray
    funded_breaches: np.ndarray
    retirements: np.ndarray
    active_end: np.ndarray  # (N,) accounts still open at the horizon
    exhausted: np.ndarray  # (N,) bool: no open account and cannot afford another purchase
    checkpoint_net: dict[int, np.ndarray]  # day -> (N,) net cash at that day
    checkpoint_first: dict[int, np.ndarray]  # day -> (N,) bool first payout received by that day
    ledger: list[dict[str, Any]] = field(default_factory=list)

    @property
    def net(self) -> np.ndarray:
        return self.received - self.fees


def _stage_arrays(stages: tuple) -> dict[str, np.ndarray]:
    def arr(f, default=np.nan):
        return np.array([default if f(s) is None else f(s) for s in stages], dtype=float)

    return {
        "target": np.array([INF if s.target is None else s.target for s in stages], dtype=float),
        "dd": arr(lambda s: s.dd),
        "dd_type": np.array([DD_CODE[s.dd_type] for s in stages]),
        "lock": np.array([INF if s.dd_lock is None else s.dd_lock for s in stages], dtype=float),
        "eod_only": np.array([s.enforcement == "end_of_day" for s in stages]),
        "dll": np.array([INF if s.dll is None else s.dll for s in stages], dtype=float),
        "dll_type": np.array([DLL_CODE[s.dll_type] for s in stages]),
        "cons": np.array([INF if s.consistency is None else s.consistency for s in stages], dtype=float),
        "min_days": np.array([s.min_days for s in stages]),
        "max_days": np.array([10**9 if s.max_days is None else s.max_days for s in stages]),
    }


def simulate(sc: Scenario) -> Result:
    p, tm, rk, po, bz = sc.product, sc.trades, sc.risk, sc.payout, sc.business
    p.validate()
    rng = np.random.default_rng(sc.seed)
    N, S, H, K = sc.n_paths, bz.slots, bz.horizon_days, max(1, tm.trades_per_day)
    E = len(p.evaluation)
    R = _stage_arrays(p.stages)
    pr = p.payout
    size = float(p.size)
    attempt_fee = p.fee
    reattempt_fee = p.fee if p.reset_fee is None else min(p.fee, p.reset_fee)

    # ---- per-slot account state ------------------------------------------------------
    stage = np.full((N, S), -1, dtype=np.int64)
    bal = np.zeros((N, S))
    peak = np.zeros((N, S))
    thr = np.zeros((N, S))
    locked = np.zeros((N, S), dtype=bool)
    days = np.zeros((N, S), dtype=np.int64)
    best = np.zeros((N, S))
    cyc_days = np.zeros((N, S), dtype=np.int64)
    qual = np.zeros((N, S), dtype=np.int64)
    cyc_best = np.zeros((N, S))
    cyc_start = np.zeros((N, S))
    npay = np.zeros((N, S), dtype=np.int64)  # payouts requested on this account
    nrecv = np.zeros((N, S), dtype=np.int64)  # payouts received on this account
    pend_amt = np.zeros((N, S))
    pend_left = np.zeros((N, S), dtype=np.int64)
    pend_idx = np.zeros((N, S), dtype=np.int64)
    streak = np.zeros((N, S), dtype=np.int64)
    bill = np.zeros((N, S), dtype=np.int64)  # trading days since the last recurring charge
    slot_fee = np.zeros((N, S))  # purchase fee paid for the slot's current account (for refunds)
    refunded = np.zeros((N, S), dtype=bool)
    vol = np.ones((N, S))  # garch-style volatility multiplier

    # ---- per-path cash and outcome counters --------------------------------------------
    fees = np.zeros(N)
    received = np.zeros(N)
    refunds = np.zeros(N)
    purchases = np.zeros(N, dtype=np.int64)
    pay_recv = np.zeros(N, dtype=np.int64)
    pay_req = np.zeros(N, dtype=np.int64)
    pay_den = np.zeros(N, dtype=np.int64)
    first_day = np.full(N, -1, dtype=np.int64)
    stage_passes = np.zeros((N, max(E, 1)), dtype=np.int64)
    fund_act = np.zeros(N, dtype=np.int64)
    ev_breach = np.zeros(N, dtype=np.int64)
    ev_expire = np.zeros(N, dtype=np.int64)
    fu_breach = np.zeros(N, dtype=np.int64)
    retired = np.zeros(N, dtype=np.int64)
    ck_net: dict[int, np.ndarray] = {}
    ck_first: dict[int, np.ndarray] = {}
    ledger: list[dict[str, Any]] = []
    L = sc.log_paths

    def cash() -> np.ndarray:
        return bz.budget - fees + (received if bz.reinvest else 0.0)

    def log(day: int, mask: np.ndarray, event: str, amount: np.ndarray | None = None) -> None:
        if L <= 0:
            return
        idx = np.argwhere(mask[:L] if mask.ndim == 2 else mask[:L, None])
        for i, s in idx:
            ledger.append({"path": int(i), "day": day, "slot": int(s), "event": event,
                           "amount": None if amount is None else float(amount[i, s] if amount.ndim == 2 else amount[i]),
                           "fees_cum": float(fees[i]), "received_cum": float(received[i])})

    def open_stage(mask: np.ndarray, code: int) -> None:
        """Start stage ``code`` on masked slots with a fresh balance."""
        st = R
        stage[mask] = code
        bal[mask] = 0.0
        peak[mask] = 0.0
        thr[mask] = -st["dd"][code]
        locked[mask] = False
        days[mask] = 0
        best[mask] = 0.0
        cyc_days[mask] = 0
        qual[mask] = 0
        cyc_best[mask] = 0.0
        cyc_start[mask] = 0.0
        npay[mask] = 0
        nrecv[mask] = 0
        pend_amt[mask] = 0.0
        pend_left[mask] = 0
        streak[mask] = 0
        bill[mask] = 0

    def close(mask: np.ndarray) -> None:
        stage[mask] = -1
        pend_amt[mask] = 0.0
        pend_left[mask] = 0

    def gather(name: str) -> np.ndarray:
        """Stage rule for every slot (slots without an account get stage 0's value; masked out later)."""
        return R[name][np.clip(stage, 0, E)]

    def draw_uniform() -> np.ndarray:
        common = rng.random((N, 1))
        own = rng.random((N, S))
        if S == 1 or bz.correlation >= 1.0:
            return np.broadcast_to(common, (N, S)).copy()
        if bz.correlation <= 0.0:
            return own
        return np.where(rng.random((N, S)) < bz.correlation, common, own)

    def draw_outcome() -> np.ndarray:
        u = draw_uniform()
        if tm.kind == "binary":
            out = np.where(u < tm.p_win, tm.win_r, -tm.loss_r)
            if tm.gap_prob > 0:
                g = rng.random((N, S)) < tm.gap_prob
                out = np.where((out < 0) & g, -tm.gap_r, out)
            return out - tm.cost_r
        if tm.kind in ("gauss", "garch", "student_t"):
            from scipy.special import ndtri  # inverse normal CDF keeps the shared-signal correlation

            z = ndtri(np.clip(u, 1e-12, 1 - 1e-12))
            if tm.kind == "student_t":
                chi = rng.chisquare(tm.df, (N, 1)) if bz.correlation >= 1.0 else rng.chisquare(tm.df, (N, S))
                z = z / np.sqrt(chi / tm.df) * np.sqrt((tm.df - 2) / tm.df)
            x = tm.mean_r + tm.sd_r * z * (vol if tm.kind == "garch" else 1.0)
            return np.maximum(x, -tm.gap_cap_r) - tm.cost_r
        if tm.kind == "empirical":
            arr = np.asarray(tm.samples, dtype=float)
            idx = np.minimum((u * len(arr)).astype(np.int64), len(arr) - 1)
            last_idx[0] = idx
            return arr[idx]
        raise ValueError(f"unknown trade model {tm.kind}")

    last_idx: list[np.ndarray | None] = [None]
    emp_mae = np.asarray(tm.sample_mae, dtype=float) if tm.sample_mae else None
    emp_mfe = np.asarray(tm.sample_mfe, dtype=float) if tm.sample_mfe else None
    checkpoints = sorted({int(c) for c in bz.checkpoints})
    funded_code = E

    for t in range(H):
        # ---- 0. purchases (sequentially across slots so cash is respected) ----------------
        for s in range(S):
            want = stage[:, s] == -1
            if bz.max_purchases is not None:
                want &= purchases < bz.max_purchases
            fee_now = np.where(purchases == 0, attempt_fee, reattempt_fee)
            up_front = fee_now + (p.activation_fee if E == 0 else 0.0)
            want &= cash() - up_front >= bz.stop_below_cash - 1e-9
            if want.any():
                fees[want] += up_front[want]
                purchases[want] += 1
                m = np.zeros((N, S), dtype=bool)
                m[:, s] = want
                slot_fee[m] = np.broadcast_to(fee_now[:, None], (N, S))[m]
                refunded[m] = False
                open_stage(m, 0 if E > 0 else funded_code)
                if E == 0:
                    fund_act[want] += 1
                log(t, m, "PURCHASE", np.broadcast_to(up_front[:, None], (N, S)))

        has = stage >= 0
        in_eval = has & (stage < E)
        funded = has & (stage == funded_code)
        funded_at_open = funded.copy()  # only days traded as a funded account count toward payout cycles

        # ---- 0b. recurring charges --------------------------------------------------------
        bill[has] += 1
        due = has & (bill > 21)
        if p.billing == "monthly":
            charge = due & in_eval
            if charge.any():
                fees += (charge * p.fee).sum(axis=1)
                log(t, charge, "MONTHLY_FEE", np.full((N, S), p.fee))
        if p.funded_monthly_fee:
            charge = due & funded
            if charge.any():
                fees += (charge * p.funded_monthly_fee).sum(axis=1)
                log(t, charge, "FUNDED_MONTHLY_FEE", np.full((N, S), p.funded_monthly_fee))
        bill[due] = 1

        # ---- 1. trading -------------------------------------------------------------------
        if tm.kind == "garch":
            shock = rng.standard_normal((N, 1)) if bz.correlation >= 1.0 else rng.standard_normal((N, S))
            vol = np.exp(tm.garch_persistence * np.log(vol) + tm.garch_vol_of_vol * shock
                         - 0.5 * tm.garch_vol_of_vol ** 2 / (1 + tm.garch_persistence))
        pending = pend_left > 0
        trading = has & ~(pending & po.stop_while_pending)
        start_bal = bal.copy()
        traded = np.zeros((N, S), dtype=bool)
        stopped = ~trading
        breach = np.zeros((N, S), dtype=bool)
        dd_type = gather("dd_type")
        dll = gather("dll")
        dll_type = gather("dll_type")
        eod_only = gather("eod_only")
        lock = gather("lock")
        ddv = gather("dd")
        target = gather("target")
        waiting = funded & ~pending & (bal - pr.buffer >= max(pr.min_amount, po.threshold)) & (bal - pr.buffer > 1e-6)
        for _ in range(K):
            act = ~stopped
            if tm.trade_prob < 1.0:
                act &= rng.random((N, S)) < tm.trade_prob
            if not act.any():
                break
            # risk in currency for this trade
            base = np.where(stage < E, rk.eval_risk, rk.funded_risk) * size
            risk = base.copy()
            if rk.mode == "buffer_scaled":
                risk = np.minimum(risk, rk.buffer_frac * np.maximum(bal - thr, 0.0))
            if rk.cap_to_target:
                need = np.where(stage < E, (target - bal) / max(tm.win_r, 1e-9), INF)
                risk = np.minimum(risk, np.maximum(need, 0.01 * base))
            if rk.loss_streak is not None:
                k_, m_ = rk.loss_streak
                risk = np.where(streak >= k_, risk * m_, risk)
            if rk.payout_preserve_mult != 1.0:
                risk = np.where(waiting, risk * rk.payout_preserve_mult, risk)
            if rk.post_payout_mult != 1.0:
                risk = np.where(funded & (nrecv > 0), risk * rk.post_payout_mult, risk)
            # never let one ordinary stop-out take the account past the daily loss limit
            room = np.where(np.isfinite(dll), dll * rk.daily_lock_dll_frac - (start_bal - bal), INF)
            per_r = tm.loss_r + tm.cost_r if tm.kind == "binary" else 1.0 + tm.cost_r
            risk = np.minimum(risk, np.maximum(room, 0.0) / per_r)
            act &= risk > 1e-9
            if not act.any():
                break

            r = draw_outcome()
            u1, u2 = rng.random((N, S)), rng.random((N, S))
            if emp_mae is not None and last_idx[0] is not None:  # replay the measured floating path of each trade
                lo_r = np.minimum(r, emp_mae[last_idx[0]])
                hi_r = np.maximum(r, emp_mfe[last_idx[0]])
            else:
                lo_r = np.where(r < 0, r, -u1 * tm.mae_win)
                hi_r = np.where(r > 0, r, u2 * tm.mfe_loss * tm.win_r)
            eq_lo = bal + lo_r * risk
            eq_hi = bal + hi_r * risk

            # intraday trailing: peak reached before the trough (conservative)
            it = act & (dd_type == 2) & ~locked
            if it.any():
                peak = np.where(it, np.maximum(peak, eq_hi), peak)
                new_thr = np.maximum(thr, peak - ddv)
                hit_lock = it & (new_thr >= lock)
                thr = np.where(it, np.minimum(new_thr, lock), thr)
                locked |= hit_lock
            # daily loss limit on floating equity
            day_loss = start_bal - eq_lo
            dll_hit = act & (dll_type > 0) & (day_loss >= dll - 1e-9)
            hard = dll_hit & (dll_type == 1)
            soft = dll_hit & (dll_type == 2)
            # maximum loss on floating equity (realtime) or deferred to the close
            rt = act & ~eod_only & (eq_lo <= thr + 1e-9) & ~soft
            breach |= hard | rt
            # realise the trade
            ok = act & ~hard & ~rt
            bal = np.where(ok & ~soft, bal + r * risk, bal)
            bal = np.where(soft, start_bal - dll, bal)
            traded |= act
            stopped |= hard | rt | soft
            win = ok & ~soft & (r > 0)
            lose = ok & (soft | (r <= 0))
            streak = np.where(win, 0, np.where(lose, streak + 1, streak))
            ct = ok & ~soft & (dd_type == 3) & ~locked  # trailing on the closed balance, after every trade
            if ct.any():
                peak = np.where(ct, np.maximum(peak, bal), peak)
                new_thr = np.maximum(thr, peak - ddv)
                hit_lock = ct & (new_thr >= lock)
                thr = np.where(ct, np.minimum(new_thr, lock), thr)
                locked |= hit_lock
            if tm.stop_after_win:
                stopped |= win
            if tm.stop_after_losses is not None:
                stopped |= lose & (streak >= tm.stop_after_losses)
            if rk.daily_stop_r is not None:
                stopped |= ok & (start_bal - bal >= rk.daily_stop_r * base - 1e-9)
            stopped |= ok & np.isfinite(dll) & (start_bal - bal >= rk.daily_lock_dll_frac * dll - 1e-9)

        # ---- 2. end of day: close-based enforcement and EOD trailing ----------------------
        live = has & ~breach
        eod_breach = live & traded & (bal <= thr + 1e-9)
        breach |= eod_breach
        live &= ~eod_breach
        eod = live & (dd_type == 1) & ~locked
        if eod.any():
            peak = np.where(eod, np.maximum(peak, bal), peak)
            new_thr = np.maximum(thr, peak - ddv)
            hit_lock = eod & (new_thr >= lock)
            thr = np.where(eod, np.minimum(new_thr, lock), thr)
            locked |= hit_lock
        day_pnl = bal - start_bal
        days += (live & traded).astype(np.int64)
        best = np.where(live & traded, np.maximum(best, day_pnl), best)

        # breaches
        if breach.any():
            eb = breach & in_eval
            fb = breach & funded
            ev_breach += eb.sum(axis=1)
            fu_breach += fb.sum(axis=1)
            log(t, eb, "EVAL_BREACHED")
            log(t, fb, "FUNDED_BREACHED")
            close(breach)

        # ---- 3. evaluation transitions ----------------------------------------------------
        if E > 0:
            in_eval = (stage >= 0) & (stage < E)
            tgt = gather("target")
            cons = gather("cons")
            mind = gather("min_days")
            passed = in_eval & (bal >= tgt - 1e-9) & (days >= mind) & (best <= cons * np.maximum(bal, 1e-9) + 1e-9)
            if passed.any():
                st0 = stage.copy()  # a slot passes at most one stage per day
                for e in range(E):
                    pe = passed & (st0 == e)
                    stage_passes[:, e] += pe.sum(axis=1)
                    if e + 1 < E:
                        log(t, pe, f"STAGE_{e + 1}_PASSED")
                        open_stage(pe, e + 1)
                    else:
                        log(t, pe, "EVALUATION_PASSED")
                        if p.activation_fee:
                            fees += (pe * p.activation_fee).sum(axis=1)
                            log(t, pe, "ACTIVATION_FEE", np.full((N, S), p.activation_fee))
                        fund_act += pe.sum(axis=1)
                        open_stage(pe, funded_code)
            in_eval = (stage >= 0) & (stage < E)
            expired = in_eval & (days >= gather("max_days"))
            if expired.any():
                ev_expire += expired.sum(axis=1)
                log(t, expired, "EVAL_EXPIRED")
                close(expired)

        # ---- 4. funded: payout receipts, cycle bookkeeping, requests -----------------------
        funded = stage == funded_code
        # receipts of pending payouts
        due = funded & (pend_left > 0)
        pend_left = np.where(due, pend_left - 1, pend_left)
        arrive = due & (pend_left == 0)
        if arrive.any():
            denied = arrive & (rng.random((N, S)) < bz.payout_denial_prob)
            paid = arrive & ~denied
            split = np.array(pr.splits)[np.minimum(pend_idx, len(pr.splits) - 1)]
            cash_in = np.where(paid, pend_amt * split, 0.0)
            refund = paid & (nrecv == 0) & pr.refund_fee_on_first & ~refunded
            cash_in = cash_in + np.where(refund, slot_fee, 0.0)
            refunds += np.where(refund, slot_fee, 0.0).sum(axis=1)
            refunded |= refund
            received += cash_in.sum(axis=1)
            nrecv += paid
            got = paid.any(axis=1)
            pay_recv += paid.sum(axis=1)
            pay_den += denied.sum(axis=1)
            first_day = np.where((first_day < 0) & got, t, first_day)
            log(t, paid, "PAYOUT_RECEIVED", cash_in)
            log(t, denied, "PAYOUT_DENIED_ACCOUNT_TERMINATED", pend_amt)
            pend_amt = np.where(arrive, 0.0, pend_amt)
            close(denied)
            funded &= ~denied
        # cycle counters (only on traded, surviving days that began funded)
        fd = funded & funded_at_open & traded & ~breach
        cyc_days += fd.astype(np.int64)
        if pr.qualifying_min_profit is None:
            qual += fd.astype(np.int64)
        else:
            qual += (fd & (day_pnl >= pr.qualifying_min_profit - 1e-9)).astype(np.int64)
        cyc_best = np.where(fd, np.maximum(cyc_best, day_pnl), cyc_best)
        # operator retirement / payout cap
        cap_hit = funded & (pend_left == 0) & (
            (npay >= (pr.max_payouts if pr.max_payouts is not None else 10**9))
            | (nrecv >= (po.retire_after if po.retire_after is not None else 10**9)))
        if cap_hit.any():
            retired += cap_hit.sum(axis=1)
            log(t, cap_hit, "RETIRED")
            close(cap_hit)
            funded &= ~cap_hit
        # requests
        need = np.where(npay == 0, pr.first_min_days, pr.cycle_days)
        cyc_profit = bal - cyc_start
        ready = funded & (pend_left == 0) & (cyc_days >= need) & (qual >= pr.min_qualifying_days)
        if pr.consistency is not None:
            ready &= cyc_best <= pr.consistency * np.maximum(cyc_profit, 1e-9) + 1e-9
        cmins = np.array([pr.cycle_min_profits[min(k, len(pr.cycle_min_profits) - 1)] for k in range(64)])
        ready &= cyc_profit >= cmins[np.minimum(npay, 63)] - 1e-9
        avail = bal - pr.buffer
        if pr.max_pct is not None:
            avail = np.minimum(avail, pr.max_pct * bal)
        caps = np.array([INF if pr.max_amount(k) is None else pr.max_amount(k) for k in range(64)])
        avail = np.minimum(avail, caps[np.minimum(npay, 63)])
        avail = np.minimum(avail, bal - thr - po.keep_room * R["dd"][funded_code])  # operator keeps room above floor
        ready &= (avail >= max(pr.min_amount, po.threshold) - 1e-9) & (avail > 1e-6)  # never a zero payout
        if ready.any():
            amt = np.minimum(avail, np.maximum(po.fraction * avail, pr.min_amount))
            amt = np.where(ready, amt, 0.0)
            bal = bal - amt
            if pr.post_payout == "locks_at_offset":
                thr = np.where(ready, pr.post_payout_offset, thr)
                locked |= ready
            elif pr.post_payout == "reset_trail":  # e.g. FTMO 1-Step: a new account, the trail restarts
                thr = np.where(ready, bal - R["dd"][funded_code], thr)
                peak = np.where(ready, bal, peak)
                locked = np.where(ready, False, locked)
            pend_amt = np.where(ready, amt, pend_amt)
            pend_idx = np.where(ready, npay, pend_idx)
            pend_left = np.where(ready, pr.processing_days + bz.payout_delay_days, pend_left)
            npay += ready
            pay_req += ready.sum(axis=1)
            cyc_days = np.where(ready, 0, cyc_days)
            qual = np.where(ready, 0, qual)
            cyc_best = np.where(ready, 0.0, cyc_best)
            cyc_start = np.where(ready, bal, cyc_start)
            log(t, ready, "PAYOUT_REQUESTED", amt)
            # zero processing time: receive immediately
            instant = ready & (pend_left == 0)
            if instant.any():
                split = np.array(pr.splits)[np.minimum(pend_idx, len(pr.splits) - 1)]
                denied = instant & (rng.random((N, S)) < bz.payout_denial_prob)
                paid = instant & ~denied
                cash_in = np.where(paid, pend_amt * split, 0.0)
                refund = paid & (nrecv == 0) & pr.refund_fee_on_first & ~refunded
                cash_in = cash_in + np.where(refund, slot_fee, 0.0)
                refunds += np.where(refund, slot_fee, 0.0).sum(axis=1)
                refunded |= refund
                received += cash_in.sum(axis=1)
                nrecv += paid
                pay_recv += paid.sum(axis=1)
                pay_den += denied.sum(axis=1)
                first_day = np.where((first_day < 0) & paid.any(axis=1), t, first_day)
                log(t, paid, "PAYOUT_RECEIVED", cash_in)
                log(t, denied, "PAYOUT_DENIED_ACCOUNT_TERMINATED", pend_amt)
                pend_amt = np.where(instant, 0.0, pend_amt)
                close(denied)

        # ---- 5. checkpoints ---------------------------------------------------------------
        if t + 1 in checkpoints:
            ck_net[t + 1] = received - fees
            ck_first[t + 1] = first_day >= 0

    for c in checkpoints:  # horizon shorter than a checkpoint: carry the final state
        ck_net.setdefault(c, received - fees)
        ck_first.setdefault(c, first_day >= 0)
    active_end = (stage >= 0).sum(axis=1)
    fee_next = reattempt_fee + (p.activation_fee if E == 0 else 0.0)
    can_buy_more = (bz.max_purchases is None) | (purchases < (bz.max_purchases or 0))
    exhausted = (active_end == 0) & ~((cash() - fee_next >= bz.stop_below_cash - 1e-9) & can_buy_more)
    return Result(sc, fees, received, refunds, purchases, pay_recv, pay_req, pay_den, first_day,
                  stage_passes[:, :E] if E else stage_passes[:, :0], fund_act, ev_breach, ev_expire, fu_breach,
                  retired, active_end, exhausted, ck_net, ck_first, ledger)


def summarise(res: Result) -> dict[str, Any]:
    """Headline metrics with Monte Carlo standard errors (sampling error of the simulation only)."""
    n = len(res.net)
    net = res.net
    sc = res.scenario

    def mean_se(x: np.ndarray) -> dict[str, float]:
        x = np.asarray(x, dtype=float)
        return {"mean": float(x.mean()), "se": float(x.std(ddof=1) / np.sqrt(n)) if n > 1 else 0.0}

    def prop(x: np.ndarray) -> dict[str, float]:
        q = float(np.mean(x))
        return {"p": q, "se": float(np.sqrt(q * (1 - q) / n))}

    got = res.first_payout_day >= 0
    out: dict[str, Any] = {
        "product": sc.product.id, "trades": sc.trades.name, "risk": sc.risk.name, "payout_policy": sc.payout.name,
        "business": sc.business.name, "n_paths": n, "seed": sc.seed, "currency": sc.product.currency,
        "expectancy_r": sc.trades.expectancy_r,
        "net": mean_se(net), "net_median": float(np.median(net)), "net_p10": float(np.percentile(net, 10)),
        "net_p90": float(np.percentile(net, 90)), "p_net_positive": prop(net > 0),
        "fees": mean_se(res.fees), "received": mean_se(res.received), "refunds": mean_se(res.refunds),
        "purchases": mean_se(res.purchases), "p_first_payout": prop(got),
        "payouts_received": mean_se(res.payouts_received), "payouts_denied": mean_se(res.payouts_denied),
        "p_funded": prop(res.funded_activations > 0),
        "days_to_first_payout_mean": float(res.first_payout_day[got].mean() + 1) if got.any() else None,
        "days_to_first_payout_median": float(np.median(res.first_payout_day[got]) + 1) if got.any() else None,
        "p_exhausted": prop(res.exhausted), "active_end": mean_se(res.active_end),
        "cost_per_paid_payout": (float(res.fees.sum() / res.payouts_received.sum())
                                 if res.payouts_received.sum() else None),
        "checkpoints": {str(c): {"net_mean": float(v.mean()), "net_se": float(v.std(ddof=1) / np.sqrt(n)),
                                 "net_median": float(np.median(v)), "net_p10": float(np.percentile(v, 10)),
                                 "p_positive": float((v > 0).mean()),
                                 "p_first_payout": float(res.checkpoint_first[c].mean())}
                        for c, v in sorted(res.checkpoint_net.items())},
    }
    E = len(sc.product.evaluation)
    if E:
        att = np.maximum(res.purchases, 1)
        out["p_pass_per_attempt_stage"] = [float(res.stage_passes[:, e].sum() / max(
            (res.purchases.sum() if e == 0 else res.stage_passes[:, e - 1].sum()), 1)) for e in range(E)]
        out["p_eval_pass_per_attempt"] = float(res.stage_passes[:, E - 1].sum() / max(res.purchases.sum(), 1))
        del att
    return out


def reconcile(res: Result) -> float:
    """Largest absolute discrepancy between the ledger's cash events and the path totals."""
    if not res.ledger:
        return 0.0
    worst = 0.0
    paths = sorted({e["path"] for e in res.ledger} | set(range(res.scenario.log_paths)))
    for i in paths:
        ev = [e for e in res.ledger if e["path"] == i]
        fees = sum(e["amount"] for e in ev if e["event"] in ("PURCHASE", "MONTHLY_FEE", "FUNDED_MONTHLY_FEE",
                                                                  "ACTIVATION_FEE"))
        recv = sum(e["amount"] for e in ev if e["event"] == "PAYOUT_RECEIVED")
        worst = max(worst, abs(fees - res.fees[i]), abs(recv - res.received[i]))
    return worst


def stage_of(stage: Stage) -> str:  # small helper for reports
    return f"target={stage.target} dd={stage.dd} {stage.dd_type} dll={stage.dll}"

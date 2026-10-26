"""Recency-aware validation: does recent history predict better? (P836 §5)

Three approaches to the same conditional-expectancy model
(`analysis.RidgeExpectancy`, take a trade when predicted R clears the
economic floor, otherwise NO TRADE), compared on identical test trades:

1. **long** — train on all history available before the test block;
2. **rolling_Nm** — train only on the last N calendar months (3, 6, 12,
   24: candidate windows, not assumptions about the right lookback);
3. **regime_conditioned** — train on all history, but only on trades
   whose point-in-time trend|volatility regime matches the test trade's.

Outer loop: calendar-month test blocks, chronological. A training trade
must have *exited* before the block starts minus an embargo (purging:
overlapping holding periods never leak). A scheme with fewer than
`MIN_TRAIN_TRADES` usable trades takes NO TRADE for that block — it does
not borrow from another scheme.

**Nested selection.** A fixed window chosen after looking at all blocks
would be the optimisation the directive forbids. So a seventh row,
`nested_selected`, chooses a scheme *per block* using only blocks that
were already out-of-sample before it (the last `INNER_BLOCKS` blocks'
filtered R, counting only trades that had exited before the block
opens); with too little inner history it uses `long`, decided in
advance. Its performance is the honest estimate of "pick a lookback".

**Repeated testing.** Six alternatives are compared with `long` on the
per-block difference in filtered total R; one-sided block-bootstrap
p-values are Holm-adjusted. Blocks are months, so overlapping trades
within a block do not inflate the count of independent observations.

**Abstaining is not skill.** Against a losing base strategy, a scheme
that rarely trades (too little history, so NO TRADE) "beats" one that
trades. The P836 engineering run on random walks showed exactly that
(finding E4), so `beats_long` also requires the scheme to take at least
`MIN_TRADES_DEV` trades, to have positive filtered expectancy above the
economic floor itself, and at least `MIN_BLOCKS_FOR_COMPARISON` blocks.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import numpy as np
import numpy.typing as npt

from aurum_core.strategy_lab.conditional.analysis import (
    RidgeExpectancy,
    design_matrix,
    spearman,
)
from aurum_core.strategy_lab.conditional.features import ConditionTable
from aurum_core.strategy_lab.validation.statistics import circular_block_bootstrap, holm
from aurum_core.strategy_lab.validation.verdict import (
    ALPHA,
    MIN_ECONOMIC_EDGE_R,
    MIN_TRADES_DEV,
)

FloatArray = npt.NDArray[np.float64]
IntArray = npt.NDArray[np.int64]

RECENCY_VERSION = "recency-study-v2"
ROLLING_MONTHS = (3, 6, 12, 24)
MIN_TRAIN_TRADES = 50
WARMUP_MONTHS = 3
INNER_BLOCKS = 6
MIN_INNER_BLOCKS = 3
MIN_BLOCKS_FOR_COMPARISON = 12
"""Fewer monthly blocks than this and no scheme may be said to beat another:
a block bootstrap over a handful of months is not a p-value."""
EMBARGO_NS = 86_400 * 1_000_000_000
_MONTH_NS = int(30.436875 * 86_400 * 1_000_000_000)


def _month_index(ns: IntArray) -> IntArray:
    months = ns.astype("datetime64[ns]").astype("datetime64[M]").astype(np.int64)
    return np.asarray(months, dtype=np.int64)


def _month_start_ns(month: int) -> int:
    return int(np.datetime64(int(month), "M").astype("datetime64[ns]").astype(np.int64))


@dataclass(frozen=True, slots=True)
class Block:
    month: int
    start_ns: int
    test: IntArray


def month_blocks(table: ConditionTable) -> list[Block]:
    months = _month_index(table.start_ns)
    if len(months) == 0:
        return []
    first = int(months.min())
    out = []
    for m in sorted(set(months.tolist())):
        if m < first + WARMUP_MONTHS:
            continue
        out.append(Block(m, _month_start_ns(m), np.flatnonzero(months == m)))
    return out


def schemes() -> tuple[str, ...]:
    return ("long", *(f"rolling_{m}m" for m in ROLLING_MONTHS), "regime_conditioned")


def _train_index(table: ConditionTable, block: Block, scheme: str) -> IntArray:
    ok = table.end_ns < block.start_ns - EMBARGO_NS
    if scheme.startswith("rolling_"):
        months = int(scheme.removeprefix("rolling_").removesuffix("m"))
        window_start = _month_start_ns(block.month - months)
        ok &= table.start_ns >= window_start
    return np.flatnonzero(ok)


def _predict_block(
    table: ConditionTable, x: FloatArray, block: Block, scheme: str
) -> tuple[FloatArray, str]:
    preds = np.full(len(block.test), np.nan)
    train = _train_index(table, block, scheme)
    if scheme != "regime_conditioned":
        if len(train) < MIN_TRAIN_TRADES:
            return preds, f"NO_TRADE: {len(train)} training trades"
        model = RidgeExpectancy().fit(x[train], table.r_net[train])
        return model.predict(x[block.test]), f"trained on {len(train)}"
    keys = np.asarray(table.regime_key, dtype=object)
    notes = []
    for key in sorted(set(keys[block.test].tolist())):
        tr = train[keys[train] == key]
        te_mask = keys[block.test] == key
        if len(tr) < MIN_TRAIN_TRADES:
            notes.append(f"{key}:NO_TRADE({len(tr)})")
            continue
        model = RidgeExpectancy().fit(x[tr], table.r_net[tr])
        preds[te_mask] = model.predict(x[block.test[te_mask]])
        notes.append(f"{key}:{len(tr)}")
    return preds, "; ".join(notes)


def _summary(
    r: FloatArray,
    taken: npt.NDArray[np.bool_],
    preds: FloatArray,
    block_ids: IntArray,
    seed: int,
) -> dict[str, Any]:
    taken_r = r[taken]
    ok = np.isfinite(preds)
    blocks = sorted(set(block_ids.tolist()))
    helped = []
    for b in blocks:
        sel = block_ids == b
        if (taken & sel).any():
            helped.append(float(r[taken & sel].mean()) > float(r[sel].mean()))
    boot = circular_block_bootstrap(taken_r, seed=seed)
    resid_model = r[ok] - preds[ok]
    abstained = [not (taken & (block_ids == b)).any() for b in blocks]
    return {
        "n_test_trades": len(r),
        "n_predicted": int(ok.sum()),
        "abstention_share": round(float(np.mean(abstained)), 4) if blocks else None,
        "n_taken": int(taken.sum()),
        "take_rate": round(float(taken.mean()), 4) if len(r) else None,
        "mean_r_filtered": round(float(taken_r.mean()), 5) if len(taken_r) else None,
        "total_r_filtered": round(float(taken_r.sum()), 4),
        "improvement_r": (
            round(float(taken_r.mean() - r.mean()), 5) if len(taken_r) else None
        ),
        "oos_ic": spearman(preds[ok], r[ok]) if ok.any() else None,
        "oos_mse": round(float(np.mean(resid_model**2)), 5) if ok.any() else None,
        "stability": round(float(np.mean(helped)), 4) if helped else None,
        "bootstrap_ci": (
            [round(boot.ci_low, 5), round(boot.ci_high, 5)] if boot else None
        ),
    }


def recency_study(table: ConditionTable, *, seed: int) -> dict[str, Any]:
    blocks = month_blocks(table)
    if len(blocks) < MIN_INNER_BLOCKS + 3:
        return {
            "recency_version": RECENCY_VERSION,
            "blocked": f"{len(blocks)} monthly test blocks after warm-up; need >= "
            f"{MIN_INNER_BLOCKS + 3}",
        }
    x, _ = design_matrix(table)
    r = table.r_net
    names = schemes()
    test_idx = np.concatenate([b.test for b in blocks])
    block_ids = np.concatenate([np.full(len(b.test), j) for j, b in enumerate(blocks)])
    preds = {s: np.full(len(test_idx), np.nan) for s in names}
    notes: dict[str, list[str]] = {s: [] for s in names}
    pos = 0
    offsets = []
    for b in blocks:
        offsets.append(pos)
        for s in names:
            p, note = _predict_block(table, x, b, s)
            preds[s][pos : pos + len(b.test)] = p
            notes[s].append(note)
        pos += len(b.test)
    rt = r[test_idx]
    taken = {
        s: np.nan_to_num(preds[s], nan=-np.inf) > MIN_ECONOMIC_EDGE_R for s in names
    }

    def block_total(s_taken: npt.NDArray[np.bool_]) -> FloatArray:
        return np.asarray(
            [float(rt[(block_ids == j) & s_taken].sum()) for j in range(len(blocks))]
        )

    per_block = {s: block_total(taken[s]) for s in names}

    # Nested: choose per block from strictly earlier out-of-sample blocks.
    chosen: list[str] = []
    nested_taken = np.zeros(len(test_idx), dtype=bool)
    nested_preds = np.full(len(test_idx), np.nan)
    exit_ns = table.end_ns[test_idx]
    for j in range(len(blocks)):
        lo = max(0, j - INNER_BLOCKS)
        if j - lo < MIN_INNER_BLOCKS:
            pick = "long"
        else:
            # Only trades already closed when block j opens are scoreable.
            known = (block_ids >= lo) & (block_ids < j) & (exit_ns < blocks[j].start_ns)
            scores = {s: float(rt[known & taken[s]].sum()) for s in names}
            pick = max(names, key=lambda s: (scores[s], s == "long"))
        chosen.append(pick)
        sel = block_ids == j
        nested_taken[sel] = taken[pick][sel]
        nested_preds[sel] = preds[pick][sel]
    rows = {s: _summary(rt, taken[s], preds[s], block_ids, seed) for s in names}
    rows["nested_selected"] = _summary(rt, nested_taken, nested_preds, block_ids, seed)
    per_block["nested_selected"] = block_total(nested_taken)
    unfiltered = np.asarray(
        [float(rt[block_ids == j].sum()) for j in range(len(blocks))]
    )

    alternatives = [s for s in rows if s != "long"]
    raw_p: list[float] = []
    for s in alternatives:
        diff = per_block[s] - per_block["long"]
        boot = circular_block_bootstrap(diff, seed=seed)
        rows[s]["vs_long_mean_block_diff_r"] = round(float(diff.mean()), 5)
        rows[s]["vs_long_p_raw"] = round(boot.p_value_le_zero, 5) if boot else None
        raw_p.append(boot.p_value_le_zero if boot else 1.0)
    enough_blocks = len(blocks) >= MIN_BLOCKS_FOR_COMPARISON
    for s, p_adj in zip(alternatives, holm(raw_p), strict=True):
        row = rows[s]
        row["vs_long_p_holm"] = round(p_adj, 5)
        row["beats_long"] = bool(
            enough_blocks
            and p_adj < ALPHA
            and row["vs_long_mean_block_diff_r"] > 0
            and row["n_taken"] >= MIN_TRADES_DEV
            and (row["mean_r_filtered"] or 0.0) > MIN_ECONOMIC_EDGE_R
        )
    return {
        "recency_version": RECENCY_VERSION,
        "model": "ridge expectancy; take if predicted R > "
        f"{MIN_ECONOMIC_EDGE_R}, else NO TRADE",
        "n_blocks": len(blocks),
        "blocks_utc": [str(np.datetime64(b.month, "M")) for b in blocks],
        "warmup_months": WARMUP_MONTHS,
        "comparison_allowed": len(blocks) >= MIN_BLOCKS_FOR_COMPARISON,
        "min_train_trades": MIN_TRAIN_TRADES,
        "embargo_ns": EMBARGO_NS,
        "unfiltered": {
            "n_test_trades": len(rt),
            "mean_r": round(float(rt.mean()), 5),
            "total_r": round(float(rt.sum()), 4),
            "per_block_total_r": [round(v, 4) for v in unfiltered.tolist()],
        },
        "schemes": rows,
        "per_block_total_r": {
            s: [round(v, 4) for v in per_block[s].tolist()] for s in per_block
        },
        "nested_choices": chosen,
        "nested_choice_counts": {s: chosen.count(s) for s in names if chosen.count(s)},
        "training_notes": notes,
        "note": (
            "Windows longer than the history available before a block train on "
            "whatever exists, which makes them identical to `long` early on; the "
            "per-block series shows where they diverge."
        ),
    }

"""Time-series cross-validation with purging and embargo (directive §16
step 3; López de Prado, *Advances in Financial Machine Learning*, ch. 7).

A sample is a trade whose label (its outcome) spans [decision, exit].
For each test fold — a contiguous block in time — training samples are:

* **purged** if their label interval overlaps the test fold's span (a
  trade still open into the test period leaks test-period prices);
* **embargoed** if they start within `embargo_ns` after the test fold
  ends (serial correlation carries information backward).

Folds are contiguous and chronological; samples are never shuffled.
"""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass

import numpy as np
import numpy.typing as npt

IntArray = npt.NDArray[np.int64]


@dataclass(frozen=True, slots=True)
class Fold:
    train: IntArray
    test: IntArray
    purged: int
    embargoed: int


def purged_kfold(
    start_ns: npt.NDArray[np.int64],
    end_ns: npt.NDArray[np.int64],
    *,
    n_folds: int = 5,
    embargo_ns: int = 0,
) -> Iterator[Fold]:
    n = len(start_ns)
    if n < n_folds * 2:
        raise ValueError(f"{n} samples is too few for {n_folds} folds")
    order = np.argsort(start_ns, kind="stable")
    if not np.array_equal(order, np.arange(n)):
        raise ValueError("samples must be in chronological order of their start time")
    bounds = np.linspace(0, n, n_folds + 1).astype(int)
    for k in range(n_folds):
        test = np.arange(bounds[k], bounds[k + 1])
        t0 = int(start_ns[test[0]])
        t1 = int(end_ns[test].max())
        other = np.setdiff1d(np.arange(n), test)
        overlaps = (start_ns[other] <= t1) & (end_ns[other] >= t0)
        embargo = (start_ns[other] > t1) & (start_ns[other] <= t1 + embargo_ns)
        keep = ~(overlaps | embargo)
        yield Fold(
            other[keep].astype(np.int64),
            test.astype(np.int64),
            int(overlaps.sum()),
            int(embargo.sum()),
        )


def walk_forward_blocks(
    start_ns: npt.NDArray[np.int64],
    end_ns: npt.NDArray[np.int64],
    *,
    n_blocks: int = 5,
    min_train: int = 50,
    embargo_ns: int = 0,
) -> Iterator[Fold]:
    """Expanding-window walk-forward: train only on samples whose labels
    *ended* before the test block starts (minus embargo) — never on the
    future, even purged."""
    n = len(start_ns)
    bounds = np.linspace(0, n, n_blocks + 1).astype(int)
    for k in range(1, n_blocks):
        test = np.arange(bounds[k], bounds[k + 1])
        t0 = int(start_ns[test[0]])
        train = np.flatnonzero(end_ns < t0 - embargo_ns)
        if len(train) < min_train:
            continue
        dropped = int(bounds[k] - len(train))
        yield Fold(train.astype(np.int64), test.astype(np.int64), dropped, 0)

"""P500: one pre-registered hypothesis, tested once.

=============================== PRE-REGISTRATION ==============================

Written before any result was computed. Nothing below was chosen after
seeing an outcome, and no variant is reported as a finding.

**Hypothesis.** Time-series momentum: an instrument's own trailing
12-month return positively predicts the sign of its next-month return.
Documented by Moskowitz, Ooi and Pedersen (2012) and extended to a century
of out-of-sample data across 67 markets by Hurst, Ooi and Pedersen (2017).
This is the effect with the strongest survival evidence located in P400.

**Specification, fixed in advance.**

* Signal at day t: the sign of the trailing 252-trading-day return.
* Position: +1 if the signal is positive, -1 if negative, 0 if exactly flat.
* Holding: the next 21 trading days, NON-OVERLAPPING. Overlapping windows
  inflate the test statistic by reusing the same days, which is the single
  most common way a momentum backtest manufactures significance.
* Universe: every instrument in M105's census with at least 800 bars, so
  the universe is inherited rather than chosen here.
* Statistic: the pooled mean of position x forward return, in basis points.
* Null: the signal is uninformative. Tested by a CIRCULAR ROTATION of the
  signal series against the return series, per instrument, which preserves
  each series' own autocorrelation and destroys only their alignment.
* Rotations: 2,000. Empirical p floor 1/2001 = 0.0005.
* Threshold: alpha = 0.05, ONE-SIDED (the literature predicts a positive
  sign, so a negative result is a failure, not a discovery).

**Why alpha is 0.05 and not 0.05/145.** M105 enumerated 145 unprioritised
signals and paid a 145x multiplicity tax, which put its bar at 0.000345 -
below its own 100-rotation p floor of 0.0099. Its census was therefore
*arithmetically incapable of confirming anything*, and it said so. This
milestone tests ONE effect, chosen on external evidence before seeing any
Aurum data, so no multiplicity correction applies. That is the entire
statistical argument for this design.

**What would falsify it.** A pooled mean at or below zero, or an empirical
p above 0.05. Either is reported as such.

**What is NOT tested here**, and would each be a separate hypothesis
requiring its own pre-registration: volatility scaling, other lookbacks,
other holding periods, cross-sectional ranking, and any subset of the
universe chosen after seeing results.

===============================================================================
"""

from __future__ import annotations

import json
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import NamedTuple


class InstrumentRow(NamedTuple):
    """One instrument's contribution, kept typed rather than as a bare dict.

    The reporting code sorts on `mean_bps` and formats `long_share`; a
    `dict[str, object]` forces a `float()` coercion at every use, which is
    exactly the kind of unchecked cast that hides a units error.
    """

    symbol: str
    blocks: int
    mean_bps: float
    long_share: float


ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT.parent.parent / "docs" / "evidence" / "p500"

BASE = "https://api.londonstrategicedge.com/vault"
UA = "aurum-core-p500-tsmom/1.0 (+internal, historical-only)"

UNIVERSE = (
    "EUR/USD",
    "GBP/USD",
    "USD/JPY",
    "AUD/USD",
    "XAU/USD",
    "XAG/USD",
    "BTC/USD",
    "ETH/USD",
    "SPY",
    "QQQ",
    "TLT",
    "HYG",
    "GLD",
)

LOOKBACK = 252
HOLD = 21
MIN_BARS = 800
ROTATIONS = 2000
ALPHA = 0.05
SEED = 20260921

_LCG_A = 6364136223846793005
_LCG_C = 1442695040888963407
_LCG_M = 1 << 64


def log(message: str) -> None:
    print(message, flush=True)


def api_key() -> str:
    for line in (ROOT / ".env").read_text().splitlines():
        if line.startswith("AURUM_MARKETDATA_LSE_API_KEY="):
            return line.split("=", 1)[1].strip()
    raise SystemExit("AURUM_MARKETDATA_LSE_API_KEY not set")


def load_closes(key: str, symbol: str) -> list[float]:
    params = urllib.parse.urlencode(
        {
            "symbol": symbol,
            "timeframe": "1d",
            "start": "2010-01-01T00:00:00",
            "end": "2026-09-01T00:00:00",
            "order": "asc",
            "limit": 5000,
        }
    )
    request = urllib.request.Request(
        f"{BASE}/candles?{params}", headers={"X-API-Key": key, "User-Agent": UA}
    )
    with urllib.request.urlopen(request, timeout=120) as response:
        rows = json.loads(response.read())
    closes: list[float] = []
    for row in rows:
        try:
            close = float(row["close"])
        except (KeyError, TypeError, ValueError):
            continue
        if close > 0:
            closes.append(close)
    return closes


def observations(closes: list[float]) -> tuple[list[int], list[float]]:
    """Non-overlapping (signal, forward return) pairs for one instrument.

    The signal at the start of each block uses only prior data; the return
    is the block that follows it. Blocks do not overlap, so no day is
    counted twice.
    """
    signals: list[int] = []
    forwards: list[float] = []
    start = LOOKBACK
    while start + HOLD < len(closes):
        past = closes[start] / closes[start - LOOKBACK] - 1.0
        forward = closes[start + HOLD] / closes[start] - 1.0
        signals.append(1 if past > 0 else (-1 if past < 0 else 0))
        forwards.append(forward)
        start += HOLD
    return signals, forwards


def pooled_mean_bps(pairs: list[tuple[list[int], list[float]]], shift: int) -> float:
    """Mean of signal x forward return, in bps, with the signal rotated.

    A circular rotation per instrument preserves both series' own
    autocorrelation and destroys only their alignment, which is what the
    null needs to be about.
    """
    total = 0.0
    count = 0
    for signals, forwards in pairs:
        n = len(signals)
        if n == 0:
            continue
        for index in range(n):
            signal = signals[(index + shift) % n]
            total += signal * forwards[index]
            count += 1
    return (total / count) * 10_000 if count else 0.0


def main() -> int:
    started = time.time()
    OUT.mkdir(parents=True, exist_ok=True)
    key = api_key()

    log("P500 - PRE-REGISTERED TEST: time-series momentum on Aurum's own data")
    log(
        f"  lookback {LOOKBACK}d, hold {HOLD}d non-overlapping, "
        f"{ROTATIONS} rotations, one-sided alpha {ALPHA}\n"
    )

    log("loading universe...")
    series: dict[str, list[float]] = {}
    for symbol in UNIVERSE:
        try:
            closes = load_closes(key, symbol)
        except (urllib.error.URLError, OSError, ValueError) as error:
            # A symbol the vendor does not serve is data about the
            # universe, not a crash. It is logged and excluded.
            log(f"  {symbol:<9} unavailable ({type(error).__name__})")
            continue
        if len(closes) < MIN_BARS:
            log(f"  {symbol:<9} skipped, {len(closes)} bars < {MIN_BARS}")
            continue
        series[symbol] = closes
        log(f"  {symbol:<9} {len(closes):>5} bars")

    pairs: list[tuple[list[int], list[float]]] = []
    per_instrument: list[InstrumentRow] = []
    for symbol, closes in series.items():
        signals, forwards = observations(closes)
        if not signals:
            continue
        pairs.append((signals, forwards))
        own = sum(s * f for s, f in zip(signals, forwards, strict=True))
        per_instrument.append(
            InstrumentRow(
                symbol=symbol,
                blocks=len(signals),
                mean_bps=round((own / len(signals)) * 10_000, 1),
                long_share=round(sum(1 for s in signals if s > 0) / len(signals), 3),
            )
        )

    blocks = sum(len(s) for s, _ in pairs)
    log(f"\ninstruments: {len(pairs)}   non-overlapping blocks: {blocks}")

    observed = pooled_mean_bps(pairs, 0)
    log(f"\nOBSERVED pooled mean: {observed:+.2f} bps per {HOLD}-day block")

    # Rotation null. Shifts are drawn deterministically and exclude 0.
    state = SEED
    at_least = 0
    null_samples: list[float] = []
    for _ in range(ROTATIONS):
        state = (_LCG_A * state + _LCG_C) % _LCG_M
        shift = 1 + (state >> 11) % 10_000
        value = pooled_mean_bps(pairs, shift)
        null_samples.append(value)
        if value >= observed:
            at_least += 1
    empirical_p = (at_least + 1) / (ROTATIONS + 1)
    null_mean = sum(null_samples) / len(null_samples)
    spread = (
        sum((v - null_mean) ** 2 for v in null_samples) / (len(null_samples) - 1)
    ) ** 0.5

    log(f"null mean: {null_mean:+.2f} bps   null sd: {spread:.2f} bps")
    log(f"rotations at or above observed: {at_least} of {ROTATIONS}")
    log(f"\nEMPIRICAL p (one-sided): {empirical_p:.4f}   threshold {ALPHA}")
    verdict = "SUPPORTED" if empirical_p <= ALPHA and observed > 0 else "NOT SUPPORTED"
    log(f"VERDICT: {verdict}")
    if spread > 0:
        log(
            f"(observed sits {(observed - null_mean) / spread:+.2f} null sd from the null mean)"
        )

    log(f"\n{'instrument':<11}{'blocks':>8}{'mean bps':>11}{'long share':>12}")
    for row in sorted(per_instrument, key=lambda r: r.mean_bps, reverse=True):
        log(
            f"  {row.symbol:<9}{row.blocks:>8}{row.mean_bps:>11.1f}"
            f"{row.long_share:>12.3f}"
        )

    result = {
        "preregistration": {
            "hypothesis": "trailing 252d return sign predicts next 21d return sign",
            "source": "Moskowitz/Ooi/Pedersen 2012; Hurst/Ooi/Pedersen 2017",
            "lookback_days": LOOKBACK,
            "hold_days": HOLD,
            "overlapping": False,
            "rotations": ROTATIONS,
            "alpha": ALPHA,
            "one_sided": True,
            "multiplicity_correction": "none - a single pre-registered hypothesis",
            "universe_source": "inherited from M105's census, not chosen here",
        },
        "instruments": len(pairs),
        "blocks": blocks,
        "observed_mean_bps": round(observed, 2),
        "null_mean_bps": round(null_mean, 2),
        "null_sd_bps": round(spread, 2),
        "rotations_at_or_above": at_least,
        "empirical_p_one_sided": round(empirical_p, 4),
        "verdict": verdict,
        "per_instrument": [row._asdict() for row in per_instrument],
        "seconds": round(time.time() - started, 1),
    }
    target = OUT / "tsmom.json"
    target.write_text(json.dumps(result, indent=1))
    log(f"\nwrote {target}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

"""P911 rules — the three preregistered hypotheses, as code.

Every rule receives a View: the session truncated at the bar the rule is
allowed to see up to. Indexing past it raises IndexError, so a rule
cannot read the future by construction; tests re-run every produced
trade on a view truncated at its own entry bar and require the identical
trade. Scales (D20, M20) read only EARLIER sessions through `prev`.

Bar indices are minutes from the exchange open (US 09:30 ET, GER40
09:00 Berlin). The forced exit is 5 minutes before the close.
"""

from __future__ import annotations

from sim import Trade

LOOKBACK = 20


class View:
    """Read-only, truncated access to a session's bars (bid = mid proxy)."""

    def __init__(self, s, upto):
        self.s, self.n = s, upto

    def _chk(self, i):
        if i < 0 or i >= self.n:
            raise IndexError(f"bar {i} not available before bar {self.n}")

    def mo(self, i):
        self._chk(i)
        return self.s.o[i]

    def mh(self, i):
        self._chk(i)
        return self.s.h[i]

    def ml(self, i):
        self._chk(i)
        return self.s.l[i]

    def mc(self, i):
        self._chk(i)
        return self.s.c[i]


def _full_range(s):
    r = getattr(s, "_rng", None)
    if r is None:
        r = max(s.h) - min(s.l)
        s._rng = r
    return r


def _disp(s, k):
    """|mid close of bar k-1 - mid open of bar 0| for a COMPLETED session."""
    return abs(s.c[k - 1] - s.o[0])


def prior(s, n=LOOKBACK):
    out, p = [], s.prev
    while p is not None and len(out) < n:
        out.append(p)
        p = p.prev
    return out if len(out) == n else None


def d20(s):
    pr = prior(s)
    return None if pr is None else sum(_full_range(p) for p in pr) / LOOKBACK


def exit_bar(s):
    return len(s) - 5


# ---------------------------------------------------------------- H1
def open_drift(s, w=5, stop_mult=0.5, anchor=0):
    """OPEN_DRIFT: trade the direction of the first w minutes (from
    `anchor`; anchor > 0 is the placebo clock), enter at anchor + w,
    protective stop stop_mult x D20, exit 5 minutes before the close."""
    k = anchor + w
    v = View(s, k)
    d20_ = d20(s)
    if d20_ is None:
        return None
    move = v.mc(k - 1) - v.mo(anchor)
    if move == 0:
        return None
    d = 1 if move > 0 else -1
    return Trade(direction=d, entry_bar=k, stop=None, target=None,
                 exit_bar=exit_bar(s), stop_dist=stop_mult * d20_)


# ---------------------------------------------------------------- H2
def ext_revert(s, k=90, theta=1.5, stop_mult=0.5):
    """EXT_REVERT: at bar k, if the move since the open is >= theta x its
    own 20-session mean absolute size, fade it; target the session open;
    stop stop_mult x D20; exit 5 minutes before the close."""
    v = View(s, k)
    pr = prior(s)
    if pr is None:
        return None
    m20 = sum(_disp(p, k) for p in pr) / LOOKBACK
    d20_ = sum(_full_range(p) for p in pr) / LOOKBACK
    x = v.mc(k - 1) - v.mo(0)
    if m20 <= 0 or abs(x) < theta * m20:
        return None
    d = -1 if x > 0 else 1
    return Trade(direction=d, entry_bar=k, stop=None, target=v.mo(0),
                 exit_bar=exit_bar(s), stop_dist=stop_mult * d20_)


# ---------------------------------------------------------------- H3
def pd_reject(s, start=30, end=210, window=30, buffer=0.10, upto=None):
    """PDH_REJECT: between bars [start, end) a break of the prior
    session's high (low) that closes back inside within `window` bars is
    faded at the next bar's open. Stop: the session extreme so far plus
    buffer x D20. First event of the session only. Arms only if bar
    `start` opened inside the prior range."""
    p = s.prev
    d20_ = d20(s)
    if p is None or d20_ is None:
        return None
    pdh, pdl = max(p.h), min(p.l)
    v = View(s, upto if upto is not None else len(s))
    if not (pdl < v.mo(start) < pdh):
        return None
    broke_up = broke_dn = None
    hi, lo = max(v.mh(i) for i in range(start)), min(v.ml(i) for i in range(start))
    for i in range(start, end):
        if i >= v.n:                # bar i must be visible to decide on it
            return None
        hi, lo = max(hi, v.mh(i)), min(lo, v.ml(i))
        if broke_up is None and v.mh(i) > pdh:
            broke_up = i
        if broke_dn is None and v.ml(i) < pdl:
            broke_dn = i
        up_ok = broke_up is not None and broke_up < i <= broke_up + window \
            and v.mc(i) < pdh
        dn_ok = broke_dn is not None and broke_dn < i <= broke_dn + window \
            and v.mc(i) > pdl
        if up_ok or dn_ok:
            if up_ok and dn_ok:     # both in one bar: ambiguous, no trade
                return None
            if up_ok:
                return Trade(direction=-1, entry_bar=i + 1, stop=hi + buffer * d20_,
                             target=None, exit_bar=exit_bar(s))
            return Trade(direction=1, entry_bar=i + 1, stop=lo - buffer * d20_,
                         target=None, exit_bar=exit_bar(s))
    return None


RULES = {"H1_OPEN_DRIFT": open_drift, "H2_EXT_REVERT": ext_revert,
         "H3_PD_REJECT": pd_reject}
PRIMARY = {"H1_OPEN_DRIFT": {}, "H2_EXT_REVERT": {}, "H3_PD_REJECT": {}}
PERTURB = {
    "H1_OPEN_DRIFT": [{"w": w, "stop_mult": m} for w in (5, 15, 30)
                      for m in (0.35, 0.5, 0.75)],
    "H2_EXT_REVERT": [{"k": k, "theta": t} for k in (60, 90, 120)
                      for t in (1.0, 1.5, 2.0)],
    "H3_PD_REJECT": [{"window": w, "buffer": b} for w in (15, 30, 60)
                     for b in (0.05, 0.10, 0.20)],
}

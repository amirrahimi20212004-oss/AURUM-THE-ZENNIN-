"""capital — pricing the funded-account programme that would fund Aurum.

**Public interface. Import from here, not the submodules.**

P350 raises a hypothesis: that Aurum's binding constraint is capital rather
than intelligence, and that the shortest path to a self-funding programme
runs through acquiring existing edges and deploying them into prop-firm
accounts. This package exists to test that hypothesis arithmetically rather
than argue it, by pricing a challenge as the financial instrument it is.

**The result the package is built around.** A challenge is a pair of
absorbing barriers, and in the continuous limit a trader with no edge
reaches the upper one first with probability `drawdown / (target +
drawdown)` — a function of the rules alone. Win rate, reward-to-risk and
trade selection change the variance and therefore how quickly the question
resolves; they cannot change the drift, and only drift moves a barrier
probability.

Bet size is the one exception and it runs the wrong way: lumpy bets
overshoot barriers and waste the distance beyond them, so realistic
position sizes put the zero-edge pass probability *below* the barrier ratio
rather than at it. `models` carries the measured convergence table.

So the fee buys a lottery whose odds the trader cannot improve by sizing,
style or selection — **only by edge** — and `minimum_viable_edge` converts
that into the number that decides the strategy: the per-trade expectancy at
which the programme stops destroying capital.

That number is then comparable against something this repository already
knows a great deal about — its own measured edge, across M102, M104, M105,
M107, M108 and M109.

**What this package refuses to do.** It does not forecast, select trades,
size positions or recommend a firm. It prices a structure given a trade
profile someone else must justify, and every economic input carries an
`EvidenceGrade` so a result can never quietly rest on a vendor's published
pass rate or on an assumption nobody declared.

**Leaf discipline.** This package imports nothing from `aurum_core` outside
itself, so pricing never depends on a database, a data feed or a research
module being importable.
"""

from aurum_core.capital.challenge import (
    DEFAULT_PATHS,
    DEFAULT_SEED,
    simulate_challenge,
    zero_edge_profile,
)
from aurum_core.capital.elce import (
    compute_elce,
    expected_payouts,
    minimum_viable_edge,
)
from aurum_core.capital.models import (
    AccountRules,
    CapitalError,
    ChallengeOutcome,
    ChallengeResult,
    ELCEResult,
    EvidenceGrade,
    TradeProfile,
)

__all__ = [
    "DEFAULT_PATHS",
    "DEFAULT_SEED",
    "AccountRules",
    "CapitalError",
    "ChallengeOutcome",
    "ChallengeResult",
    "ELCEResult",
    "EvidenceGrade",
    "TradeProfile",
    "compute_elce",
    "expected_payouts",
    "minimum_viable_edge",
    "simulate_challenge",
    "zero_edge_profile",
]

# Where Would Renaissance, Citadel Securities, Jane Street, HRT, Jump and
# Two Sigma Spend Twelve Months From This Evidence Base?

**Epistemic status, stated first.** I have no knowledge of any of these firms'
actual research agendas. Nothing below is a claim about their plans. What
follows is an inference from two things that *are* public: their business
models, and the evidence base in M76–M92. Marked **INFERENCE** throughout.
Where something is a verified fact from Aurum's own work it is marked
**VERIFIED**.

---

## 1. The question contains a category error worth naming

**Four of the six named firms are not in the prediction business.**

Citadel Securities, Jane Street, HRT and Jump are principally **market makers
and liquidity providers**. Their core economics is not forecasting where price
goes; it is being the counterparty, earning the bid-ask spread, and managing
inventory and adverse selection well enough to keep it.

**VERIFIED:** M90 measured XAU/USD's median quoted spread at **0.60 price
units**, 2.4× Aurum's configured constant. M92 Part 10 treated that number as
the thing that archived every remaining finding.

**INFERENCE:** those four firms would read the same number as **revenue**.
Aurum spent seventeen milestones measuring, with increasing precision, the size
of the payment it would have to make to the very firms it is benchmarking
against. The measurement is correct; the sign convention on it is a choice about
which side of the trade you are on, and Aurum has only ever modelled one side.

Renaissance and Two Sigma are statistical arbitrage firms and *are* in the
prediction business — but not in the form Phase 1 took. See §3.

---

## 2. They would not have run M76–M92 at all

**INFERENCE, but a strong one, and M84 effectively derived it.**

The break-even requirement was computable before any feature was tested.
Required IC follows from friction, horizon and payoff. M84's own table shows
that at a **physically impossible zero spread**, the 60-minute horizon is still
**1.66× short of break-even** — and break-even buys zero profit.

That calculation needs no data. It needs a friction estimate and an assumed
horizon. Any of the six firms would run it in an afternoon and conclude that
single-instrument OHLC features at 5-minute resolution cannot clear costs,
before building a corpus.

**The single most expensive lesson in M76–M92 is that the feasibility
arithmetic should precede the search, not follow it.** Aurum built 921,119
state-observations and then discovered the target was 18×–357× away.

---

## 3. What a stat-arb firm would do: breadth, not depth

**INFERENCE.** Renaissance and Two Sigma would reject Phase 1's entire shape for
one structural reason: **it has N = 1.**

Sharpe scales roughly with √N across quasi-independent bets. A strategy with
1,000 weakly-correlated positions needs a per-bet effect ~32× smaller than a
strategy with one. M84's finding — an effect explaining 0.0125% of variance
against a 0.22%–3.09% requirement — is fatal at N = 1 and **not obviously fatal
at N = 1,000**.

That is the strongest available argument that Phase 1's conclusion, while
correct for what it tested, does not generalise to a breadth-based programme.
It is also the argument Aurum cannot currently act on:

**VERIFIED:** the equity panel — 3,982 symbols, 71.4 billion ticks, 23 years —
is **survivorship-biased**. LEH, ENRN, SIVB, FRC, CS, TWTR, ATVI, VMW, SPLK are
all absent; every survivor is present with full history.

**INFERENCE:** a firm of this type would spend a meaningful fraction of twelve
months on **data acquisition and cleaning**, not modelling — obtaining a
point-in-time, delisting-inclusive universe with corporate actions. Renaissance
in particular has a public reputation built substantially on data hygiene rather
than exotic modelling.

**VERIFIED:** the one deep, survivorship-free panel Aurum holds is **FX: 62
pairs, median 17.0 years, 36.5 billion ticks**, where survivorship cannot apply
because currency pairs do not delist. That is Aurum's only available breadth,
and it is 62 wide rather than 4,000 — enough to change the arithmetic by ~8×,
not ~32×.

---

## 4. What a market maker would do

**INFERENCE.** Twelve months, in roughly this order:

1. **Connectivity and latency** — exchange membership, colocation, direct feeds.
   Not research; a prerequisite that determines whether anything else pays.
2. **Adverse selection measurement** — of the flow that hits my quotes, which
   part predicts the next move against me? This is the central economic question
   of provision and Aurum has never asked it.
3. **Inventory management** — how does quote placement shift with accumulated
   position, and what does carrying inventory cost.
4. **Queue dynamics** — position in queue, cancellation and replenishment,
   because fill probability at a given price level is the entire revenue model.

**Every one of those is Domain B or Domain E.** None is Domain C, and none
involves a directional forecast.

**The one Phase 1 finding a market maker would immediately use is F-10.** If
execution state has long memory — STRESSED persistence 5.5× the Markov
prediction at k=30, reproduced out of sample on 5.49M ticks — then a quoting
engine should widen and tighten *with* that state rather than treating spread as
stationary. The programme's only surviving finding is a **quoting input**, not a
trading signal, and it survived precisely because it is a statement about
microstructure rather than about price.

---

## 5. What does not transfer to Aurum

Stating this plainly, because "do what Citadel does" is not actionable advice.

| Their advantage | Aurum's position |
|---|---|
| Exchange membership, colocation, direct feeds | None |
| Capital sufficient to warehouse inventory | Unknown, presumed not comparable |
| Designated market maker status and rebates | None |
| Teams of specialists per microstructure sub-problem | One research programme |
| Point-in-time survivorship-free data across asset classes | **Verified absent for equities** |

**Provision at scale is not available to Aurum**, and a roadmap that implied
otherwise would be dishonest. M95 is scoped as a *measurement* study — would
provision have paid — precisely because doing it is out of reach while
measuring whether it would pay is not.

## 6. What does transfer

Four things, all method rather than infrastructure:

1. **Breadth before depth.** Never research one instrument. Aurum's FX panel is
   62 pairs × 17 years and survivorship-free; it has been sitting unused while
   the programme studied a single commodity with 0.4 years of tick history.
2. **Feasibility arithmetic before the search.** Compute the required effect
   size from friction first. If it is unreachable, do not build the corpus.
3. **Microstructure over price path.** Every disproven class in Phase 1 derives
   from the price path; every untested class concerns how trades happen.
4. **Data hygiene as a first-class research activity.** M80's contamination,
   M86's ATR denominator, M91's hour-stamping, M92's survivorship finding — four
   separate cases where the data construction produced the apparent result. That
   is not bad luck; it is the base rate, and these firms staff for it.

---

## 7. The uncomfortable synthesis

**INFERENCE.** Given the same evidence base, the twelve months would divide
roughly:

| Activity | Share |
|---|---|
| Data acquisition, cleaning, point-in-time universe construction | ~40% |
| Microstructure and order book research (Domains B, E) | ~35% |
| Execution and provision infrastructure | ~20% |
| Directional alpha research of the Phase 1 kind | **~0–5%** |

**None of these firms would spend twelve months looking for a directional edge
in one instrument's candles, and the evidence base says Aurum should not have
either.** M84 reached that conclusion on assumed friction; M92 confirmed it on
measured friction; this audit adds that the programme also chose the platform's
shallowest instrument to reach it on.

The genuinely useful reframing is not "what would they research" but **"what
would they consider a research question at all"** — and the answer is: how
trades happen, across many instruments, with data whose construction has been
verified. Phase 2 is built on that, with the honest caveat that the provision
half of their answer requires capital and connectivity Aurum does not have.

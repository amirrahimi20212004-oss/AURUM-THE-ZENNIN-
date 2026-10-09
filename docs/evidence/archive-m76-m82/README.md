# Archive — M76 through M82 evidence

M85's reproducibility audit found these 41 documents existed **only** in an
ephemeral session scratchpad, alongside ~130 analysis scripts. They cover all of
M76, M77, EDC-01, EDC-02, M80, M81 and most of M82, and would have been
destroyed when the container was reclaimed.

They are committed here **as they were written**, unedited, so the record
survives. Read them with three caveats:

1. **The analysis scripts that produced them are not here.** They were not
   preserved. These reports are therefore *readable* but not *re-runnable*; an
   independent reviewer can check the reasoning, not the computation. The
   inputs, however, are committed and tested — `research_runner/state_sampler.py`,
   `intelligence/features.py`, `intelligence/regime.py` — so the corpora are
   re-derivable in principle.
2. **Several claims here were later falsified or corrected**, mostly by
   Aurum itself. `docs/evidence/m85-audit/claim-inventory.md` gives the status
   of all 69 major claims. Do not read any document here as current.
3. **Every reference to "measured" friction is wrong.** The 0.25 price-unit
   round-trip cost is *configured*, not measured — `CostModel` has no defaults
   and DOC-11 §5/§11 defers both spread and slippage to B-03. Corrected in
   M85 Phase 5.

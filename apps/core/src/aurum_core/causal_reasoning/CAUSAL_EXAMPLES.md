# Causal Examples — `aurum_core.causal_reasoning`

Six worked examples, each runnable as-is. Every output shown below was
produced by actually running the code, not hand-written.

## 1. A causal chain

*Rain causes wet ground; wet ground causes flooding.*

```python
from aurum_core.causal_reasoning import (
    Cause, build_causal_model, build_causal_relation,
    cause_propagation, forward_influence_tracing,
    causal_trace_reconstruction, backward_cause_tracing,
)
from aurum_core.causal_reasoning.entities import as_effect

rain = Cause(id="rain", label="Rain")
wet_ground = Cause(id="wet_ground", label="Wet Ground")
flooding = Cause(id="flooding", label="Flooding")

r1 = build_causal_relation(id="r1", cause=rain, effect=as_effect(wet_ground), mechanism="water saturates the soil")
r2 = build_causal_relation(id="r2", cause=wet_ground, effect=as_effect(flooding), mechanism="saturated soil cannot absorb more water")
model = build_causal_model(entities=(rain, wet_ground, flooding), relations=(r1, r2))

steps = cause_propagation(model, "rain")
print([(s.cause_id, s.effect_id) for s in steps])
```

Output:

```
[('rain', 'wet_ground'), ('wet_ground', 'flooding')]
```

`forward_influence_tracing` gives the deduplicated, path-carrying view
instead:

```python
for inf in forward_influence_tracing(model, "rain"):
    print(inf.target.id, [s.effect_id for s in inf.path.steps])
```

```
flooding ['wet_ground', 'flooding']
wet_ground ['wet_ground']
```

Point-to-point and root-cause queries:

```python
trace = causal_trace_reconstruction(model, "rain", "flooding")
print([(s.cause_id, s.effect_id) for s in trace.path.steps])
# [('rain', 'wet_ground'), ('wet_ground', 'flooding')]

roots = backward_cause_tracing(model, "flooding")
print([t.source_id for t in roots])
# ['rain']
```

## 2. A diamond convergence

*A rate cut affects growth through two independent channels.*

```python
policy = Cause(id="policy", label="Rate Cut")
lending = Cause(id="lending", label="Cheaper Lending")
spending = Cause(id="spending", label="Consumer Spending")
growth = Cause(id="growth", label="GDP Growth")

d1 = build_causal_relation(id="d1", cause=policy, effect=as_effect(lending), mechanism="lower rates reduce borrowing cost")
d2 = build_causal_relation(id="d2", cause=policy, effect=as_effect(spending), mechanism="lower rates reduce saving incentive")
d3 = build_causal_relation(id="d3", cause=lending, effect=as_effect(growth), mechanism="cheaper credit funds investment")
d4 = build_causal_relation(id="d4", cause=spending, effect=as_effect(growth), mechanism="higher spending increases demand")
diamond = build_causal_model(entities=(policy, lending, spending, growth), relations=(d1, d2, d3, d4))

for inf in forward_influence_tracing(diamond, "policy"):
    print(inf.target.id, "via", [s.relation_id for s in inf.path.steps])
```

Output:

```
growth via ['d1', 'd3']
lending via ['d1']
spending via ['d2']
```

`growth` is reachable via two paths, but `forward_influence_tracing`
reports exactly one `Influence` for it — the canonical (first
discovered, here the lending channel) path. `propagation.
cause_propagation` would list both `d3` and `d4` as separate steps
into `growth` instead; use it when you need every edge, not just one
representative path per target.

## 3. Intervention — a transmission channel breaks down

```python
from aurum_core.causal_reasoning import apply_intervention, build_intervention

sever_lending = build_intervention(
    id="i1", kind="remove_relation",
    description="rate transmission to lending breaks down", target_id="d1",
)
after = apply_intervention(diamond, sever_lending)

trace = causal_trace_reconstruction(after, "policy", "growth")
print(trace is not None, [s.relation_id for s in trace.path.steps])
```

Output:

```
True ['d2', 'd4']
```

Growth is still reachable — through the spending channel alone. `diamond`
itself is untouched; `after` is a new, independent `CausalModel`.

## 4. The three counterfactual examples

*"If X were removed...", "If Y were added...", "If assumption A
changed..." — the milestone's own three questions, none of them
assigning a probability.*

```python
from aurum_core.causal_reasoning import build_counterfactual, counterfactual_evaluation
from aurum_core.causal_reasoning.assumptions import Assumption

asm = Assumption(id="asm-transmission", description="rate cuts pass through to lending rates")
r1_with_asm = build_causal_relation(
    id="r1", cause=rain, effect=as_effect(wet_ground), mechanism="water saturates the soil",
    assumption_ids=("asm-transmission",),
)
model_with_asm = build_causal_model(
    entities=(rain, wet_ground, flooding), relations=(r1_with_asm, r2), assumptions=(asm,)
)

# "If X (the rain -> wet_ground relation) were removed..."
cf_remove = build_counterfactual(id="cf1", kind="remove_relation", description="...", target_id="r1")
scenario = counterfactual_evaluation(model_with_asm, cf_remove, "rain")
print("remove:", scenario.newly_unreachable_ids, scenario.still_reachable_ids)

# "If Y (a new relation) were added..."
drought_relief = Cause(id="drought_relief", label="Drought Relief")
cf_add = build_counterfactual(
    id="cf2", kind="add_relation", description="...",
    new_relation=build_causal_relation(
        id="r3", cause=rain, effect=as_effect(drought_relief), mechanism="rain directly relieves drought"
    ),
)
model_with_z = model_with_asm.with_entity(drought_relief)
scenario = counterfactual_evaluation(model_with_z, cf_add, "rain")
print("add:", scenario.newly_reachable_ids, scenario.still_reachable_ids)

# "If assumption A changed..."
cf_assumption = build_counterfactual(
    id="cf3", kind="invalidate_assumption", description="...", target_id="asm-transmission"
)
scenario = counterfactual_evaluation(model_with_asm, cf_assumption, "rain")
print("assumption:", scenario.newly_unreachable_ids)
```

Output:

```
remove: ('flooding', 'wet_ground') ()
add: ('drought_relief',) ('flooding', 'wet_ground')
assumption: ('flooding', 'wet_ground')
```

Invalidating the assumption has the same structural consequence as
removing the relation directly — it cascades to remove every relation
that declared reliance on it, here just `r1`.

## 5. A feedback loop, explained

*Demand raises price; price incentivizes supply; abundant supply frees
budget for more demand — a genuine three-entity causal loop.*

```python
demand = Cause(id="demand", label="Demand")
price = Cause(id="price", label="Price")
supply = Cause(id="supply", label="Supply")
loop_r1 = build_causal_relation(id="lr1", cause=demand, effect=as_effect(price), mechanism="higher demand raises price")
loop_r2 = build_causal_relation(id="lr2", cause=price, effect=as_effect(supply), mechanism="higher price incentivizes supply")
loop_r3 = build_causal_relation(id="lr3", cause=supply, effect=as_effect(demand), mechanism="abundant supply satisfies pent-up demand, freeing budget for more demand elsewhere")
loop_model = build_causal_model(entities=(demand, price, supply), relations=(loop_r1, loop_r2, loop_r3))

from aurum_core.causal_reasoning import generate_explanation, build_plain_text_renderer

explanation = generate_explanation(loop_model, "demand")
print(build_plain_text_renderer().render(explanation))
```

Output:

```
Demand is causally explained by Demand, via 3 relation(s). Part of this reasoning passes through a causal loop.

Reasoning trace:
  - Explaining 'Demand' (demand).
  - 'Demand' (demand) is part of a causal loop feeding into 'Demand', traced back 3 step(s).
Causal chain:
  - Demand -> Price (higher demand raises price)
  - Price -> Supply (higher price incentivizes supply)
  - Supply -> Demand (abundant supply satisfies pent-up demand, freeing budget for more demand elsewhere)
Affected entities: demand, price, supply
```

Nothing raises and nothing loops forever: the tree walks all the way
around the cycle once, then prunes at the repeated entity — and every
relation the loop passes through still shows up in `causal_chain`,
`affected_entities`, and the narrative, not just the tree.

## 6. `CausalEngine` end to end

```python
from aurum_core.causal_reasoning import (
    build_causal_engine, build_reasoning_context,
    build_reasoning_session, build_single_session_source,
)

context = build_reasoning_context(id="ctx-1", description="baseline", active_assumption_ids=("asm-transmission",))
session = build_reasoning_session(id="s1", model=model_with_asm, context=context)
engine = build_causal_engine(build_single_session_source(session))

print("valid:", engine.validate_assumptions().valid)

new_session = engine.apply(
    build_intervention(id="i2", kind="remove_relation", description="d", target_id="r1")
)
print("after apply, has r1:", new_session.model.has_relation("r1"))
print("intervention_history:", [i.id for i in new_session.intervention_history])
```

Output:

```
valid: True
after apply, has r1: False
intervention_history: ['i2']
```

`engine.source.current_session()` is still the *original* session —
`engine.apply` never mutates it. Thread `new_session` forward yourself
(e.g. `build_single_session_source(new_session)`) for the next call.

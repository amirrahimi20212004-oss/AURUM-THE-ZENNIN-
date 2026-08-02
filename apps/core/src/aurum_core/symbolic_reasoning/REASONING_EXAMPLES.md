# Reasoning Examples — `aurum_core.symbolic_reasoning`

Six worked examples, each runnable as-is. Every output shown below was
produced by actually running the code, not hand-written.

## 1. A classic syllogism

*All men are mortal. Socrates is a man. Therefore Socrates is mortal.*

```python
from aurum_core.symbolic_reasoning import (
    Entity, InferenceEngine, Predicate, Variable,
    build_fact, build_knowledge_base, build_relation, build_rule,
)

man = Predicate(name="man", arity=1)
mortal = Predicate(name="mortal", arity=1)
socrates = Entity(name="socrates")
X = Variable(name="?X")

fact_man = build_fact(build_relation(man, socrates))
mortal_rule = build_rule(
    "all_men_are_mortal", build_relation(mortal, X), build_relation(man, X)
)
kb = build_knowledge_base(facts=[fact_man], rules=[mortal_rule])

result = InferenceEngine().infer(kb)
for fact in result.sorted_facts():
    print(fact.relation.predicate.name, [t.name for t in fact.relation.terms])
```

Output:

```
man ['socrates']
mortal ['socrates']
```

The explanation for `mortal(socrates)`:

```python
target = build_fact(build_relation(mortal, socrates))
explanation = result.explanation_for(target)

explanation.is_originating()   # False
explanation.rule.name          # 'all_men_are_mortal'
[(p.fact.relation.predicate.name, [t.name for t in p.fact.relation.terms])
 for p in explanation.premises]
# [('man', ['socrates'])]
```

## 2. Family tree — transitive closure via recursion

`ancestor` is derived recursively from `parent`, over a four-generation
chain alice -> bob -> carol -> dana.

```python
parent = Predicate(name="parent", arity=2)
ancestor = Predicate(name="ancestor", arity=2)
alice, bob, carol, dana = (Entity(name=n) for n in ("alice", "bob", "carol", "dana"))
Y, Z = Variable(name="?Y"), Variable(name="?Z")

facts = [
    build_fact(build_relation(parent, alice, bob)),
    build_fact(build_relation(parent, bob, carol)),
    build_fact(build_relation(parent, carol, dana)),
]
ancestor_base = build_rule(
    "ancestor_base", build_relation(ancestor, X, Y), build_relation(parent, X, Y)
)
ancestor_step = build_rule(
    "ancestor_step",
    build_relation(ancestor, X, Z),
    build_relation(parent, X, Y),
    build_relation(ancestor, Y, Z),
)
kb = build_knowledge_base(facts=facts, rules=[ancestor_base, ancestor_step])
result = InferenceEngine().infer(kb)
```

Every `ancestor` pair forward chaining derives (six, from three facts):

```
('alice', 'bob')
('alice', 'carol')
('alice', 'dana')
('bob', 'carol')
('bob', 'dana')
('carol', 'dana')
```

The proof tree for the deepest one, `ancestor(alice, dana)`:

```python
explanation = result.explanation_for(build_fact(build_relation(ancestor, alice, dana)))

explanation.originating_facts()
# [('alice', 'bob'), ('bob', 'carol'), ('carol', 'dana')]   -- every parent fact used

explanation.rules_fired()
# ['ancestor_base', 'ancestor_step']

explanation.intermediate_conclusions()
# [('bob', 'dana'), ('carol', 'dana')]   -- derived along the way, excluding the root itself
```

`ancestor_step` fired on its own prior output twice to reach this
conclusion — recursion, handled by nothing more than repeated
fixed-point passes.

## 3. Answering one question without computing everything

Reusing the knowledge base from Example 2: "who is alice an ancestor
of?" — backward chaining, via a variable-containing `Query`.

```python
from aurum_core.symbolic_reasoning import Query

answer = InferenceEngine().query(kb, Query(goal=build_relation(ancestor, alice, Z)))
for fact in answer.sorted_facts():
    print([t.name for t in fact.relation.terms])
```

Output:

```
['alice', 'bob']
['alice', 'carol']
['alice', 'dana']
```

Unlike `infer()`, this never computes `ancestor(bob, dana)` or
`ancestor(carol, dana)` — they are true, but irrelevant to the goal
asked.

## 4. Graph reachability with a genuine data cycle

A four-node cycle (`n1 -> n2 -> n3 -> n4 -> n1`) under a `reachable`
transitive-closure rule. This is the case that actually exercises
forward chaining's termination guarantee: with a cycle in the data,
naive repeated application would loop forever *unless* the algorithm's
termination is structural, not merely "no more new facts appeared
last time I checked."

```python
edge = Predicate(name="edge", arity=2)
reachable = Predicate(name="reachable", arity=2)
n1, n2, n3, n4 = (Entity(name=n) for n in ("n1", "n2", "n3", "n4"))

edge_facts = [
    build_fact(build_relation(edge, n1, n2)),
    build_fact(build_relation(edge, n2, n3)),
    build_fact(build_relation(edge, n3, n4)),
    build_fact(build_relation(edge, n4, n1)),   # closes the cycle
]
reachable_base = build_rule(
    "reachable_base", build_relation(reachable, X, Y), build_relation(edge, X, Y)
)
reachable_step = build_rule(
    "reachable_step",
    build_relation(reachable, X, Z),
    build_relation(edge, X, Y),
    build_relation(reachable, Y, Z),
)
kb = build_knowledge_base(facts=edge_facts, rules=[reachable_base, reachable_step])
result = InferenceEngine().infer(kb)
```

This completes immediately (no hang) and derives **16** `reachable`
pairs — every node reaches every node, including itself, since the
cycle makes every node its own eventual successor:

```python
len([f for f in result.facts if f.relation.predicate == reachable])   # 16
(n1, n1) in {tuple(f.relation.terms) for f in result.facts
             if f.relation.predicate == reachable}                     # True
```

## 5. Cyclic rule protection: a self-referential rule with no base case

```python
p = Predicate(name="p", arity=1)
self_ref = build_rule("self_ref", build_relation(p, X), build_relation(p, X))
kb = build_knowledge_base(rules=[self_ref])

answer = InferenceEngine().query(kb, Query(goal=build_relation(p, alice)))
len(answer.facts)   # 0
```

`p(?X) :- p(?X)` alone can never establish anything — the only way to
"prove" it is to already have proved it. Backward chaining recognises
the repeated goal on its own proof stack and prunes that branch
immediately: **no hang, no exception, just a correctly empty answer.**
If a direct fact `p(alice)` were also asserted in the same knowledge
base, that separate, non-cyclic proof path would still succeed
normally — the pruned branch does not poison the rest of the search.

## 6. Reasoning over a custom storage backend

Nothing above actually requires `KnowledgeBase` — only the
`KnowledgeSource` Protocol (`facts()`, `rules()`). Here is the
Socrates example again, over a knowledge source that shares no code
with `KnowledgeBase` at all:

```python
from dataclasses import dataclass
from aurum_core.symbolic_reasoning import Fact, Rule

@dataclass(frozen=True, slots=True)
class ListBackedSource:
    fact_list: list[Fact]
    rule_list: list[Rule]

    def facts(self) -> frozenset[Fact]:
        return frozenset(self.fact_list)

    def rules(self) -> tuple[Rule, ...]:
        return tuple(self.rule_list)

custom_source = ListBackedSource(fact_list=[fact_man], rule_list=[mortal_rule])
result = InferenceEngine().infer(custom_source)
len(result.facts)   # 2 -- man(socrates) and mortal(socrates), identical to Example 1
```

`InferenceEngine`, `run_forward_chaining`, and `run_backward_chaining`
all accept this exactly as they accept a real `KnowledgeBase` —
"concrete storage must remain replaceable," proved by actually
replacing it.

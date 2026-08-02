# Developer Guide — `aurum_core.symbolic_reasoning`

A task-oriented companion to `README.md` and `docs/78`. `README.md`
explains what the package *is*; this explains how to actually build
something with it.

## 1. The vocabulary, in one paragraph

An `Entity` names a specific thing (`"alice"`). A `Variable` names an
unknown to be solved for (`"?X"`). A `Predicate` names a relation
schema with a fixed arity (`"parent"`, arity 2). A `Relation` applies
a `Predicate` to a tuple of terms (`parent(?X, "bob")`) — it may
contain `Variable`s. A `Fact` is a `Relation` that is fully ground (no
`Variable` anywhere) — the only thing a `KnowledgeBase` ever actually
stores. A `Rule` is `head :- body` — if every relation in `body` holds
(under some consistent binding), `head` holds too.

## 2. Declaring a vocabulary

```python
from aurum_core.symbolic_reasoning import Entity, Predicate, Variable

parent = Predicate(name="parent", arity=2)
ancestor = Predicate(name="ancestor", arity=2)

alice, bob, carol = (Entity(name=n) for n in ("alice", "bob", "carol"))
X, Y, Z = (Variable(name=f"?{n}") for n in ("X", "Y", "Z"))
```

Nothing here is registered anywhere — `Entity`/`Predicate`/`Variable`
are plain, immutable values. Two `Entity`s (or `Predicate`s, or
`Variable`s) built separately with the same name *are* the same value
(equality is structural, not by identity).

## 3. Building facts and rules

```python
from aurum_core.symbolic_reasoning import build_fact, build_relation, build_rule

fact_alice_bob = build_fact(build_relation(parent, alice, bob))
fact_bob_carol = build_fact(build_relation(parent, bob, carol))

# ancestor(?X, ?Y) :- parent(?X, ?Y)
ancestor_base = build_rule(
    "ancestor_base",
    build_relation(ancestor, X, Y),
    build_relation(parent, X, Y),
)

# ancestor(?X, ?Z) :- parent(?X, ?Y), ancestor(?Y, ?Z)
ancestor_step = build_rule(
    "ancestor_step",
    build_relation(ancestor, X, Z),
    build_relation(parent, X, Y),
    build_relation(ancestor, Y, Z),
)
```

Always use `build_relation`/`build_fact`/`build_rule` rather than the
dataclass constructors directly — they validate (arity, groundness,
rule safety) in one step instead of letting a malformed value exist
even briefly.

**Rule safety**: every `Variable` in a rule's `head` must appear
somewhere in its `body`, or `build_rule` raises `InvalidRuleError`.
`ancestor(?X, ?Y) :- man(?X)` is rejected — `?Y` would be unbound in
the head, which would let forward chaining "invent" an entity nothing
in the knowledge base actually names.

## 4. Building a knowledge base

```python
from aurum_core.symbolic_reasoning import build_knowledge_base

kb = build_knowledge_base(
    facts=[fact_alice_bob, fact_bob_carol],
    rules=[ancestor_base, ancestor_step],
)
```

A `KnowledgeBase` is immutable. Adding a fact or rule after the fact
returns a *new* `KnowledgeBase`:

```python
kb2 = kb.with_fact(build_fact(build_relation(parent, carol, alice)))
assert kb.facts() != kb2.facts()   # kb itself is untouched
```

Duplicate facts collapse silently (adding the same fact twice is a
no-op); duplicate rule *names* raise `DuplicateRuleNameError` — two
different rules may never share a name.

## 5. Running inference

```python
from aurum_core.symbolic_reasoning import InferenceEngine

engine = InferenceEngine()
result = engine.infer(kb)          # forward chaining to a fixed point

for fact in result.sorted_facts():
    print(fact.relation.predicate.name, [t.name for t in fact.relation.terms])
```

`infer` computes *everything* the knowledge base entails. If you only
need to know whether (or how) one specific thing is provable, use
`query` instead — it backward-chains, computing only what the goal
actually needs:

```python
from aurum_core.symbolic_reasoning import Query

goal = build_relation(ancestor, alice, Z)      # "who is alice an ancestor of?"
answer = engine.query(kb, Query(goal=goal))

for fact in answer.sorted_facts():
    print([t.name for t in fact.relation.terms])
```

Both `infer` and `query` return an `InferenceResult` — the same type,
regardless of which chaining direction actually answered the
question.

## 6. Reading an explanation

Every fact an `InferenceResult` reports has a complete proof:

```python
target = build_fact(build_relation(ancestor, alice, carol))
explanation = result.explanation_for(target)

explanation.is_originating()            # False -- it was derived, not asserted
explanation.rule                        # the Rule that concluded it
explanation.premises                    # the Explanation of each body relation's match
explanation.originating_facts()         # every leaf fact this proof rests on
explanation.rules_fired()               # every distinct rule anywhere in the proof
explanation.intermediate_conclusions()  # every derived fact along the way, excluding the root
```

A leaf `Explanation` (`rule is None`) is a fact that was asserted
directly — never derived. Nothing in this package can ever hand back
a fact without an `Explanation` you can inspect this way.

## 7. Common pitfalls

**Reusing a `Variable` name across unrelated rules is fine.** Every
rule's own variables are renamed apart internally the moment backward
chaining instantiates it — a rule's `?X` never leaks into, or
collides with, a caller's own `?X`. You do not need globally unique
variable names.

**A rule with no inequality guard can derive "reflexive" facts.** This
engine has no built-in negation or inequality. `sibling(?Y, ?Z) :-
parent(?X, ?Y), parent(?X, ?Z)` will also derive `sibling(bob, bob)` —
correct Datalog semantics for a rule written this way, not a bug. If
you need `?Y != ?Z`, you must encode that at the modelling level
(e.g. a separate predicate the caller filters), since this engine
performs no comparison beyond unification.

**`infer()` computes the whole fixed point; `query()` does not.** If
you only need one answer, prefer `query` — it can be dramatically
cheaper on a large knowledge base, since it never computes facts
unrelated to the goal.

**A self-referential or mutually-recursive rule with no independent
base case proves nothing — silently, not with an error.** This is the
correct, intended behaviour ("cyclic rule protection"), not a bug to
work around.

## 8. Extending with a new storage backend

Nothing in `matching.py`/`forward_chaining.py`/`backward_chaining.py`
depends on the concrete `KnowledgeBase` type — only on the
`KnowledgeSource` Protocol (`facts()`, `rules()`). Any object with
those two methods works:

```python
from dataclasses import dataclass
from aurum_core.symbolic_reasoning import Fact, InferenceEngine, Rule

@dataclass(frozen=True, slots=True)
class MyStorageBackend:
    def facts(self) -> frozenset[Fact]: ...
    def rules(self) -> tuple[Rule, ...]: ...

InferenceEngine().infer(MyStorageBackend())   # works -- no KnowledgeBase involved
```

See `REASONING_EXAMPLES.md` for full worked examples.

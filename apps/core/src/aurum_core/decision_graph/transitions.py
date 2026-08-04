"""`TransitionTable`/`TransitionEngine` (`docs/81` §7, "Transition
Engine") -- rule-based, deterministic next-state resolution:
"Transitions must be rule-based. Never LLM-driven." Given the current
state's own name and whether its `StateOutcome` succeeded or failed,
look up the next state name from an explicit, caller-supplied table --
never inferred, never guessed. The milestone's own worked example
("Validation passed -> Feature Engineering", "Validation failed ->
Recover", "Recover exceeded -> Escalate", "Human approved -> Resume")
is exactly one `TransitionRule` per line.
"""

from dataclasses import dataclass
from typing import Literal

TransitionKind = Literal["success", "failure"]
"""What a `TransitionRule` keys off of -- the `StateOutcome.success`
flag the state just produced. Only two kinds exist because that is the
only signal a `StateHandler` itself reports; recovery-ladder-specific
routing (`docs/81` §9's own "Recover exceeded -> Escalate") is
`recovery.py`'s own concern, layered on top, not a third kind here."""


class UnknownTransitionError(LookupError):
    """Raised when the table has no rule for `(state, kind)` -- a gap
    in the transition table is a configuration error, never silently
    defaulted to "just stop" or "just continue.\" """


class AmbiguousTransitionError(ValueError):
    """Raised when two rules declare different targets for the
    identical `(state, kind)` pair -- caught at table-construction
    time, never resolved by "first match wins" at run time."""


@dataclass(frozen=True, slots=True, kw_only=True)
class TransitionRule:
    state: str
    kind: TransitionKind
    next_state: str


def transition_rule_sort_key(rule: TransitionRule) -> tuple[str, str]:
    """`docs/81` §7. Canonical order: `state` then `kind`."""
    return (rule.state, rule.kind)


@dataclass(frozen=True, slots=True, kw_only=True)
class TransitionTable:
    """The complete, deterministic rule set one graph run resolves
    every transition against."""

    rules: tuple[TransitionRule, ...]

    def next_state(self, *, state: str, kind: TransitionKind) -> str:
        """`docs/81` §7. The one, pure lookup this engine performs --
        never inference, never a default guess."""
        for rule in self.rules:
            if rule.state == state and rule.kind == kind:
                return rule.next_state
        raise UnknownTransitionError(f"no transition rule for ({state!r}, {kind!r})")

    def has_rule(self, *, state: str, kind: TransitionKind) -> bool:
        return any(r.state == state and r.kind == kind for r in self.rules)


def build_transition_table(rules: tuple[TransitionRule, ...]) -> TransitionTable:
    """`docs/81` §7. The one constructor every caller should use --
    validates no `(state, kind)` pair is declared twice with two
    different targets."""
    seen: dict[tuple[str, str], str] = {}
    for rule in rules:
        key = (rule.state, rule.kind)
        if key in seen and seen[key] != rule.next_state:
            raise AmbiguousTransitionError(
                f"ambiguous transition rule for {key}: both {seen[key]!r} and "
                f"{rule.next_state!r} declared"
            )
        seen[key] = rule.next_state
    return TransitionTable(rules=tuple(sorted(rules, key=transition_rule_sort_key)))

"""Shared machinery for experiment adapters.

An adapter's job is narrow: say where each value lives. It reads through
`GitEvidence`, so it cannot see an uncommitted file, and it builds every
value through `ClaimBook`, so nothing can enter a video without a source
address or a recomputable derivation.
"""

from __future__ import annotations

import ast
import operator
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from typing import Any

from ..contract import Claim, ExecutionKind, Scalar, VideoEvidence
from ..sources import EvidenceError, GitEvidence

_BINOPS: dict[type[ast.operator], Callable[[float, float], float]] = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
}


def evaluate(formula: str, values: Mapping[str, float]) -> float:
    """Evaluate `+ - * /` over named inputs. Nothing else is accepted, so a
    derivation in a manifest is always something a reader can redo by hand."""

    def walk(node: ast.AST) -> float:
        if isinstance(node, ast.Expression):
            return walk(node.body)
        if isinstance(node, ast.BinOp) and type(node.op) in _BINOPS:
            return _BINOPS[type(node.op)](walk(node.left), walk(node.right))
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub):
            return -walk(node.operand)
        if isinstance(node, ast.Name):
            if node.id not in values:
                raise EvidenceError(
                    f"formula {formula!r} uses unknown input {node.id!r}"
                )
            return float(values[node.id])
        if isinstance(node, ast.Constant) and isinstance(node.value, int | float):
            return float(node.value)
        raise EvidenceError(
            f"formula {formula!r}: unsupported syntax {type(node).__name__}"
        )

    return walk(ast.parse(formula, mode="eval"))


@dataclass
class ClaimBook:
    ev: GitEvidence
    claims: dict[str, Claim] = field(default_factory=dict)

    def _add(self, claim: Claim) -> Claim:
        if claim.id in self.claims:
            raise ValueError(f"duplicate claim id {claim.id}")
        self.claims[claim.id] = claim
        return claim

    def json(
        self,
        cid: str,
        label: str,
        path: str,
        pointer: str,
        *,
        kind: ExecutionKind = ExecutionKind.SIMULATED_EXECUTION,
        unit: str = "",
        note: str = "",
    ) -> Claim:
        value, ref = self.ev.json_at(path, pointer)
        if not isinstance(value, int | float | str | bool):
            raise EvidenceError(f"{path}{pointer} is not a scalar")
        return self._add(Claim(cid, label, value, kind, (ref,), unit=unit, note=note))

    def quote(
        self,
        cid: str,
        label: str,
        path: str,
        needle: str,
        *,
        kind: ExecutionKind = ExecutionKind.METHODOLOGY,
        value: Scalar | None = None,
        unit: str = "",
        note: str = "",
    ) -> Claim:
        """Cite one line of a text file. The claim's value is the quoted text
        itself unless `value` gives the number that line states, in which
        case QA checks the number appears in the line."""
        _line, ref = self.ev.text_line(path, needle)
        return self._add(
            Claim(
                cid,
                label,
                needle if value is None else value,
                kind,
                (ref,),
                unit=unit,
                note=note,
            )
        )

    def code(
        self,
        cid: str,
        label: str,
        path: str,
        name: str,
        key: str | None = None,
        *,
        kind: ExecutionKind = ExecutionKind.METHODOLOGY,
        unit: str = "",
        note: str = "",
    ) -> Claim:
        value, ref = self.ev.python_constant(path, name)
        if key is not None:
            value = value[key]
            ref = self.ev.ref(path, f"code:{name}/{key}")
        if not isinstance(value, int | float | str | bool):
            raise EvidenceError(f"{path}:{name} is not a scalar")
        return self._add(Claim(cid, label, value, kind, (ref,), unit=unit, note=note))

    def derive(
        self,
        cid: str,
        label: str,
        formula: str,
        inputs: Mapping[str, str],
        *,
        kind: ExecutionKind = ExecutionKind.SIMULATED_EXECUTION,
        unit: str = "",
        note: str = "",
    ) -> Claim:
        """`inputs` maps formula variable -> claim id."""
        values: dict[str, float] = {}
        for var, claim_id in inputs.items():
            v = self.claims[claim_id].value
            if isinstance(v, bool) or not isinstance(v, int | float):
                raise EvidenceError(
                    f"derivation {cid}: input {claim_id} is not numeric"
                )
            values[var] = float(v)
        value = evaluate(formula, values)
        spelled = formula
        for var, claim_id in inputs.items():
            spelled = spelled.replace(var, f"[{claim_id}]")
        return self._add(
            Claim(
                cid,
                label,
                value,
                kind,
                (),
                unit=unit,
                derivation=f"{formula}  where "
                + ", ".join(f"{v}={c}" for v, c in inputs.items()),
                inputs=tuple(inputs.values()),
                note=note,
            )
        )


def recompute(claim: Claim, claims: Mapping[str, Claim]) -> float:
    """Redo a derived claim from its recorded inputs."""
    if claim.derivation is None:
        raise ValueError(f"{claim.id} is not derived")
    formula, _, bindings = claim.derivation.partition("  where ")
    values: dict[str, float] = {}
    for part in bindings.split(", "):
        var, _, cid = part.partition("=")
        v = claims[cid].value
        assert isinstance(v, int | float)
        values[var] = float(v)
    return evaluate(formula, values)


class Adapter:
    """Interface every experiment adapter implements."""

    experiment_id: str
    # The commit the evidence is pinned to, and the branch it is expected on.
    commit: str
    branch: str

    def build(self, ev: GitEvidence) -> VideoEvidence:  # pragma: no cover - interface
        raise NotImplementedError

    def cross_checks(self, ev: VideoEvidence) -> list[tuple[str, bool, str]]:
        """Identities the evidence must satisfy. (name, passed, detail)."""
        return []

    def describe(self) -> dict[str, Any]:
        return {
            "experiment_id": self.experiment_id,
            "commit": self.commit,
            "branch": self.branch,
        }

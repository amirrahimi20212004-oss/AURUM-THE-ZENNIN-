"""Challenger — one experimental variation of a champion (task brief
"Challenger"/"Scientific Method" sections): **exactly one** named
parameter may differ from its parent champion's own `parameter_values`.
This is enforced structurally, not merely checked: `create_challenger`'s
public signature accepts only a single `varied_parameter_id`/`new_value`
pair, never a full replacement mapping a caller could accidentally
diverge in more than one place — the full `parameter_values` set is
always *computed* by this module as "the champion's values with exactly
one override", never accepted as an argument. `validate_single_variable_diff`
is kept as an independent, directly callable check (defense in depth,
and the adversarial-test surface DOC-15 AC-15-4's spirit asks for) for
any future caller that does supply two full mappings to compare.

"Nothing may exist without a hypothesis" (task brief): `create_challenger`
requires `hypothesis_id` to already be registered via
`research.hypotheses.register_hypothesis` — mirrors
`research.experiments.create_experiment`'s own structural refusal
exactly, reused by direct call, not re-derived.
"""

from collections.abc import Mapping
from dataclasses import dataclass
from datetime import UTC, datetime
from hashlib import sha256
from json import dumps

from aurum_contracts import DecimalValue
from sqlalchemy import select

from aurum_core.challenger.champions import Champion, get_champion
from aurum_core.challenger.db import session_scope
from aurum_core.challenger.models import ChallengerRow
from aurum_core.common.identifiers import new_id
from aurum_core.research.hypotheses import latest_status


class ChallengerError(ValueError):
    """A challenger creation request violated this module's rules —
    including, most importantly, the one-variable Scientific Method
    rule (task brief: "Reject any experiment that changes more than one
    independent variable")."""


def _require_nonempty(value: str, *, field_name: str) -> None:
    if not value.strip():
        raise ChallengerError(f"{field_name} must be a non-empty string")


@dataclass(frozen=True, slots=True, kw_only=True)
class Challenger:
    challenger_id: str
    champion_id: str
    hypothesis_id: str
    strategy_id: str
    strategy_version: str
    varied_parameter_id: str
    varied_parameter_display_alias: str
    base_value: DecimalValue
    challenger_value: DecimalValue
    parameter_values: Mapping[str, DecimalValue]
    rationale: str
    author: str
    fingerprint: str
    created_at: datetime


def validate_single_variable_diff(
    *,
    champion_values: Mapping[str, DecimalValue],
    challenger_values: Mapping[str, DecimalValue],
) -> str:
    """Independent defense-in-depth check (task brief's "Scientific
    Method" — "if multiple variables are modified: reject the
    experiment"): compares two full parameter-value mappings and raises
    `ChallengerError` unless exactly one key's value differs and no key
    was added or removed. Returns the one differing `parameter_id` on
    success. `create_challenger` does not need to call this for its own
    normal path (its signature makes a multi-variable diff structurally
    impossible), but it is exercised directly by the adversarial test
    for this rule, and is available to any future caller that builds a
    full mapping some other way."""
    if set(champion_values) != set(challenger_values):
        raise ChallengerError(
            "challenger parameter set must declare exactly the same parameter_ids "
            "as its champion — adding or removing a parameter is not a valid "
            "single-variable challenger"
        )
    differing = [
        parameter_id
        for parameter_id in champion_values
        if champion_values[parameter_id].to_decimal()
        != challenger_values[parameter_id].to_decimal()
    ]
    if len(differing) == 0:
        raise ChallengerError(
            "challenger parameter set is identical to its champion's — a challenger "
            "must vary exactly one parameter, not zero"
        )
    if len(differing) > 1:
        raise ChallengerError(
            f"challenger varies {len(differing)} parameters ({sorted(differing)}) — "
            "the Scientific Method rule permits exactly one independent variable per "
            "challenger (task brief: 'never allow ATR + Stop + Session in the same "
            "challenger')"
        )
    return differing[0]


def _serialise_parameter_values(values: Mapping[str, DecimalValue]) -> dict[str, str]:
    return {
        parameter_id: str(value.to_decimal()) for parameter_id, value in values.items()
    }


def _deserialise_parameter_values(values: Mapping[str, str]) -> dict[str, DecimalValue]:
    return {
        parameter_id: DecimalValue.from_str(value)
        for parameter_id, value in values.items()
    }


def compute_challenger_fingerprint(
    *,
    champion_id: str,
    varied_parameter_id: str,
    challenger_value: DecimalValue,
) -> str:
    payload = {
        "champion_id": champion_id,
        "varied_parameter_id": varied_parameter_id,
        "challenger_value": str(challenger_value.to_decimal()),
    }
    return sha256(dumps(payload, sort_keys=True).encode("utf-8")).hexdigest()


def create_challenger(
    *,
    champion_id: str,
    hypothesis_id: str,
    varied_parameter_id: str,
    varied_parameter_display_alias: str,
    new_value: DecimalValue,
    rationale: str,
    author: str,
    allowed_min: DecimalValue | None = None,
    allowed_max: DecimalValue | None = None,
) -> Challenger:
    """Creates one challenger varying exactly `varied_parameter_id`
    away from `champion_id`'s own value — every other parameter is
    copied verbatim from the champion, computed by this function, never
    supplied by the caller (the structural one-variable guarantee).

    Refuses (task brief "Nothing may exist without a hypothesis"):
    - if `hypothesis_id` is not already registered (`research.hypotheses`)
    - if `varied_parameter_id` is not one of the champion's own parameters
    - if `new_value` equals the champion's current value (not a variation)
    - if `allowed_min`/`allowed_max` are supplied and `new_value` falls
      outside them (mirrors `registry.ensure_parameter`'s own optional
      range fields)
    """
    _require_nonempty(champion_id, field_name="champion_id")
    _require_nonempty(hypothesis_id, field_name="hypothesis_id")
    _require_nonempty(varied_parameter_id, field_name="varied_parameter_id")
    _require_nonempty(
        varied_parameter_display_alias, field_name="varied_parameter_display_alias"
    )
    _require_nonempty(rationale, field_name="rationale")
    _require_nonempty(author, field_name="author")

    if latest_status(hypothesis_id) is None:
        raise ChallengerError(
            f"cannot create a challenger for unregistered hypothesis_id "
            f"{hypothesis_id!r} — register it first (DOC-15 §4.3, "
            "research.hypotheses.register_hypothesis); nothing may exist "
            "without a hypothesis"
        )

    champion: Champion = get_champion(champion_id)
    if varied_parameter_id not in champion.parameter_values:
        raise ChallengerError(
            f"varied_parameter_id {varied_parameter_id!r} is not one of champion "
            f"{champion_id!r}'s own parameters ({sorted(champion.parameter_values)})"
        )
    base_value = champion.parameter_values[varied_parameter_id]
    if base_value.to_decimal() == new_value.to_decimal():
        raise ChallengerError(
            f"new_value {new_value.to_decimal()} equals the champion's current value "
            f"for {varied_parameter_id!r} — a challenger must vary its one parameter, "
            "not restate it"
        )
    if allowed_min is not None and new_value.to_decimal() < allowed_min.to_decimal():
        raise ChallengerError(
            f"new_value {new_value.to_decimal()} is below allowed_min "
            f"{allowed_min.to_decimal()} for {varied_parameter_id!r}"
        )
    if allowed_max is not None and new_value.to_decimal() > allowed_max.to_decimal():
        raise ChallengerError(
            f"new_value {new_value.to_decimal()} is above allowed_max "
            f"{allowed_max.to_decimal()} for {varied_parameter_id!r}"
        )

    parameter_values = dict(champion.parameter_values)
    parameter_values[varied_parameter_id] = new_value
    # Defense in depth: prove the computed set really does vary exactly
    # one parameter relative to the champion, using the independent
    # checker above, before this challenger is ever persisted.
    validate_single_variable_diff(
        champion_values=champion.parameter_values, challenger_values=parameter_values
    )

    challenger = Challenger(
        challenger_id=new_id(),
        champion_id=champion_id,
        hypothesis_id=hypothesis_id,
        strategy_id=champion.strategy_id,
        strategy_version=champion.strategy_version,
        varied_parameter_id=varied_parameter_id,
        varied_parameter_display_alias=varied_parameter_display_alias,
        base_value=base_value,
        challenger_value=new_value,
        parameter_values=parameter_values,
        rationale=rationale,
        author=author,
        fingerprint=compute_challenger_fingerprint(
            champion_id=champion_id,
            varied_parameter_id=varied_parameter_id,
            challenger_value=new_value,
        ),
        created_at=datetime.now(UTC),
    )
    with session_scope() as session:
        session.add(
            ChallengerRow(
                challenger_id=challenger.challenger_id,
                champion_id=challenger.champion_id,
                hypothesis_id=challenger.hypothesis_id,
                strategy_id=challenger.strategy_id,
                strategy_version=challenger.strategy_version,
                varied_parameter_id=challenger.varied_parameter_id,
                varied_parameter_display_alias=challenger.varied_parameter_display_alias,
                base_value=str(challenger.base_value.to_decimal()),
                challenger_value=str(challenger.challenger_value.to_decimal()),
                parameter_values=_serialise_parameter_values(
                    challenger.parameter_values
                ),
                rationale=challenger.rationale,
                author=challenger.author,
                fingerprint=challenger.fingerprint,
                created_at=challenger.created_at,
            )
        )
    return challenger


def get_challenger(challenger_id: str) -> Challenger:
    with session_scope() as session:
        row = session.get(ChallengerRow, challenger_id)
        if row is None:
            raise LookupError(f"no challenger {challenger_id!r}")
        return _row_to_challenger(row)


def list_challengers_for_champion(champion_id: str) -> tuple[Challenger, ...]:
    """Every challenger ever proposed against this champion, oldest
    first — including rejected/abandoned ones (task brief: "never
    delete failed experiments... everything remains queryable")."""
    with session_scope() as session:
        rows = (
            session.execute(
                select(ChallengerRow)
                .where(ChallengerRow.champion_id == champion_id)
                .order_by(
                    ChallengerRow.created_at.asc(), ChallengerRow.challenger_id.asc()
                )
            )
            .scalars()
            .all()
        )
        return tuple(_row_to_challenger(row) for row in rows)


def _row_to_challenger(row: ChallengerRow) -> Challenger:
    return Challenger(
        challenger_id=row.challenger_id,
        champion_id=row.champion_id,
        hypothesis_id=row.hypothesis_id,
        strategy_id=row.strategy_id,
        strategy_version=row.strategy_version,
        varied_parameter_id=row.varied_parameter_id,
        varied_parameter_display_alias=row.varied_parameter_display_alias,
        base_value=DecimalValue.from_str(row.base_value),
        challenger_value=DecimalValue.from_str(row.challenger_value),
        parameter_values=_deserialise_parameter_values(row.parameter_values),
        rationale=row.rationale,
        author=row.author,
        fingerprint=row.fingerprint,
        created_at=row.created_at,
    )

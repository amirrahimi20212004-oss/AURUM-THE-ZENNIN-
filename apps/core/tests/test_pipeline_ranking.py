"""Opportunity Ranking Engine tests (Milestone 5): One Best Opportunity
Policy — single candidate, multiple candidates, same-direction and
opposite-direction conflicts, duplicate suppression, leg supersession,
stale expiry, deterministic tie-breaking, and No Trade. Pure function —
no database required.
"""

from datetime import UTC, datetime, timedelta
from decimal import Decimal

from aurum_contracts import DecimalValue

from aurum_core.pipeline.candidates import EvaluatedSetupCandidate
from aurum_core.pipeline.ranking import RankingCandidateInput, rank_opportunities
from aurum_core.strategies.framework import SetupCandidate

_EVAL_TIME = datetime(2026, 1, 5, 12, 0, tzinfo=UTC)


def _candidate(
    *,
    strategy_id: str = "strat-a",
    direction: str = "long",
    entry: str = "1900",
    stop: str = "1895",
    target: str = "1910",
    trigger_candle_id: str = "c-trigger",
    source_candle_ids: tuple[str, ...] = ("c-a", "c-b"),
    entry_valid_until: datetime = _EVAL_TIME + timedelta(minutes=5),
    evaluation_time: datetime = _EVAL_TIME,
) -> SetupCandidate:
    if direction == "short":
        stop, target = (
            target,
            stop,
        )  # swap so target < entry < stop (a valid short geometry)
    return SetupCandidate(
        strategy_id=strategy_id,
        strategy_version="v1",
        direction=direction,  # type: ignore[arg-type]
        entry_type="stop",
        entry_price=DecimalValue.from_decimal(Decimal(entry), scale=4),
        stop_price=DecimalValue.from_decimal(Decimal(stop), scale=4),
        target_price=DecimalValue.from_decimal(Decimal(target), scale=4),
        entry_valid_until=entry_valid_until,
        trigger_candle_id=trigger_candle_id,
        source_candle_ids=source_candle_ids,
        rule_trace=("R-01",),
        parameters_used=(),
        regime_record_ref=None,
        feature_vector_ref=None,
        evaluation_time=evaluation_time,
    )


def _input(
    candidate: SetupCandidate,
    *,
    correlation_id: str = "corr",
    validation_status: str = "validated",
    health_state: str = "healthy",
    news_in_blackout: bool = False,
    historical_similarity_score: Decimal | None = None,
) -> RankingCandidateInput:
    return RankingCandidateInput(
        evaluated=EvaluatedSetupCandidate(raw=candidate, correlation_id=correlation_id),
        validation_status=validation_status,
        health_state=health_state,
        news_in_blackout=news_in_blackout,
        historical_similarity_score=historical_similarity_score,
    )


def test_single_candidate_is_published() -> None:
    result = rank_opportunities(
        candidates=[_input(_candidate())], evaluation_time=_EVAL_TIME
    )
    assert result.winner is not None
    assert result.winner.status == "published"
    assert result.winner.rank == 1
    assert result.no_trade_reason_codes == ()


def test_no_candidates_is_no_trade() -> None:
    result = rank_opportunities(candidates=[], evaluation_time=_EVAL_TIME)
    assert result.winner is None
    assert result.no_trade_reason_codes == ("NO_SURVIVING_CANDIDATES",)


def test_higher_reward_risk_wins_among_two_candidates() -> None:
    weak = _candidate(
        strategy_id="strat-weak", target="1905", source_candle_ids=("wa", "wb")
    )
    strong = _candidate(
        strategy_id="strat-strong", target="1920", source_candle_ids=("sa", "sb")
    )
    result = rank_opportunities(
        candidates=[_input(weak), _input(strong)], evaluation_time=_EVAL_TIME
    )
    assert result.winner is not None
    assert result.winner.strategy_id == "strat-strong"
    losers = [rc for rc in result.ranked_candidates if rc.strategy_id == "strat-weak"]
    assert losers[0].status == "superseded"
    assert losers[0].reason_codes == ("LOWER_RANKED",)


def test_higher_validation_status_wins_regardless_of_reward_risk() -> None:
    champion_weak = _candidate(
        strategy_id="champion", target="1905", source_candle_ids=("ca", "cb")
    )
    challenger_strong = _candidate(
        strategy_id="challenger", target="1950", source_candle_ids=("ha", "hb")
    )
    result = rank_opportunities(
        candidates=[
            _input(champion_weak, validation_status="champion"),
            _input(challenger_strong, validation_status="challenger"),
        ],
        evaluation_time=_EVAL_TIME,
    )
    assert result.winner is not None
    assert result.winner.strategy_id == "champion"


def test_same_direction_conflict_publishes_exactly_one() -> None:
    a = _candidate(
        strategy_id="strat-a", direction="long", source_candle_ids=("aa", "ab")
    )
    b = _candidate(
        strategy_id="strat-b",
        direction="long",
        target="1930",
        source_candle_ids=("ba", "bb"),
    )
    result = rank_opportunities(
        candidates=[_input(a), _input(b)], evaluation_time=_EVAL_TIME
    )
    published = [rc for rc in result.ranked_candidates if rc.status == "published"]
    assert len(published) == 1


def test_opposite_direction_conflict_publishes_exactly_one() -> None:
    long_candidate = _candidate(
        strategy_id="strat-long", direction="long", source_candle_ids=("la", "lb")
    )
    short_candidate = _candidate(
        strategy_id="strat-short",
        direction="short",
        entry="1900",
        source_candle_ids=("sa", "sb"),
    )
    result = rank_opportunities(
        candidates=[_input(long_candidate), _input(short_candidate)],
        evaluation_time=_EVAL_TIME,
    )
    published = [rc for rc in result.ranked_candidates if rc.status == "published"]
    assert len(published) == 1


def test_exact_duplicate_setup_is_suppressed() -> None:
    original = _candidate(strategy_id="strat-a")
    same_hash = _candidate(
        strategy_id="strat-a"
    )  # identical params -> identical setup_id
    result = rank_opportunities(
        candidates=[
            _input(original, correlation_id="c1"),
            _input(same_hash, correlation_id="c2"),
        ],
        evaluation_time=_EVAL_TIME,
    )
    statuses = {rc.status for rc in result.ranked_candidates}
    assert "suppressed_duplicate" in statuses
    assert len([rc for rc in result.ranked_candidates if rc.status == "published"]) == 1


def test_same_leg_key_supersession_keeps_only_the_best() -> None:
    weaker = _candidate(
        strategy_id="strat-a", target="1905", source_candle_ids=("leg-a", "leg-b")
    )
    stronger = _candidate(
        strategy_id="strat-a", target="1930", source_candle_ids=("leg-a", "leg-b")
    )
    result = rank_opportunities(
        candidates=[
            _input(weaker, correlation_id="c1"),
            _input(stronger, correlation_id="c2"),
        ],
        evaluation_time=_EVAL_TIME,
    )
    superseded = [rc for rc in result.ranked_candidates if rc.status == "superseded"]
    assert any(rc.reason_codes == ("SUPERSEDED_BY_LEG",) for rc in superseded)
    published = [rc for rc in result.ranked_candidates if rc.status == "published"]
    assert len(published) == 1


def test_stale_candidate_is_excluded_from_ranking() -> None:
    stale = _candidate(entry_valid_until=_EVAL_TIME + timedelta(minutes=1))
    ranking_time = _EVAL_TIME + timedelta(minutes=10)
    result = rank_opportunities(
        candidates=[_input(stale)], evaluation_time=ranking_time
    )
    assert result.winner is None
    stale_entries = [rc for rc in result.ranked_candidates if rc.status == "stale"]
    assert len(stale_entries) == 1
    assert stale_entries[0].reason_codes == ("EXPIRED_BEFORE_RANKING",)


def test_tie_break_is_deterministic_and_never_a_coin_flip() -> None:
    a = _candidate(strategy_id="strat-a", source_candle_ids=("aa", "ab"))
    b = _candidate(strategy_id="strat-b", source_candle_ids=("ba", "bb"))
    result_1 = rank_opportunities(
        candidates=[_input(a), _input(b)], evaluation_time=_EVAL_TIME
    )
    result_2 = rank_opportunities(
        candidates=[_input(b), _input(a)], evaluation_time=_EVAL_TIME
    )
    assert result_1.winner is not None and result_2.winner is not None
    assert result_1.winner.setup_id == result_2.winner.setup_id


def test_never_publishes_more_than_one_winner_across_many_candidates() -> None:
    candidates = [
        _input(
            _candidate(
                strategy_id=f"strat-{i}",
                target=str(1905 + i),
                source_candle_ids=(f"a{i}", f"b{i}"),
            )
        )
        for i in range(6)
    ]
    result = rank_opportunities(candidates=candidates, evaluation_time=_EVAL_TIME)
    published = [rc for rc in result.ranked_candidates if rc.status == "published"]
    assert len(published) == 1
    assert result.winner is not None

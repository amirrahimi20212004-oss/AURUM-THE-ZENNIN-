"""`research_runner.manifest` -- campaign registration/versioning (task
requirement 2). Requires a real Postgres with migrations applied.
"""

from datetime import UTC, datetime
from uuid import uuid4

import pytest

from aurum_core.research_runner import (
    get_campaign,
    get_campaign_definition,
    list_campaign_versions,
    list_campaigns,
    register_campaign,
)

_NOW = datetime(2026, 1, 5, 12, 0, tzinfo=UTC)


def _register(campaign_id: str, **overrides: object) -> str:
    defaults: dict[str, object] = {
        "campaign_id": campaign_id,
        "name": "Test Campaign",
        "purpose": "unit test",
        "inputs": {},
        "outputs": {},
        "assumptions": {},
        "required_datasets": {"window_days": 14},
        "generated_reports": {},
        "success_criteria": {},
        "created_by": "test-suite",
        "created_at": _NOW,
    }
    defaults.update(overrides)
    return register_campaign(**defaults)  # type: ignore[arg-type]


def test_register_campaign_creates_version_one() -> None:
    campaign_id = f"test-campaign-{uuid4().hex[:8]}"
    _register(campaign_id)
    campaign = get_campaign(campaign_id)
    assert campaign is not None
    assert campaign.campaign_id == campaign_id
    assert campaign.version == 1


def test_registering_again_creates_a_new_higher_version_not_an_update() -> None:
    campaign_id = f"test-campaign-{uuid4().hex[:8]}"
    def_id_1 = _register(campaign_id, name="v1")
    def_id_2 = _register(campaign_id, name="v2")

    assert def_id_1 != def_id_2
    latest = get_campaign(campaign_id)
    assert latest is not None
    assert latest.version == 2
    assert latest.name == "v2"

    old = get_campaign_definition(def_id_1)
    assert old is not None
    assert old.version == 1
    assert old.name == "v1"  # never mutated by the newer registration


def test_list_campaign_versions_returns_full_ascending_history() -> None:
    campaign_id = f"test-campaign-{uuid4().hex[:8]}"
    _register(campaign_id, name="v1")
    _register(campaign_id, name="v2")
    _register(campaign_id, name="v3")

    versions = list_campaign_versions(campaign_id)
    assert [v.version for v in versions] == [1, 2, 3]
    assert [v.name for v in versions] == ["v1", "v2", "v3"]


def test_get_campaign_returns_none_for_unregistered_campaign() -> None:
    assert get_campaign(f"never-registered-{uuid4().hex[:8]}") is None


def test_list_campaigns_includes_a_freshly_registered_campaign() -> None:
    campaign_id = f"test-campaign-{uuid4().hex[:8]}"
    _register(campaign_id)
    assert campaign_id in list_campaigns()


def test_register_campaign_rejects_empty_campaign_id() -> None:
    with pytest.raises(ValueError, match="campaign_id"):
        _register("")


def test_register_campaign_rejects_naive_created_at() -> None:
    with pytest.raises(ValueError):
        _register(
            f"test-campaign-{uuid4().hex[:8]}",
            created_at=datetime(2026, 1, 5, 12, 0),  # naive, no tzinfo
        )

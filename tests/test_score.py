import json
from dataclasses import replace

import pytest

from placement.generate import Task, generate_tasks
from placement.score import (
    AUTOMATE,
    DRAFT,
    GOVERNED_POLICY,
    HUMAN,
    VOLUME_ONLY_POLICY,
    Policy,
    load_policy,
    place,
    place_all,
    readiness,
    risk_score,
    task_scores,
    volume_score,
    wilson_upper,
)

BASE = Task("T99", "Example task", "Support", volume=500, minutes=5.0, severity=1,
            reversibility=95, impact=5, pilot_n=200, pilot_errors=2, true_error_rate=0.01)


def test_wilson_upper_is_cautious_for_small_trials():
    assert wilson_upper(0, 30) > wilson_upper(0, 200) > 0
    assert wilson_upper(10, 100) > 0.10
    assert wilson_upper(0, 0) == 1.0


def test_volume_score_scale():
    assert volume_score(1) == 0
    assert volume_score(5000) == 100
    assert volume_score(50000) == 100
    assert 0 < volume_score(70) < volume_score(700) < 100


def test_risk_grows_with_errors_and_severity():
    assert risk_score(replace(BASE, pilot_errors=20)) > risk_score(BASE)
    assert risk_score(replace(BASE, severity=5)) > risk_score(BASE)
    assert 0 <= risk_score(BASE) <= 100


def test_readiness_is_weighted_average():
    s = task_scores(BASE)
    only_volume = Policy("v", {"risk": 0, "volume": 1, "reversibility": 0, "impact": 0}, 70, 45)
    assert readiness(s, only_volume) == s.volume


def test_policies_load_and_validate():
    governed = load_policy(GOVERNED_POLICY)
    volume = load_policy(VOLUME_ONLY_POLICY)
    assert governed.keep_human_risk_min is not None
    assert volume.keep_human_risk_min is None


@pytest.mark.parametrize("change", [
    {"weights": {"risk": 1}},
    {"weights": {"risk": -1, "volume": 1, "reversibility": 1, "impact": 1}},
    {"draft_min": 90, "automate_min": 50},
])
def test_bad_policy_rejected(tmp_path, change):
    raw = json.loads(GOVERNED_POLICY.read_text(encoding="utf-8")) | change
    path = tmp_path / "p.json"
    path.write_text(json.dumps(raw), encoding="utf-8")
    with pytest.raises(ValueError):
        load_policy(path)


def test_easy_internal_task_is_automated():
    p = place(BASE, load_policy())
    assert p.placement == AUTOMATE and p.guardrail is None
    assert "clears the bar" in p.reasons[0]


def test_risky_task_kept_human_with_trial_in_reason():
    p = place(replace(BASE, severity=5, pilot_errors=40), load_policy())
    assert p.placement == HUMAN and p.guardrail == "too risky"
    assert "40 of 200" in p.reasons[0]


def test_hard_to_undo_customer_facing_kept_human():
    p = place(replace(BASE, reversibility=10, impact=80, pilot_errors=0, severity=2), load_policy())
    assert p.placement == HUMAN and p.guardrail == "hard to undo, customer feels it"


def test_customer_visible_work_capped_at_draft():
    p = place(replace(BASE, impact=55, volume=4000, pilot_errors=0), load_policy())
    assert p.placement == DRAFT and p.guardrail == "customer sees it"


def test_slow_to_undo_capped_at_draft():
    p = place(replace(BASE, reversibility=40, volume=4000, pilot_errors=0), load_policy())
    assert p.placement == DRAFT and p.guardrail == "slow to undo"


def test_every_placement_has_reasons_in_plain_words():
    for p in place_all(generate_tasks(), load_policy()):
        assert 1 <= len(p.reasons) <= 4
        assert all(r.endswith(".") for r in p.reasons)


def test_guardrails_keep_severe_irreversible_work_with_people():
    """No task where one mistake does serious harm and can't easily be undone is automated."""
    for p in place_all(generate_tasks(), load_policy()):
        if p.task.severity >= 4 and p.task.reversibility < 50:
            assert p.placement == HUMAN, p.task.name


def test_volume_only_automates_some_serious_work():
    placed = place_all(generate_tasks(), load_policy(VOLUME_ONLY_POLICY))
    assert any(p.placement == AUTOMATE and p.task.severity >= 4 for p in placed)

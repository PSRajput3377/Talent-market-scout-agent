import pytest
from app.services.confidence import individual_skill_confidence, resolve_skill_confidence
from app.schemas.skills import SkillFrequency
from types import SimpleNamespace
from app.services.recommendation_grounding import controlled_prose

@pytest.mark.parametrize("count,total,overall,expected", [
    (15,75,"High","High"), (15,76,"High","Medium"),
    (14,50,"High","Medium"), (5,50,"Medium","Medium"),
    (5,51,"Medium","Low"), (4,20,"High","Low"),
    (20,20,"Low","Low"), (20,20,"Medium","Medium"),
    (1,1,"High","Low"), (0,0,"Low","Low"),
])
def test_thresholds(count,total,overall,expected):
    result = individual_skill_confidence(count,total,overall)
    assert result.level == expected
    assert result.evidence_count == count


def test_duplicate_support_does_not_inflate_confidence():
    skill = SkillFrequency(skill="SQL", posting_count=5, percentage=25,
                           evidence_posting_ids=["job_1"]*5)
    result = resolve_skill_confidence(skill, SimpleNamespace(analyzed_postings=20, confidence="High"))
    assert result.level == "Low"
    assert result.evidence_count == 1


def test_named_skill_action():
    action, rationale = controlled_prose("Skills", ["skills.1"],
        {"skills.1": {"skill": "Python 3", "posting_count": 5}})
    assert "Python 3" in action
    assert "mandatory" in rationale


def test_invalid_count():
    with pytest.raises(ValueError):
        individual_skill_confidence(6,5,"High")

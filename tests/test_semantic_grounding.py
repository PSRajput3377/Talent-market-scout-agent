import pytest
from app.schemas.recommendations import Recommendation, RecommendationAnalysis, EvidenceReference
from app.services.recommendation_engine import validate_recommendation_evidence, GroundingError

REGISTRY = {"demand.sample": {"value": 33, "confidence": "Medium"},
            "salary.provisional": {"confidence": "Low"},
            "skills.1": {"skill": "SQL", "posting_count": 3, "confidence": "Low"},
            "skills.coverage": {"confidence": "High"}}

def analysis(category, key):
    return RecommendationAnalysis(executive_summary="Unsupported market conclusions.", recommendations=[Recommendation(category=category, priority="High", action="Offer premium pay and require invented skills.", rationale="Talent is plentiful and hiring will be easy.", confidence="High", evidence=[EvidenceReference(evidence_id=key, observation="Invented evidence")])])

@pytest.mark.parametrize("category,key", [("Sourcing", "demand.sample"), ("Hiring Strategy", "demand.sample"), ("Compensation", "salary.provisional"), ("Skills", "skills.1")])
def test_untrusted_prose_replaced(category, key):
    result = validate_recommendation_evidence(analysis(category, key), REGISTRY)
    rec = result.recommendations[0]
    assert "premium" not in rec.action
    assert "plentiful" not in rec.rationale
    assert rec.confidence == REGISTRY[key]["confidence"]

@pytest.mark.parametrize("category,key", [("Compensation", "demand.sample"), ("Skills", "skills.coverage"), ("Sourcing", "salary.provisional")])
def test_category_mismatch(category, key):
    with pytest.raises(GroundingError) as exc:
        validate_recommendation_evidence(analysis(category, key), REGISTRY)
    assert exc.value.reasons == ["Category-incompatible evidence"]

import pytest

from app.schemas.recommendations import (
    EvidenceReference,
    Recommendation,
    RecommendationAnalysis,
)

from app.services.recommendation_engine import (
    validate_recommendation_evidence,
)


def make_recommendation(
    evidence_id: str,
) -> Recommendation:

    return Recommendation(
        category="Compensation",
        priority="High",
        action=(
            "Collect additional salary benchmarks."
        ),
        rationale=(
            "Available salary disclosure is limited."
        ),
        evidence=[
            EvidenceReference(
                evidence_id=evidence_id,
                observation=(
                    "Only three salaries were disclosed."
                ),
            )
        ],
        confidence="High",
    )


def make_analysis(
    recommendations: list[Recommendation],
) -> RecommendationAnalysis:

    return RecommendationAnalysis(
        executive_summary=(
            "The collected market evidence "
            "contains limited salary information."
        ),
        recommendations=recommendations,
    )


def test_valid_evidence_reference():

    registry = {
        "salary.disclosure": {
            "disclosed_count": 3,
        }
    }

    analysis = make_analysis([
        make_recommendation(
            "salary.disclosure"
        )
    ])

    result = validate_recommendation_evidence(
        analysis,
        registry,
    )

    assert len(result.recommendations) == 1


def test_unknown_evidence_rejected():

    registry = {
        "salary.disclosure": {
            "disclosed_count": 3,
        }
    }

    analysis = make_analysis([
        make_recommendation(
            "salary.disclosure"
        ),

        make_recommendation(
            "salary.fake"
        ),
    ])

    result = validate_recommendation_evidence(
        analysis,
        registry,
    )

    assert len(result.recommendations) == 1

    assert len(result.caveats) == 1


def test_all_invalid_evidence():

    analysis = make_analysis([
        make_recommendation(
            "unknown.evidence"
        )
    ])

    with pytest.raises(ValueError):

        validate_recommendation_evidence(
            analysis,
            {},
        )


def test_recommendation_requires_evidence():

    with pytest.raises(ValueError):

        Recommendation(
            category="Skills",
            priority="High",
            action="Prioritize relevant skills.",
            rationale="Review the collected evidence.",
            evidence=[],
            confidence="Medium",
        )

import json

from types import SimpleNamespace
from unittest.mock import patch

import pytest

from app.schemas.recommendations import (
    EvidenceReference,
    Recommendation,
    RecommendationAnalysis,
)

from app.services.recommendation_engine import (
    validate_recommendation_evidence,
    generate_recommendations,
)

from app.services.recommendation_grounding import (
    build_grounded_summary,
    build_fallback_recommendations,
    contains_numerical_claim,
)


def make_registry():

    return {
        "demand.sample": {
            "value": 59,
            "confidence": "High",
        },

        "demand.matching_jobs": {
            "value": 216,
            "confidence": "High",
        },

        "demand.employers": {
            "value": 53,
            "confidence": "High",
        },

        "salary.disclosure": {
            "disclosed_count": 6,
            "sample_size": 59,
            "confidence": "Low",
        },

        "skills.1": {
            "skill": "SQL",
            "posting_count": 6,
            "confidence": "Medium",
        },
    }


def make_recommendation(
    evidence_ids=None,
    action="Collect additional salary benchmarks.",
    rationale="Salary evidence requires validation.",
    confidence="High",
):

    if evidence_ids is None:

        evidence_ids = [
            "salary.disclosure"
        ]

    return Recommendation(
        category="Compensation",
        priority="High",
        action=action,
        rationale=rationale,
        confidence=confidence,
        evidence=[
            EvidenceReference(
                evidence_id=evidence_id,
                observation="Unverified observation.",
            )
            for evidence_id in evidence_ids
        ],
    )


def make_analysis(recommendations):

    return RecommendationAnalysis(
        executive_summary=(
            "The market contains fabricated statistics."
        ),
        recommendations=recommendations,
    )


def test_grounded_summary_uses_verified_counts():

    summary = build_grounded_summary(
        make_registry()
    )

    assert "59 unique job postings" in summary

    assert "216 matching advertisements" in summary

    assert "53 identified employers" in summary

    assert "6 of 59 postings" in summary


def test_ai_summary_is_replaced():

    result = validate_recommendation_evidence(
        make_analysis([
            make_recommendation()
        ]),
        make_registry(),
    )

    assert "fabricated" not in result.executive_summary

    assert "59 unique job postings" in (
        result.executive_summary
    )


def test_confidence_is_capped():

    result = validate_recommendation_evidence(
        make_analysis([
            make_recommendation(
                confidence="High"
            )
        ]),
        make_registry(),
    )

    assert (
        result.recommendations[0].confidence
        == "Low"
    )


def test_duplicate_references_are_removed():

    result = validate_recommendation_evidence(
        make_analysis([
            make_recommendation(
                evidence_ids=[
                    "salary.disclosure",
                    "salary.disclosure",
                ]
            )
        ]),
        make_registry(),
    )

    assert len(
        result.recommendations[0].evidence
    ) == 1


def test_observation_is_reconstructed():

    registry = make_registry()

    result = validate_recommendation_evidence(
        make_analysis([
            make_recommendation()
        ]),
        registry,
    )

    observation = (
        result.recommendations[0]
        .evidence[0]
        .observation
    )

    assert json.loads(observation) == (
        registry["salary.disclosure"]
    )


def test_unknown_evidence_is_rejected():

    result = validate_recommendation_evidence(
        make_analysis([
            make_recommendation(),

            make_recommendation(
                evidence_ids=[
                    "unknown.evidence"
                ]
            ),
        ]),
        make_registry(),
    )

    assert result.rejected_count == 1

    assert len(result.recommendations) == 1


def test_empty_evidence_is_rejected_defensively():

    invalid = make_recommendation().model_copy(
        update={"evidence": []}
    )

    result = validate_recommendation_evidence(
        make_analysis([
            make_recommendation(),
            invalid,
        ]),
        make_registry(),
    )

    assert result.rejected_count == 1

    assert len(result.recommendations) == 1


def test_numerical_rationale_is_rejected():

    result = validate_recommendation_evidence(
        make_analysis([
            make_recommendation(),

            make_recommendation(
                rationale=(
                    "The market contains "
                    "5000 available candidates."
                )
            ),
        ]),
        make_registry(),
    )

    assert result.rejected_count == 1

    assert len(result.recommendations) == 1


def test_numerical_action_is_rejected():

    result = validate_recommendation_evidence(
        make_analysis([
            make_recommendation(),

            make_recommendation(
                action=(
                    "Offer candidates a salary "
                    "of 2500000 INR."
                )
            ),
        ]),
        make_registry(),
    )

    assert result.rejected_count == 1


def test_spelled_out_numbers_are_detected():

    assert contains_numerical_claim(
        "Fifty candidates are available."
    )


def test_non_numerical_text_is_accepted():

    assert not contains_numerical_claim(
        "Validate salary expectations."
    )


def test_all_invalid_recommendations_raise():

    with pytest.raises(ValueError):

        validate_recommendation_evidence(
            make_analysis([
                make_recommendation(
                    evidence_ids=[
                        "unknown.evidence"
                    ]
                )
            ]),
            make_registry(),
        )


def test_fallback_contains_verified_evidence():

    registry = make_registry()

    result = build_fallback_recommendations(
        registry,
        reason="Simulated API failure.",
    )

    assert (
        result.generation_method
        == "deterministic_fallback"
    )

    assert len(result.recommendations) == 3

    for recommendation in result.recommendations:

        for reference in recommendation.evidence:

            assert reference.evidence_id in registry

            assert json.loads(
                reference.observation
            ) == registry[reference.evidence_id]


def test_fallback_without_skills():

    registry = make_registry()

    registry.pop("skills.1")

    result = build_fallback_recommendations(
        registry,
        reason="Simulated API failure.",
    )

    assert len(result.recommendations) == 2


def test_llm_failure_activates_fallback():

    intelligence = SimpleNamespace(
        status="complete",
        limitations=[],
    )

    with patch(
        "app.services.recommendation_engine."
        "build_evidence_registry",
        return_value=make_registry(),
    ):

        with patch(
            "app.services.recommendation_engine.get_llm",
            side_effect=RuntimeError(
                "Simulated Gemini failure"
            ),
        ):

            result = generate_recommendations(
                role="Data Analyst",
                location="Bangalore",
                intelligence=intelligence,
            )

    assert (
        result.generation_method
        == "deterministic_fallback"
    )

    assert "RuntimeError" in result.fallback_reason


def test_invalid_llm_output_activates_fallback():

    intelligence = SimpleNamespace(
        status="complete",
        limitations=[],
    )

    with patch(
        "app.services.recommendation_engine."
        "build_evidence_registry",
        return_value=make_registry(),
    ):

        with patch(
            "app.services.recommendation_engine.get_llm"
        ) as mock_llm:

            (
                mock_llm.return_value
                .with_structured_output.return_value
                .invoke.return_value
            ) = None

            result = generate_recommendations(
                role="Data Analyst",
                location="Bangalore",
                intelligence=intelligence,
            )

    assert (
        result.generation_method
        == "deterministic_fallback"
    )

    assert "ValueError" in result.fallback_reason

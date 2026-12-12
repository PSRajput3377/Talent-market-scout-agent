import json

from types import SimpleNamespace

from app.graph.workflow import build_graph

from app.graph.intelligence_edges import (
    route_after_intelligence,
)

from app.services.outlook_engine import (
    assess_hiring_outlook,
)

from app.services.recommendation_engine import (
    validate_recommendation_evidence,
)

from app.schemas.recommendations import (
    EvidenceReference,
    Recommendation,
    RecommendationAnalysis,
)


def make_intelligence(sample_size=59):

    return SimpleNamespace(
        market=SimpleNamespace(
            demand=SimpleNamespace(
                sample_size=sample_size,

                unique_employers=min(
                    20,
                    sample_size,
                ),

                total_matching_jobs=216,

                known_employer_postings=sample_size,

                search_window_days=30,

                confidence=SimpleNamespace(
                    level=(
                        "High"
                        if sample_size >= 50
                        else "Low"
                    )
                ),
            ),

            salary=SimpleNamespace(
                confidence=SimpleNamespace(
                    level="Low"
                )
            ),
        )
    )


def test_outlook_is_directional():

    result = assess_hiring_outlook(
        make_intelligence()
    )

    assert result.classification == "Competitive"

    assert result.confidence == "Low"

    assert result.assessment_type == "directional"


def test_outlook_does_not_invent_supply():

    result = assess_hiring_outlook(
        make_intelligence()
    )

    assert result.candidate_supply_available is False


def test_sparse_evidence_outlook():

    result = assess_hiring_outlook(
        make_intelligence(sample_size=5)
    )

    assert "insufficient" in result.rationale.lower()

    assert result.confidence == "Low"


def test_missing_intelligence_route():

    assert route_after_intelligence(
        {}
    ) == "end"


def test_available_intelligence_route():

    state = {
        "combined_intelligence": object()
    }

    assert route_after_intelligence(
        state
    ) == "generate_market_brief"


def test_graph_contains_report_node():

    graph = build_graph()

    assert (
        "generate_market_brief"
        in graph.get_graph().nodes
    )


def test_evidence_observation_replaced():

    registry = {
        "salary.disclosure": {
            "disclosed_count": 6
        }
    }

    analysis = RecommendationAnalysis(
        executive_summary=(
            "Salary evidence is limited "
            "in the collected sample."
        ),

        recommendations=[
            Recommendation(
                category="Compensation",

                priority="High",

                action=(
                    "Collect additional salary data."
                ),

                rationale=(
                    "Salary evidence is limited."
                ),

                confidence="High",

                evidence=[
                    EvidenceReference(
                        evidence_id="salary.disclosure",

                        observation=(
                            "Fifty salaries disclosed."
                        ),
                    )
                ],
            )
        ],
    )

    result = validate_recommendation_evidence(
        analysis,
        registry,
    )

    observation = (
        result.recommendations[0]
        .evidence[0]
        .observation
    )

    assert json.loads(observation) == {
        "disclosed_count": 6
    }
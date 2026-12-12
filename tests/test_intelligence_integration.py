from types import SimpleNamespace

from app.graph.intelligence_edges import (
    route_after_evidence,
    route_after_market_analysis,
)

from app.graph.intelligence_nodes import (
    finalize_intelligence,
)

from app.graph.research_nodes import (
    finalize_evidence,
)

from app.graph.workflow import build_graph


def test_missing_search_result():

    assert route_after_evidence({}) == "end"


def test_failed_search_result():

    state = {
        "search_result": SimpleNamespace(
            status="failed"
        )
    }

    assert route_after_evidence(state) == "end"


def test_successful_search_result():

    state = {
        "search_result": SimpleNamespace(
            status="success"
        )
    }

    assert route_after_evidence(state) == (
        "analyze_market_evidence"
    )


def test_partial_search_result():

    state = {
        "search_result": SimpleNamespace(
            status="partial"
        )
    }

    assert route_after_evidence(state) == (
        "analyze_market_evidence"
    )


def test_empty_successful_search():

    state = {
        "search_result": SimpleNamespace(
            status="success",
            unique_jobs_retrieved=0,
        )
    }

    assert route_after_evidence(state) == (
        "analyze_market_evidence"
    )


def test_market_analysis_failure_route():

    state = {
        "market_intelligence": None
    }

    assert route_after_market_analysis(
        state
    ) == "finalize_intelligence"


def test_market_analysis_success_route():

    state = {
        "market_intelligence": object()
    }

    assert route_after_market_analysis(
        state
    ) == "analyze_skill_evidence"


def test_finalize_failed_intelligence():

    result = finalize_intelligence({
        "market_intelligence": None,
        "skills_analysis": None,
    })

    assert result["status"] == (
        "intelligence_failed"
    )

    assert result["combined_intelligence"] is None


def test_failed_research_classification():

    state = {
        "search_result": SimpleNamespace(
            status="failed"
        ),
        "run_notes": [],
    }

    result = finalize_evidence(state)

    assert result["status"] == "research_failed"

    assert result["evidence_sufficient"] is False


def test_graph_contains_intelligence_nodes():

    graph = build_graph()

    nodes = graph.get_graph().nodes

    assert "analyze_market_evidence" in nodes

    assert "analyze_skill_evidence" in nodes

    assert "finalize_intelligence" in nodes
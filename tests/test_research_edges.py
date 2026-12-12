from app.graph.research_edges import (
    route_after_planning,
    route_after_search,
    route_after_evaluation,
)


def test_sufficient_evidence():

    state = {
        "evidence_sufficient": True,
        "broadening_count": 0,
    }

    assert (
        route_after_evaluation(state)
        == "finalize_evidence"
    )


def test_insufficient_evidence():

    state = {
        "evidence_sufficient": False,
        "broadening_count": 0,
    }

    assert (
        route_after_evaluation(state)
        == "broaden_search"
    )


def test_broadening_exhausted():

    state = {
        "evidence_sufficient": False,
        "broadening_count": 2,
    }

    assert (
        route_after_evaluation(state)
        == "finalize_evidence"
    )


def test_planning_failure():

    assert (
        route_after_planning({
            "status": "planning_failed"
        })
        == "finalize_evidence"
    )


def test_search_failure():

    assert (
        route_after_search({
            "status": "search_failed"
        })
        == "finalize_evidence"
    )
from unittest.mock import patch

import pytest

from app.graph.research_nodes import (
    select_best_result,
    execute_search,
    finalize_evidence,
)

from app.schemas.search_result import SearchResult

from app.schemas.search_plan import SearchPlan

from app.schemas.job_posting import JobPosting

from app.services.tool_calling import (
    ToolCallDecision,
)


@pytest.fixture(autouse=True)
def mock_model_tool_call():

    def prepare(plan):

        return ToolCallDecision(
            arguments=plan.tool_arguments(),
            method="model_bound",
        )

    with patch(
        "app.graph.research_nodes.prepare_tool_call",
        side_effect=prepare,
    ) as mocked:

        yield mocked


def make_result(
    count=10,
    status="success",
    days=30,
):

    jobs = [
        JobPosting(
            job_id=str(index),
            title="Data Analyst",
            company=f"Employer {index}",
            location="Bangalore",
            currency="INR",
            description="SQL and Python required.",
        )
        for index in range(count)
    ]

    return SearchResult(
        query="Data Analyst",
        location="Bangalore",
        country="in",
        currency="INR",
        max_days_old=days,
        retrieved_at="2026-01-01T00:00:00Z",
        total_matching_jobs=(
            None if status == "failed" else 100
        ),
        raw_jobs_retrieved=count,
        unique_jobs_retrieved=count,
        jobs=jobs,
        status=status,
    )


def make_plan():

    return SearchPlan(
        query="Data Analyst",
        location="Bangalore",
        country="in",
        currency="INR",
    )


def test_first_result_is_retained():

    current = make_result(20)

    assert select_best_result(
        None,
        current,
    ) is current


def test_larger_sample_is_preferred():

    previous = make_result(10)

    current = make_result(30)

    assert select_best_result(
        previous,
        current,
    ) is current


def test_smaller_sample_does_not_replace_previous():

    previous = make_result(30)

    current = make_result(10)

    assert select_best_result(
        previous,
        current,
    ) is previous


def test_success_preferred_over_equal_partial():

    previous = make_result(
        30,
        "success",
    )

    current = make_result(
        30,
        "partial",
    )

    assert select_best_result(
        previous,
        current,
    ) is previous


def test_success_replaces_equal_partial():

    previous = make_result(
        30,
        "partial",
    )

    current = make_result(
        30,
        "success",
    )

    assert select_best_result(
        previous,
        current,
    ) is current


def test_failed_result_does_not_replace_evidence():

    previous = make_result(20)

    current = make_result(
        0,
        "failed",
    )

    assert select_best_result(
        previous,
        current,
    ) is previous


def test_success_replaces_failed_result():

    previous = make_result(
        0,
        "failed",
    )

    current = make_result(20)

    assert select_best_result(
        previous,
        current,
    ) is current


def test_equivalent_result_preserves_previous():

    previous = make_result(
        20,
        days=30,
    )

    current = make_result(
        20,
        days=60,
    )

    assert select_best_result(
        previous,
        current,
    ) is previous


def test_unexpected_search_failure_is_recorded():

    state = {
        "user_request": "Data Analyst, Bangalore",
        "search_plan": make_plan(),
        "search_history": [],
    }

    with patch(
        "app.graph.research_nodes.search_jobs"
    ) as mock_search_tool:

        mock_search_tool.name = "search_jobs"

        mock_search_tool.invoke.side_effect = (
            RuntimeError("Simulated failure")
        )

        update = execute_search(state)

        mock_search_tool.invoke.assert_called_once_with(
            state["search_plan"].tool_arguments()
        )

    assert update["status"] == "search_failed"

    assert len(update["search_history"]) == 1

    attempt = update["search_history"][0]

    assert attempt["status"] == "failed"

    assert attempt["api_requests"] is None

    assert attempt["total_matching_jobs"] is None

    assert attempt["tool_call_method"] == "model_bound"

    assert "RuntimeError" in update["errors"][0]


def test_failed_search_preserves_existing_state():

    previous = make_result(20)

    state = {
        "user_request": "Data Analyst, Bangalore",
        "search_plan": make_plan(),
        "search_result": previous,
        "search_history": [],
    }

    with patch(
        "app.graph.research_nodes.search_jobs"
    ) as mock_search_tool:

        mock_search_tool.name = "search_jobs"

        mock_search_tool.invoke.side_effect = (
            RuntimeError("Simulated failure")
        )

        update = execute_search(state)

        mock_search_tool.invoke.assert_called_once_with(
            state["search_plan"].tool_arguments()
        )

    merged_state = {
        **state,
        **update,
    }

    assert merged_state["search_result"] is previous

    final = finalize_evidence(merged_state)

    assert final["status"] == "evidence_ready"

    assert final["evidence_sufficient"] is False

    assert any(
        "search attempt failed" in note
        for note in final["run_notes"]
    )


def test_failed_api_is_not_zero_market_demand():

    state = {
        "user_request": "Data Analyst, Bangalore",
        "search_plan": make_plan(),
        "search_result": make_result(
            0,
            "failed",
        ),
    }

    final = finalize_evidence(state)

    assert final["status"] == "research_failed"

    assert final["evidence_sufficient"] is False


def test_successful_empty_search_is_insufficient():

    state = {
        "user_request": "Data Analyst, Bangalore",
        "search_plan": make_plan(),
        "search_result": make_result(0),
    }

    final = finalize_evidence(state)

    assert final["status"] == "insufficient_evidence"

    assert final["evidence_sufficient"] is False


def test_partial_empty_search_has_explicit_warning():

    state = {
        "user_request": "Data Analyst, Bangalore",
        "search_plan": make_plan(),
        "search_result": make_result(
            0,
            "partial",
        ),
    }

    final = finalize_evidence(state)

    assert final["status"] == "insufficient_evidence"

    assert any(
        "incomplete API response" in note
        for note in final["run_notes"]
    )


def test_successful_model_tool_call_is_recorded():

    plan = make_plan()

    state = {
        "user_request": "Data Analyst, Bangalore",
        "search_plan": plan,
        "search_history": [],
    }

    with patch(
        "app.graph.research_nodes.search_jobs"
    ) as mocked:

        mocked.name = "search_jobs"

        mocked.invoke.return_value = (
            make_result(30).model_dump(
                mode="json"
            )
        )

        update = execute_search(state)

        mocked.invoke.assert_called_once_with(
            plan.tool_arguments()
        )

    attempt = update["search_history"][0]

    assert update["status"] == "search_executed"

    assert attempt["tool_name"] == "search_jobs"

    assert attempt["tool_call_method"] == "model_bound"

    assert attempt["tool_arguments"] == (
        plan.tool_arguments()
    )

    assert attempt["tool_fallback_reason"] is None


def test_tool_fallback_is_recorded(
    mock_model_tool_call,
):

    plan = make_plan()

    mock_model_tool_call.side_effect = None

    mock_model_tool_call.return_value = (
        ToolCallDecision(
            arguments=plan.tool_arguments(),
            method="deterministic_fallback",
            fallback_reason="Simulated model failure.",
        )
    )

    state = {
        "user_request": "Data Analyst, Bangalore",
        "search_plan": plan,
        "search_history": [],
    }

    with patch(
        "app.graph.research_nodes.search_jobs"
    ) as mocked:

        mocked.name = "search_jobs"

        mocked.invoke.return_value = (
            make_result(30).model_dump(
                mode="json"
            )
        )

        update = execute_search(state)

        mocked.invoke.assert_called_once_with(
            plan.tool_arguments()
        )

    attempt = update["search_history"][0]

    assert update["status"] == "search_executed"

    assert attempt["tool_call_method"] == (
        "deterministic_fallback"
    )

    assert attempt["tool_fallback_reason"] == (
        "Simulated model failure."
    )

    assert "Simulated model failure." in (
        update["errors"]
    )
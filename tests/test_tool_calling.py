from types import SimpleNamespace

from unittest.mock import patch

import pytest

from app.schemas.search_plan import SearchPlan

from app.services.tool_calling import (
    validate_tool_call,
    prepare_tool_call,
)

from app.tools.job_search import search_jobs


def make_plan():

    return SearchPlan(
        query="Data Analyst",
        location="Bangalore",
        country="in",
        currency="INR",
    )


def make_response(
    arguments=None,
    name="search_jobs",
):

    if arguments is None:

        arguments = (
            make_plan().tool_arguments()
        )

    return SimpleNamespace(
        tool_calls=[
            {
                "name": name,
                "args": arguments,
                "id": "test_call_1",
                "type": "tool_call",
            }
        ],
        invalid_tool_calls=[],
    )


def test_valid_tool_call():

    plan = make_plan()

    result = validate_tool_call(
        make_response(),
        plan,
    )

    assert result == plan.tool_arguments()


def test_unexpected_tool_name():

    with pytest.raises(ValueError):

        validate_tool_call(
            make_response(
                name="unknown_tool"
            ),
            make_plan(),
        )


def test_missing_tool_call():

    response = SimpleNamespace(
        tool_calls=[],
        invalid_tool_calls=[],
    )

    with pytest.raises(ValueError):

        validate_tool_call(
            response,
            make_plan(),
        )


def test_multiple_tool_calls():

    response = make_response()

    response.tool_calls.append(
        response.tool_calls[0].copy()
    )

    with pytest.raises(ValueError):

        validate_tool_call(
            response,
            make_plan(),
        )


def test_malformed_tool_call():

    response = make_response()

    response.invalid_tool_calls = [
        {"error": "Malformed arguments"}
    ]

    with pytest.raises(ValueError):

        validate_tool_call(
            response,
            make_plan(),
        )


def test_location_change_rejected():

    arguments = (
        make_plan().tool_arguments()
    )

    arguments["location"] = "Mumbai"

    with pytest.raises(ValueError):

        validate_tool_call(
            make_response(arguments),
            make_plan(),
        )


def test_country_change_rejected():

    arguments = (
        make_plan().tool_arguments()
    )

    arguments["country"] = "us"

    with pytest.raises(ValueError):

        validate_tool_call(
            make_response(arguments),
            make_plan(),
        )


def test_query_change_rejected():

    arguments = (
        make_plan().tool_arguments()
    )

    arguments["query"] = "Software Engineer"

    with pytest.raises(ValueError):

        validate_tool_call(
            make_response(arguments),
            make_plan(),
        )


def test_pagination_change_rejected():

    arguments = (
        make_plan().tool_arguments()
    )

    arguments["max_pages"] = 10

    with pytest.raises(ValueError):

        validate_tool_call(
            make_response(arguments),
            make_plan(),
        )


def test_search_window_change_rejected():

    arguments = (
        make_plan().tool_arguments()
    )

    arguments["max_days_old"] = 90

    with pytest.raises(ValueError):

        validate_tool_call(
            make_response(arguments),
            make_plan(),
        )


def test_missing_argument_rejected():

    arguments = (
        make_plan().tool_arguments()
    )

    arguments.pop("country")

    with pytest.raises(ValueError):

        validate_tool_call(
            make_response(arguments),
            make_plan(),
        )


def test_extra_argument_rejected():

    arguments = (
        make_plan().tool_arguments()
    )

    arguments["app_key"] = "not-allowed"

    with pytest.raises(ValueError):

        validate_tool_call(
            make_response(arguments),
            make_plan(),
        )


def test_invalid_argument_type_rejected():

    arguments = (
        make_plan().tool_arguments()
    )

    arguments["max_pages"] = "3"

    with pytest.raises(ValueError):

        validate_tool_call(
            make_response(arguments),
            make_plan(),
        )


def test_model_is_bound_to_search_tool():

    plan = make_plan()

    with patch(
        "app.services.tool_calling.get_llm"
    ) as mock_llm:

        model = mock_llm.return_value

        bound_model = (
            model.bind_tools.return_value
        )

        bound_model.invoke.return_value = (
            make_response()
        )

        decision = prepare_tool_call(plan)

        model.bind_tools.assert_called_once_with(
            [search_jobs],
            tool_choice=search_jobs.name,
        )

        bound_model.invoke.assert_called_once()

    assert decision.method == "model_bound"

    assert decision.arguments == (
        plan.tool_arguments()
    )

    assert decision.fallback_reason is None


def test_model_failure_uses_approved_plan():

    plan = make_plan()

    with patch(
        "app.services.tool_calling.get_llm",
        side_effect=RuntimeError(
            "Simulated Gemini failure"
        ),
    ):

        decision = prepare_tool_call(plan)

    assert decision.method == (
        "deterministic_fallback"
    )

    assert decision.arguments == (
        plan.tool_arguments()
    )

    assert "RuntimeError" in (
        decision.fallback_reason
    )


def test_invalid_model_call_uses_approved_plan():

    plan = make_plan()

    arguments = plan.tool_arguments()

    arguments["max_pages"] = 10

    with patch(
        "app.services.tool_calling.get_llm"
    ) as mock_llm:

        bound_model = (
            mock_llm.return_value
            .bind_tools.return_value
        )

        bound_model.invoke.return_value = (
            make_response(arguments)
        )

        decision = prepare_tool_call(plan)

    assert decision.method == (
        "deterministic_fallback"
    )

    assert decision.arguments == (
        plan.tool_arguments()
    )


def test_broadened_plan_is_preserved():

    plan = make_plan().model_copy(
        update={
            "max_days_old": 60,
            "broadening_round": 1,
        }
    )

    response = make_response(
        plan.tool_arguments()
    )

    result = validate_tool_call(
        response,
        plan,
    )

    assert result["max_days_old"] == 60

    assert result == plan.tool_arguments()
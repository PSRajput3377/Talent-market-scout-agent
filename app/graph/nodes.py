from langgraph.types import interrupt

from app.graph.state import AgentState
from app.services.request_parser import (
    parse_hiring_request,
)


MAX_CLARIFICATIONS = 3


def validate_request(state: AgentState) -> dict:
    """Understand the request using structured LLM output."""

    history = state.get("clarification_answers", [])

    try:
        parsed = parse_hiring_request(
            user_request=state["user_request"],
            clarification_history=history,
        )

    except Exception as exc:
        return {
            "status": "validation_failed",
            "needs_clarification": True,
            "errors": [
                *state.get("errors", []),
                f"Request validation failed: "
                f"{type(exc).__name__}",
            ],
        }

    questions = parsed.clarification_questions

    return {
        "role": parsed.role,
        "location": parsed.location,
        "seniority": parsed.seniority,
        "work_mode": parsed.work_mode,
        "currency": parsed.currency,
        "needs_clarification": (
            parsed.needs_clarification
        ),
        "clarification_questions": questions,
        "pending_fields": [
            f"question_{i}"
            for i in range(len(questions))
        ],
        "clarification_count": state.get(
            "clarification_count", 0
        ),
        "clarification_answers": history,
        "status": "validated",
    }


def clarify_request(state: AgentState) -> dict:
    """Collect human clarification without calling the LLM."""

    answers = interrupt({
        "message": "Additional information required",
        "questions": state["clarification_questions"],
        "fields": state["pending_fields"],
    })

    if not isinstance(answers, dict):
        answers = {}

    history = list(
        state.get("clarification_answers", [])
    )

    for field, question in zip(
        state["pending_fields"],
        state["clarification_questions"],
    ):
        answer = answers.get(field, "")

        if not isinstance(answer, str):
            answer = ""

        history.append(
            f"Question: {question}\n"
            f"Answer: {answer.strip()}"
        )

    return {
        "clarification_answers": history,
        "clarification_count": (
            state.get("clarification_count", 0) + 1
        ),
        "status": "clarification_received",
    }


def finalize_request(state: AgentState) -> dict:
    """Mark the validated request as ready."""

    return {
        "status": "ready_for_search",
    }


def handle_unresolved_request(state: AgentState) -> dict:
    """Stop safely when validation cannot continue."""

    if state.get("status") == "validation_failed":
        return {
            "status": "validation_failed",
        }

    return {
        "status": "clarification_failed",
    }
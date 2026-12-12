from langgraph.types import interrupt

from app.graph.state import AgentState


AMBIGUOUS_ROLES = {
    "engineer",
    "developer",
    "manager",
    "analyst",
}

MAX_CLARIFICATIONS = 3


def get_clarification_requirements(
    role: str,
    location: str,
) -> tuple[list[str], list[str]]:
    """Identify missing or ambiguous fields."""

    questions = []
    pending_fields = []

    if not role or role.lower() in AMBIGUOUS_ROLES:
        questions.append(
            "Could you specify the exact job role?"
        )
        pending_fields.append("role")

    if not location:
        questions.append(
            "Which location should we search in?"
        )
        pending_fields.append("location")

    return questions, pending_fields


def validate_request(state: AgentState) -> dict:
    """Parse and validate the initial hiring request."""

    request = state["user_request"]

    parts = request.split(",", maxsplit=1)

    role = parts[0].strip()
    location = parts[1].strip() if len(parts) > 1 else ""

    questions, pending_fields = (
        get_clarification_requirements(role, location)
    )

    return {
        "role": role,
        "location": location,
        "needs_clarification": bool(questions),
        "clarification_questions": questions,
        "pending_fields": pending_fields,
        "clarification_count": 0,
        "clarification_answers": [],
        "status": "validated",
    }


def clarify_request(state: AgentState) -> dict:
    """Pause execution and collect human answers."""

    answers = interrupt({
        "message": "Additional information required",
        "questions": state["clarification_questions"],
        "fields": state["pending_fields"],
    })

    if not isinstance(answers, dict):
        answers = {}

    role = state.get("role", "")
    location = state.get("location", "")

    answer_history = list(
        state.get("clarification_answers", [])
    )

    for field in state["pending_fields"]:
        value = answers.get(field, "")

        if not isinstance(value, str):
            value = ""

        value = value.strip()

        answer_history.append(f"{field}: {value}")

        if value:
            if field == "role":
                role = value
            elif field == "location":
                location = value

    questions, pending_fields = (
        get_clarification_requirements(role, location)
    )

    return {
        "role": role,
        "location": location,
        "clarification_answers": answer_history,
        "clarification_questions": questions,
        "pending_fields": pending_fields,
        "needs_clarification": bool(questions),
        "clarification_count": (
            state.get("clarification_count", 0) + 1
        ),
        "status": "clarification_received",
    }


def finalize_request(state: AgentState) -> dict:
    """Finalize a sufficiently clear hiring request."""

    return {
        "status": "ready_for_search",
    }


def handle_unresolved_request(state: AgentState) -> dict:
    """Stop safely when clarification attempts are exhausted."""

    return {
        "status": "clarification_failed",
    }
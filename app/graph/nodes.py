from app.graph.state import AgentState


def validate_request(state: AgentState) -> dict:
    """Validate the initial hiring request."""

    request = state["user_request"]

    parts = request.split(",", maxsplit=1)

    role = parts[0].strip()
    location = parts[1].strip() if len(parts) > 1 else ""

    questions = []

    ambiguous_roles = {
        "engineer",
        "developer",
        "manager",
        "analyst",
    }

    if not role or role.lower() in ambiguous_roles:
        questions.append(
            "Could you specify the exact job role?"
        )

    if not location:
        questions.append(
            "Which location should we search in?"
        )

    return {
        "role": role,
        "location": location,
        "needs_clarification": bool(questions),
        "clarification_questions": questions,
        "status": "validated",
    }
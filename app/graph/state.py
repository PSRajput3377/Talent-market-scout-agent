from typing import TypedDict, NotRequired


class AgentState(TypedDict):
    # Original hiring request
    user_request: str

    # Parsed hiring requirements
    role: NotRequired[str | None]
    location: NotRequired[str | None]
    seniority: NotRequired[str | None]
    work_mode: NotRequired[str | None]
    currency: NotRequired[str | None]

    # Human-in-the-loop
    needs_clarification: NotRequired[bool]
    clarification_questions: NotRequired[list[str]]
    clarification_answers: NotRequired[list[str]]
    pending_fields: NotRequired[list[str]]

    # Execution tracking
    clarification_count: NotRequired[int]
    status: NotRequired[str]
    errors: NotRequired[list[str]]
import json

from langchain_core.messages import (
    SystemMessage,
    HumanMessage,
)

from app.services.llm import get_llm
from app.schemas.hiring_request import HiringRequest
from app.prompts.request_validation import (
    REQUEST_VALIDATION_PROMPT,
)


def parse_hiring_request(
    user_request: str,
    clarification_history: list[str] | None = None,
) -> HiringRequest:
    """Extract and validate hiring requirements."""

    structured_llm = get_llm().with_structured_output(
        HiringRequest
    )

    context = {
        "original_request": user_request,
        "clarification_history": (
            clarification_history or []
        ),
    }

    messages = [
        SystemMessage(
            content=REQUEST_VALIDATION_PROMPT
        ),
        HumanMessage(
            content=json.dumps(
                context,
                ensure_ascii=False,
            )
        ),
    ]

    result = structured_llm.invoke(messages)

    if not isinstance(result, HiringRequest):
        raise ValueError(
            "LLM returned an invalid hiring request."
        )

    # Defensive checks on required fields
    questions = list(result.clarification_questions)

    if not result.role or not result.role.strip():
        if not questions:
            questions.append(
                "Which job role should we research?"
            )

    if not result.location or not result.location.strip():
        if not questions:
            questions.append(
                "Which location should we search in?"
            )

    result.needs_clarification = bool(
        result.needs_clarification
        or questions
        or not result.role
        or not result.location
        or not result.role.strip()
        or not result.location.strip()
    )

    if result.needs_clarification and not questions:
        questions.append(
            "Could you clarify your hiring requirements?"
        )

    result.clarification_questions = questions[:3]

    return result
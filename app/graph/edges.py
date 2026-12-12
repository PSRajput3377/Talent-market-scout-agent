from typing import Literal

from app.graph.state import AgentState
from app.graph.nodes import MAX_CLARIFICATIONS


def route_after_validation(
    state: AgentState,
) -> Literal[
    "clarify_request",
    "finalize_request",
    "handle_unresolved_request",
]:

    if state.get("status") == "validation_failed":
        return "handle_unresolved_request"

    if not state.get("needs_clarification", True):
        return "finalize_request"

    if (
        state.get("clarification_count", 0)
        >= MAX_CLARIFICATIONS
    ):
        return "handle_unresolved_request"

    return "clarify_request"
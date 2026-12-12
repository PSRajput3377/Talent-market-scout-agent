from typing import Literal

from app.graph.state import AgentState

from app.graph.research_nodes import (
    MAX_BROADENING_ROUNDS,
)


def route_after_planning(
    state: AgentState,
) -> Literal[
    "execute_search",
    "finalize_evidence",
]:

    if state.get("status") == "planning_failed":
        return "finalize_evidence"

    return "execute_search"


def route_after_search(
    state: AgentState,
) -> Literal[
    "evaluate_evidence",
    "finalize_evidence",
]:

    if state.get("status") == "search_failed":
        return "finalize_evidence"

    return "evaluate_evidence"


def route_after_evaluation(
    state: AgentState,
) -> Literal[
    "broaden_search",
    "finalize_evidence",
]:

    if state.get("evidence_sufficient", False):
        return "finalize_evidence"

    if (
        state.get("broadening_count", 0)
        >= MAX_BROADENING_ROUNDS
    ):
        return "finalize_evidence"

    return "broaden_search"
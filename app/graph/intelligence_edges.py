from typing import Literal

from app.graph.state import AgentState


def route_after_evidence(
    state: AgentState,
) -> Literal[
    "analyze_market_evidence",
    "end",
]:

    result = state.get("search_result")

    if result is None:
        return "end"

    if result.status == "failed":
        return "end"

    return "analyze_market_evidence"


def route_after_market_analysis(
    state: AgentState,
) -> Literal[
    "analyze_skill_evidence",
    "finalize_intelligence",
]:

    if state.get("market_intelligence") is None:
        return "finalize_intelligence"

    return "analyze_skill_evidence"
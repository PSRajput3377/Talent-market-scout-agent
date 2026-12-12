from langgraph.graph import StateGraph, START, END

from app.graph.state import AgentState
from app.graph.nodes import validate_request


def build_graph():
    builder = StateGraph(AgentState)

    builder.add_node(
        "validate_request",
        validate_request,
    )

    builder.add_edge(START, "validate_request")
    builder.add_edge("validate_request", END)

    return builder.compile()
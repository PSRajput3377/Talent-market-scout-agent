from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import InMemorySaver

from app.graph.state import AgentState

from app.graph.nodes import (
    validate_request,
    clarify_request,
    finalize_request,
    handle_unresolved_request,
)

from app.graph.edges import route_after_validation


def build_graph():
    builder = StateGraph(AgentState)

    # Register nodes
    builder.add_node(
        "validate_request",
        validate_request,
    )

    builder.add_node(
        "clarify_request",
        clarify_request,
    )

    builder.add_node(
        "finalize_request",
        finalize_request,
    )

    builder.add_node(
        "handle_unresolved_request",
        handle_unresolved_request,
    )

    # Entry point
    builder.add_edge(START, "validate_request")

    # Conditional routing
    routes = {
        "clarify_request": "clarify_request",
        "finalize_request": "finalize_request",
        "handle_unresolved_request": (
            "handle_unresolved_request"
        ),
    }

    builder.add_conditional_edges(
        "validate_request",
        route_after_validation,
        routes,
    )

    builder.add_conditional_edges(
        "clarify_request",
        route_after_validation,
        routes,
    )

    # Termination
    builder.add_edge("finalize_request", END)

    builder.add_edge(
        "handle_unresolved_request",
        END,
    )

    # Enable checkpointing
    checkpointer = InMemorySaver()

    return builder.compile(
        checkpointer=checkpointer
    )
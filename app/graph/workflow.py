from langgraph.graph import StateGraph, START, END

from langgraph.checkpoint.memory import (
    InMemorySaver,
)

from app.graph.state import AgentState

from app.graph.nodes import (
    validate_request,
    clarify_request,
    finalize_request,
    handle_unresolved_request,
)

from app.graph.edges import (
    route_after_validation,
)

from app.graph.research_nodes import (
    plan_search,
    execute_search,
    evaluate_evidence,
    broaden_search,
    finalize_evidence,
)

from app.graph.research_edges import (
    route_after_planning,
    route_after_search,
    route_after_evaluation,
)


def build_graph():

    builder = StateGraph(AgentState)

    # Request understanding nodes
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

    # Research nodes
    builder.add_node(
        "plan_search",
        plan_search,
    )

    builder.add_node(
        "execute_search",
        execute_search,
    )

    builder.add_node(
        "evaluate_evidence",
        evaluate_evidence,
    )

    builder.add_node(
        "broaden_search",
        broaden_search,
    )

    builder.add_node(
        "finalize_evidence",
        finalize_evidence,
    )

    # Entry
    builder.add_edge(
        START,
        "validate_request",
    )

    # Human-in-the-loop
    builder.add_conditional_edges(
        "validate_request",
        route_after_validation,
        {
            "clarify_request": "clarify_request",
            "finalize_request": "finalize_request",
            "handle_unresolved_request":
                "handle_unresolved_request",
        },
    )

    builder.add_edge(
        "clarify_request",
        "validate_request",
    )

    builder.add_edge(
        "handle_unresolved_request",
        END,
    )

    # Connect validation to research
    builder.add_edge(
        "finalize_request",
        "plan_search",
    )

    builder.add_conditional_edges(
        "plan_search",
        route_after_planning,
        {
            "execute_search": "execute_search",
            "finalize_evidence":
                "finalize_evidence",
        },
    )

    builder.add_conditional_edges(
        "execute_search",
        route_after_search,
        {
            "evaluate_evidence":
                "evaluate_evidence",
            "finalize_evidence":
                "finalize_evidence",
        },
    )

    builder.add_conditional_edges(
        "evaluate_evidence",
        route_after_evaluation,
        {
            "broaden_search": "broaden_search",
            "finalize_evidence":
                "finalize_evidence",
        },
    )

    builder.add_edge(
        "broaden_search",
        "execute_search",
    )

    builder.add_edge(
        "finalize_evidence",
        END,
    )

    return builder.compile(
        checkpointer=InMemorySaver()
    )
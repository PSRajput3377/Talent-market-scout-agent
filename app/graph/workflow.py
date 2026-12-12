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
from app.graph.intelligence_nodes import (
    analyze_market_evidence,
    analyze_skill_evidence,
    finalize_intelligence,
)

from app.graph.intelligence_edges import (
    route_after_evidence,
    route_after_market_analysis,
)
from app.graph.report_nodes import (
    generate_market_brief,
)

from app.graph.intelligence_edges import (
    route_after_intelligence,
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
    # Intelligence nodes

    builder.add_node(
        "analyze_market_evidence",
        analyze_market_evidence,
    )

    builder.add_node(
        "analyze_skill_evidence",
        analyze_skill_evidence,
    )

    builder.add_node(
        "finalize_intelligence",
        finalize_intelligence,
    )
    builder.add_node(
        "generate_market_brief",
        generate_market_brief,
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

    # Evidence to intelligence routing

    builder.add_conditional_edges(
        "finalize_evidence",
        route_after_evidence,
        {
            "analyze_market_evidence":
                "analyze_market_evidence",
            "end": END,
        },
    )

    builder.add_conditional_edges(
        "analyze_market_evidence",
        route_after_market_analysis,
        {
            "analyze_skill_evidence":
                "analyze_skill_evidence",
            "finalize_intelligence":
                "finalize_intelligence",
        },
    )

    builder.add_edge(
        "analyze_skill_evidence",
        "finalize_intelligence",
    )

    builder.add_conditional_edges(
        "finalize_intelligence",
        route_after_intelligence,
        {
            "generate_market_brief":
                "generate_market_brief",

            "end": END,
        },
    )

    builder.add_edge(
        "generate_market_brief",
        END,
    )

    return builder.compile(
        checkpointer=InMemorySaver()
    )
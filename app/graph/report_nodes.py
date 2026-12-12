from app.graph.state import AgentState

from app.services.report_builder import (
    build_talent_market_brief,
)


def generate_market_brief(
    state: AgentState,
) -> dict:

    try:

        brief = build_talent_market_brief(
            state
        )

        return {
            "talent_market_brief": brief,
            "status": "brief_ready",
            "errors": brief.errors,
        }

    except Exception as exc:

        return {
            "talent_market_brief": None,
            "status": "brief_generation_failed",
            "errors": [
                *state.get("errors", []),
                (
                    "Brief generation failed: "
                    f"{type(exc).__name__}"
                ),
            ],
        }
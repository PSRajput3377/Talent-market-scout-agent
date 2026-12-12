from app.graph.state import AgentState

from app.schemas.search_result import SearchResult

from app.schemas.combined_intelligence import (
    CombinedIntelligence,
)

from app.services.market_analyzer import (
    analyze_market,
)

from app.services.skills_analyzer import (
    analyze_skills,
)


def analyze_market_evidence(
    state: AgentState,
) -> dict:

    try:

        result = SearchResult.model_validate(
            state["search_result"]
        )

        intelligence = analyze_market(result)

        return {
            "market_intelligence": intelligence,
            "status": "market_analysis_complete",
        }

    except Exception as exc:

        return {
            "market_intelligence": None,
            "status": "market_analysis_failed",
            "errors": [
                *state.get("errors", []),
                (
                    "Market analysis failed: "
                    f"{type(exc).__name__}"
                ),
            ],
        }


def analyze_skill_evidence(
    state: AgentState,
) -> dict:

    try:

        result = SearchResult.model_validate(
            state["search_result"]
        )

        skills = analyze_skills(result)

        return {
            "skills_analysis": skills,
            "status": "skills_analysis_complete",
        }

    except Exception as exc:

        return {
            "skills_analysis": None,
            "status": "skills_analysis_failed",
            "errors": [
                *state.get("errors", []),
                (
                    "Skills analysis failed: "
                    f"{type(exc).__name__}"
                ),
            ],
        }


def finalize_intelligence(
    state: AgentState,
) -> dict:

    market = state.get("market_intelligence")

    skills = state.get("skills_analysis")

    if market is None:

        return {
            "combined_intelligence": None,
            "status": "intelligence_failed",
        }

    limitations = list(market.limitations)
    search_result = state.get("search_result")

    search_is_partial = (
        search_result is not None
        and search_result.status == "partial"
    )

    if search_is_partial:

        limitations.append(
            "Market analysis is based on a "
            "partial API response."
        )

    if market.demand.sample_size < 30:

        completion_status = (
            "insufficient_evidence"
        )

    elif (
        search_is_partial
        or skills is None
        or skills.extraction_coverage < 100
        or skills.errors
        or not skills.top_skills
    ):

        completion_status = "partial"

    else:

        completion_status = "complete"

    if skills is None:

        limitations.append(
            "Skills analysis could not be completed."
        )

    else:

        if skills.failed_postings:

            limitations.append(
                f"{skills.failed_postings} postings "
                "could not be analyzed for skills."
            )

        if skills.missing_description_count:

            limitations.append(
                f"{skills.missing_description_count} "
                "postings had missing descriptions."
            )

        if skills.errors:

            limitations.append(
                "Skill extraction contained "
                "validation errors. Unsupported "
                "evidence was excluded."
            )

        if not skills.top_skills:

            limitations.append(
                "No supported skills were extracted."
            )

    limitations.append(
        "Skill frequencies are based on available "
        "job descriptions, which may be abbreviated "
        "by the provider or truncated during analysis."
    )

    combined = CombinedIntelligence(
        market=market,
        skills=skills,
        status=completion_status,
        limitations=limitations,
    )

    return {
        "combined_intelligence": combined,
        "status": "intelligence_ready",
    }
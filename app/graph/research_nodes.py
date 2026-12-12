from app.graph.state import AgentState

from app.schemas.search_result import SearchResult

from app.services.search_planner import (
    create_search_plan,
    broaden_search_plan,
)

from app.tools.job_search import search_jobs


MAX_BROADENING_ROUNDS = 2


def plan_search(state: AgentState) -> dict:
    """Generate a bounded research plan."""

    try:
        plan = create_search_plan(
            role=state["role"],
            location=state["location"],
            seniority=state.get("seniority"),
            work_mode=state.get("work_mode"),
        )

    except Exception as exc:
        return {
            "status": "planning_failed",
            "errors": [
                *state.get("errors", []),
                f"Search planning failed: "
                f"{type(exc).__name__}",
            ],
        }

    notes = list(state.get("run_notes", []))

    if state.get("work_mode"):
        notes.append(
            "Requested work mode was retained "
            "but not enforced as an API filter."
        )

    if (
        state.get("currency")
        and state["currency"].upper() != plan.currency
    ):
        notes.append(
            "Requested currency differs from the "
            "market currency. Salaries will be "
            "reported in the market currency."
        )

    return {
        "search_plan": plan,
        "broadening_count": 0,
        "search_history": [],
        "run_notes": notes,
        "status": "search_planned",
    }


def execute_search(state: AgentState) -> dict:
    """Execute the LangChain job search tool."""

    plan = state["search_plan"]

    try:
        raw_result = search_jobs.invoke(
            plan.tool_arguments()
        )

        result = SearchResult.model_validate(
            raw_result
        )

    except Exception as exc:
        return {
            "status": "search_failed",
            "errors": [
                *state.get("errors", []),
                f"Job search failed: "
                f"{type(exc).__name__}",
            ],
        }

    history = list(
        state.get("search_history", [])
    )

    history.append(
        result.model_dump(
            mode="json",
            exclude={"jobs"},
        )
    )

    previous = state.get("search_result")

    # Retain the best available evidence.
    if (
        previous is not None
        and (
            result.status == "failed"
            or previous.unique_jobs_retrieved
            > result.unique_jobs_retrieved
        )
    ):
        best_result = previous
    else:
        best_result = result

    return {
        "search_result": best_result,
        "search_history": history,
        "errors": [
            *state.get("errors", []),
            *result.errors,
        ],
        "status": (
            "search_failed"
            if result.status == "failed"
            else "search_executed"
        ),
    }


def evaluate_evidence(state: AgentState) -> dict:
    """Determine whether the sample is sufficient."""

    result = state["search_result"]

    plan = state["search_plan"]

    sufficient = (
        result.unique_jobs_retrieved
        >= plan.target_sample_size
    )

    return {
        "evidence_sufficient": sufficient,
        "status": "evidence_evaluated",
    }


def broaden_search(state: AgentState) -> dict:
    """Expand the search within the allowed budget."""

    plan = broaden_search_plan(
        state["search_plan"]
    )

    notes = list(state.get("run_notes", []))

    notes.append(
        f"Search broadened to "
        f"{plan.max_days_old} days because "
        f"the evidence sample was insufficient."
    )

    return {
        "search_plan": plan,
        "broadening_count": plan.broadening_round,
        "run_notes": notes,
        "status": "search_broadened",
    }


def finalize_evidence(state: AgentState) -> dict:
    """Prepare available evidence for analysis."""

    result = state.get("search_result")

    notes = list(state.get("run_notes", []))

    if result is None or result.status == "failed":

        notes.append(
            "No usable job search evidence "
            "could be retrieved."
        )

        return {
            "status": "research_failed",
            "evidence_sufficient": False,
            "run_notes": notes,
        }

    sufficient = (
        result.unique_jobs_retrieved
        >= state["search_plan"].target_sample_size
    )

    if not sufficient:
        notes.append(
            "Available evidence is below the "
            "target sample size. Market conclusions "
            "must be interpreted cautiously."
        )

    if result.status == "partial":
        notes.append(
            "The retained search result contains "
            "partial API evidence."
        )

    if state.get("status") == "search_failed":
        notes.append(
            "A search attempt failed. Previously "
            "collected evidence was retained "
            "where available."
        )

    return {
        "evidence_sufficient": sufficient,
        "status": (
            "evidence_ready"
            if result.unique_jobs_retrieved > 0
            else "insufficient_evidence"
        ),
        "run_notes": notes,
    }
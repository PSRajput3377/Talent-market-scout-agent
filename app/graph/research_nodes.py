from app.graph.state import AgentState

from app.schemas.search_result import SearchResult

from app.services.search_planner import (
    create_search_plan,
    broaden_search_plan,
)

from app.services.tool_calling import (
    prepare_tool_call,
)

from app.tools.job_search import search_jobs
from app.services.hybrid_relevance import filter_hybrid_relevance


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

    notes = list(
        state.get("run_notes", [])
    )

    if state.get("work_mode"):

        notes.append(
            "Requested work mode was retained "
            "but not enforced as an API filter."
        )

    if (
        state.get("currency")
        and state["currency"].upper()
        != plan.currency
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


def select_best_result(
    previous: SearchResult | None,
    current: SearchResult,
) -> SearchResult:
    """Retain the strongest available search evidence."""

    if previous is None:
        return current

    if current.status == "failed":
        return previous

    if previous.status == "failed":
        return current

    previous_count = (
        previous.unique_jobs_retrieved
    )

    current_count = (
        current.unique_jobs_retrieved
    )

    if current_count > previous_count:
        return current

    if previous_count > current_count:
        return previous

    if (
        previous.status == "success"
        and current.status == "partial"
    ):
        return previous

    if (
        current.status == "success"
        and previous.status == "partial"
    ):
        return current

    return previous


def execute_search(state: AgentState) -> dict:
    """Execute a validated model-bound tool call."""

    plan = state["search_plan"]

    history = list(
        state.get("search_history", [])
    )

    errors = list(
        state.get("errors", [])
    )

    notes = list(
        state.get("run_notes", [])
    )

    decision = prepare_tool_call(plan)

    tool_metadata = {
        "tool_name": search_jobs.name,
        "tool_call_method": decision.method,
        "tool_arguments": decision.arguments,
        "tool_fallback_reason": (
            decision.fallback_reason
        ),
    }

    if decision.method == "model_bound":

        notes.append(
            f"Model-bound search_jobs tool call "
            f"validated for the "
            f"{plan.max_days_old}-day search window."
        )

    else:

        notes.append(
            f"Deterministic tool calling fallback "
            f"used for the "
            f"{plan.max_days_old}-day search window."
        )

        if decision.fallback_reason:

            errors.append(
                decision.fallback_reason
            )

    try:

        raw_result = search_jobs.invoke(
            decision.arguments
        )

        result = SearchResult.model_validate(
            raw_result
        )

    except Exception as exc:

        error_message = (
            f"Job search failed: "
            f"{type(exc).__name__}"
        )

        errors.append(error_message)

        history.append({
            "query": plan.query,
            "location": plan.location,
            "country": plan.country,
            "currency": plan.currency,
            "max_days_old": plan.max_days_old,
            "status": "failed",
            "total_matching_jobs": None,
            "raw_jobs_retrieved": 0,
            "unique_jobs_retrieved": 0,
            "duplicates_removed": 0,
            "invalid_records_skipped": 0,
            "pages_fetched": 0,
            "api_requests": None,
            "errors": [error_message],
            **tool_metadata,
        })

        return {
            "status": "search_failed",
            "search_history": history,
            "errors": errors,
            "run_notes": notes,
        }

    result = filter_hybrid_relevance(
        result, state.get("role") or plan.query,
        plan.title_variants, state.get("seniority"),
    )
    if result.relevance is not None:
        counts = result.relevance
        notes.append(
            f"Hybrid relevance screening: {counts['relevant']} retained of "
            f"{counts['collected']} unique collected postings; "
            f"{counts['uncertain']} uncertain and {counts['irrelevant']} "
            "irrelevant excluded."
        )
    if result.semantic_relevance is not None:
        audit = result.semantic_relevance
        notes.append(f"Semantic relevance: {audit['promoted']} promoted; "
                     f"{audit['batches_attempted']} logical batches, "
                     f"{audit['batches_failed']} failed, "
                     f"{audit['candidates_skipped']} skipped by budget.")
        if audit['errors']:
            notes.append("Semantic screening had incomplete or invalid decisions; "
                         "unsupported postings were not promoted.")
    attempt = result.model_dump(
        mode="json",
        exclude={"jobs"},
    )

    attempt.update(tool_metadata)
    attempt["title_variants"] = plan.title_variants

    history.append(attempt)

    previous = state.get(
        "search_result"
    )

    best_result = select_best_result(
        previous=previous,
        current=result,
    )

    return {
        "search_result": best_result,
        "search_history": history,
        "errors": [
            *errors,
            *result.errors,
        ],
        "run_notes": notes,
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
        result.status != "failed"
        and result.unique_jobs_retrieved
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

    notes = list(
        state.get("run_notes", [])
    )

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

    notes = list(
        state.get("run_notes", [])
    )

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

    if any(
        attempt.get("status") == "failed"
        for attempt in state.get(
            "search_history", []
        )
    ):

        notes.append(
            "At least one search attempt failed. "
            "Previously collected evidence was "
            "retained where available."
        )

    if result.unique_jobs_retrieved == 0:

        if result.status == "partial":

            notes.append(
                "No postings were collected from "
                "the incomplete API response. "
                "This does not establish an absence "
                "of employer demand."
            )

        else:

            notes.append(
                "The completed search returned "
                "no collected postings. This does "
                "not establish that the wider "
                "market has no employer demand."
            )

    return {
        "evidence_sufficient": sufficient,
        "status": (
            "evidence_ready"
            if result.unique_jobs_retrieved > 0
            else "insufficient_evidence"
        ),
        "run_notes": list(
            dict.fromkeys(notes)
        ),
    }

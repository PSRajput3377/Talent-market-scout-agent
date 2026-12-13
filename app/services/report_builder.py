from datetime import datetime, timezone
from app.services.brief_enrichment import build_enrichment
from uuid import uuid4

from app.graph.state import AgentState

from app.schemas.talent_market_brief import (
    TalentMarketBrief,
    BriefHiringRequirements,
    ResearchMetadata,
    PostingReference,
)

from app.services.evidence_registry import (
    build_evidence_registry,
)

from app.services.outlook_engine import (
    assess_hiring_outlook,
)

from app.services.recommendation_engine import (
    generate_recommendations,
)


def build_talent_market_brief(
    state: AgentState,
) -> TalentMarketBrief:

    intelligence = state.get(
        "combined_intelligence"
    )

    result = state.get("search_result")

    if intelligence is None or result is None:

        raise ValueError(
            "Market intelligence is unavailable."
        )

    registry = build_evidence_registry(
        intelligence
    )

    outlook = assess_hiring_outlook(
        intelligence
    )

    errors = list(
        state.get("errors", [])
    )

    notes = list(
        state.get("run_notes", [])
    )

    limitations = list(
        intelligence.limitations
    )

    history = state.get(
        "search_history", []
    )

    if result.relevance is not None:
        limitations.append(
            "Title relevance is a conservative heuristic using the confirmed role "
            "and model-proposed equivalent titles; uncertain titles are excluded. "
            "Location and work mode are not independently verified. Provider "
            "matching counts are unfiltered, not verified relevant vacancy counts."
        )
        notes.append(f"Retained search relevance counts: {result.relevance}.")

    recommendations = None

    status = intelligence.status

    incomplete_search = any(
        attempt.get("status") in {
            "failed",
            "partial",
        }
        for attempt in history
    )

    if incomplete_search:

        limitations.append(
            "One or more research attempts "
            "failed or returned partial results."
        )

        if status == "complete":
            status = "partial"

    if any(
        attempt.get("api_requests") is None
        for attempt in history
    ):

        notes.append(
            "API request counts are unavailable "
            "for some failed attempts. The reported "
            "request count includes known requests only."
        )

    try:

        recommendations = generate_recommendations(
            role=state["role"],
            location=state["location"],
            intelligence=intelligence,
            seniority=state.get("seniority"),
            work_mode=state.get("work_mode"),
        )

        limitations.extend(
            recommendations.caveats
        )

        if recommendations.rejected_count > 0:

            notes.append(
                f"{recommendations.rejected_count} "
                "AI-generated recommendations "
                "failed grounding validation."
            )

            if status == "complete":
                status = "partial"

        if (
            recommendations.generation_method
            == "deterministic_fallback"
        ):

            notes.append(
                "Deterministic recommendation "
                "fallback was activated."
            )

            if recommendations.fallback_reason:

                errors.append(
                    recommendations.fallback_reason
                )

            if status == "complete":
                status = "partial"

    except Exception as exc:

        errors.append(
            "Recommendation generation failed: "
            f"{type(exc).__name__}"
        )

        limitations.append(
            "AI-generated and fallback recommendations "
            "could not be completed."
        )

        if status == "complete":
            status = "partial"

    limitations.extend(
        outlook.limitations
    )

    requirements = BriefHiringRequirements(
        original_request=state["user_request"],
        role=state["role"],
        location=state["location"],
        seniority=state.get("seniority"),
        work_mode=state.get("work_mode"),
        requested_currency=state.get("currency"),
        clarification_count=state.get(
            "clarification_count", 0
        ),
        clarification_history=state.get(
            "clarification_answers", []
        ),
    )

    known_api_requests = (
        sum(
            attempt.get("api_requests") or 0
            for attempt in history
        )
        if history
        else result.api_requests
    )

    research = ResearchMetadata(
        query=result.query,
        location=result.location,
        country=result.country,
        currency=result.currency,
        search_window_days=result.max_days_old,
        retrieved_at=result.retrieved_at,
        total_matching_jobs=result.total_matching_jobs,
        raw_jobs_retrieved=result.raw_jobs_retrieved,
        unique_jobs_retrieved=result.unique_jobs_retrieved,
        duplicates_removed=result.duplicates_removed,
        invalid_records_skipped=result.invalid_records_skipped,
        api_requests=known_api_requests,
        broadening_count=state.get(
            "broadening_count", 0
        ),
        search_history=history,
    )

    posting_references = [
        PostingReference(
            evidence_posting_id=f"job_{index}",
            provider_job_id=job.job_id,
            title=job.title,
            company=job.company,
            location=job.location,
            source_url=job.source_url,
            created_at=job.created_at,
        )
        for index, job in enumerate(
            result.jobs,
            start=1,
        )
    ]

    enrichment = build_enrichment(requirements.role, result, intelligence, registry)
    if recommendations is not None:
        recommendations = recommendations.model_copy(update={"executive_summary": enrichment.executive_summary})
    notes.append(f"Analyzed {len(result.jobs)} collected postings; skill extraction coverage is reported separately.")

    return TalentMarketBrief(
        schema_version="1.1",
        enrichment=enrichment,
        report_id=str(uuid4()),
        generated_at=datetime.now(
            timezone.utc
        ).isoformat(),
        title=(
            f"Talent Market Brief: "
            f"{requirements.role} — "
            f"{requirements.location}"
        ),
        hiring_requirements=requirements,
        research=research,
        intelligence=intelligence,
        hiring_outlook=outlook,
        recommendation_analysis=recommendations,
        evidence_registry=registry,
        posting_references=posting_references,
        status=status,
        limitations=list(
            dict.fromkeys(limitations)
        ),
        run_notes=list(
            dict.fromkeys(notes)
        ),
        errors=list(
            dict.fromkeys(errors)
        ),
    )

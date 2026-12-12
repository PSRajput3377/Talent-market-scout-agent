import json

from langchain_core.messages import (
    SystemMessage,
    HumanMessage,
)

from app.services.llm import get_llm

from app.services.evidence_registry import (
    build_evidence_registry,
)

from app.schemas.combined_intelligence import (
    CombinedIntelligence,
)

from app.schemas.recommendations import (
    RecommendationAnalysis,
)

from app.prompts.recommendations import (
    RECOMMENDATION_PROMPT,
)


def validate_recommendation_evidence(
    analysis: RecommendationAnalysis,
    registry: dict[str, dict],
) -> RecommendationAnalysis:

    valid_recommendations = []

    rejected_count = 0

    for recommendation in analysis.recommendations:

        valid = all(
            reference.evidence_id in registry
            for reference in recommendation.evidence
        )

        if valid:

            verified_references = [
                reference.model_copy(
                    update={
                        "observation": json.dumps(
                            registry[reference.evidence_id],
                            ensure_ascii=False,
                            sort_keys=True,
                        )
                    }
                )
                for reference in recommendation.evidence
            ]

            verified_recommendation = (
                recommendation.model_copy(
                    update={
                        "evidence": verified_references
                    }
                )
            )

            valid_recommendations.append(
                verified_recommendation
            )

        else:

            rejected_count += 1

    if not valid_recommendations:

        raise ValueError(
            "No recommendations contained "
            "valid evidence references."
        )

    caveats = list(analysis.caveats)

    if rejected_count:

        caveats.append(
            f"{rejected_count} recommendations "
            "were excluded because they referenced "
            "unknown evidence IDs."
        )

    return RecommendationAnalysis(
        executive_summary=analysis.executive_summary,
        recommendations=valid_recommendations,
        caveats=caveats,
    )


def generate_recommendations(
    role: str,
    location: str,
    intelligence: CombinedIntelligence,
    seniority: str | None = None,
    work_mode: str | None = None,
) -> RecommendationAnalysis:

    registry = build_evidence_registry(
        intelligence
    )

    payload = {
        "hiring_requirements": {
            "role": role,
            "location": location,
            "seniority": seniority,
            "work_mode": work_mode,
        },

        "intelligence_status": intelligence.status,

        "verified_evidence": registry,

        "limitations": intelligence.limitations,
    }

    structured_llm = (
        get_llm().with_structured_output(
            RecommendationAnalysis
        )
    )

    messages = [
        SystemMessage(
            content=RECOMMENDATION_PROMPT
        ),

        HumanMessage(
            content=json.dumps(
                payload,
                ensure_ascii=False,
            )
        ),
    ]

    result = structured_llm.invoke(
        messages
    )

    if not isinstance(
        result,
        RecommendationAnalysis,
    ):

        raise ValueError(
            "Invalid recommendation output."
        )

    return validate_recommendation_evidence(
        analysis=result,
        registry=registry,
    )
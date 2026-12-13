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

from app.services.recommendation_grounding import (
    controlled_prose,
    make_evidence_reference,
    contains_numerical_claim,
    cap_recommendation_confidence,
    build_grounded_summary,
    build_fallback_recommendations,
)


class GroundingError(ValueError):
    def __init__(self, reasons):
        super().__init__("No recommendations passed grounding validation.")
        self.reasons = reasons


def validate_recommendation_evidence(
    analysis: RecommendationAnalysis,
    registry: dict[str, dict],
) -> RecommendationAnalysis:

    valid_recommendations = []

    rejected_count = 0
    reasons = []

    for recommendation in analysis.recommendations:

        evidence_ids = list(
            dict.fromkeys(
                reference.evidence_id
                for reference
                in recommendation.evidence
            )
        )

        if not evidence_ids:

            rejected_count += 1
            reasons.append("Missing evidence IDs")

            continue

        if not all(
            evidence_id in registry
            for evidence_id in evidence_ids
        ):

            rejected_count += 1
            reasons.append("Unknown evidence IDs")

            continue

        generated_prose = (
            recommendation.action
            + " "
            + recommendation.rationale
        )

        if contains_numerical_claim(
            generated_prose
        ):

            rejected_count += 1
            reasons.append("Numerical expression in generated prose")

            continue

        try:
            action, rationale = controlled_prose(recommendation.category, evidence_ids, registry)
        except ValueError:
            rejected_count += 1
            reasons.append("Category-incompatible evidence")
            continue

        verified_references = [
            make_evidence_reference(
                evidence_id,
                registry,
            )
            for evidence_id in evidence_ids
        ]

        verified_confidence = (
            cap_recommendation_confidence(
                recommendation.confidence,
                evidence_ids,
                registry,
            )
        )

        verified_recommendation = (
            recommendation.model_copy(
                update={
                    "evidence": verified_references,
                    "action": action,
                    "rationale": rationale,
                    "confidence": verified_confidence,
                }
            )
        )

        valid_recommendations.append(
            verified_recommendation
        )

    if not valid_recommendations:

        raise GroundingError(reasons)

    caveats = [
        "Recommendations are suggested recruitment "
        "actions rather than measured market outcomes.",
        "Candidate supply is not measured.",
    ]

    if rejected_count:

        caveats.append(
            f"{rejected_count} recommendations "
            "were excluded by grounding validation."
        )

    return RecommendationAnalysis(
        executive_summary=build_grounded_summary(
            registry
        ),
        recommendations=valid_recommendations,
        caveats=caveats,
        rejected_count=rejected_count,
        rejection_reasons=reasons,
        generation_method="ai",
        fallback_reason=None,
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

    try:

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

    except GroundingError as exc:
        fallback = build_fallback_recommendations(registry, reason="All AI recommendations failed grounding validation.")
        return fallback.model_copy(update={"rejected_count": len(exc.reasons), "rejection_reasons": exc.reasons})

    except Exception as exc:

        return build_fallback_recommendations(
            registry=registry,
            reason=(
                "AI recommendation generation "
                "or validation failed: "
                f"{type(exc).__name__}"
            ),
        )

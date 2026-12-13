import json
import re

from app.schemas.recommendations import (
    EvidenceReference,
    Recommendation,
    RecommendationAnalysis,
)


CONFIDENCE_RANK = {
    "Low": 0,
    "Medium": 1,
    "High": 2,
}


NUMBER_PATTERN = re.compile(
    r"\d"
)


NUMBER_WORD_PATTERN = re.compile(
    r"\b(?:zero|one|two|three|four|five|six|"
    r"seven|eight|nine|ten|eleven|twelve|"
    r"thirteen|fourteen|fifteen|sixteen|"
    r"seventeen|eighteen|nineteen|twenty|"
    r"thirty|forty|fifty|sixty|seventy|"
    r"eighty|ninety|hundred|thousand|"
    r"million|billion|lakh|lakhs|"
    r"crore|crores|percent)\b",
    flags=re.IGNORECASE,
)


def make_evidence_reference(
    evidence_id: str,
    registry: dict[str, dict],
) -> EvidenceReference:

    return EvidenceReference(
        evidence_id=evidence_id,
        observation=json.dumps(
            registry[evidence_id],
            ensure_ascii=False,
            sort_keys=True,
        ),
    )


def contains_numerical_claim(
    text: str,
) -> bool:
    """
    Conservative restriction on numerical
    expressions in generated recommendation prose.
    """

    return bool(
        NUMBER_PATTERN.search(text)
        or NUMBER_WORD_PATTERN.search(text)
    )


def cap_recommendation_confidence(
    confidence: str,
    evidence_ids: list[str],
    registry: dict[str, dict],
) -> str:

    levels = [confidence]

    for evidence_id in evidence_ids:

        level = registry[evidence_id].get(
            "confidence"
        )

        if level in CONFIDENCE_RANK:
            levels.append(level)

        else:
            levels.append("Low")

    return min(
        levels,
        key=lambda level: CONFIDENCE_RANK.get(
            level, 0
        ),
    )


def build_grounded_summary(
    registry: dict[str, dict],
) -> str:

    sentences = []

    sample = registry.get(
        "demand.sample", {}
    ).get("value")

    matching = registry.get(
        "demand.matching_jobs", {}
    ).get("value")

    employers = registry.get(
        "demand.employers", {}
    ).get("value")

    if sample is not None:

        sentences.append(
            f"The research collected "
            f"{sample:,} unique job postings."
        )

    if matching is not None:

        sentences.append(
            f"The provider reported "
            f"{matching:,} matching advertisements."
        )

    if employers is not None:

        sentences.append(
            f"The collected sample contained "
            f"{employers:,} identified employers."
        )

    salary = registry.get(
        "salary.disclosure", {}
    )

    disclosed = salary.get("disclosed_count")

    salary_sample = salary.get(
        "sample_size"
    )

    if (
        disclosed is not None
        and salary_sample is not None
    ):

        sentences.append(
            f"Non-predicted salary disclosure "
            f"was available for {disclosed:,} "
            f"of {salary_sample:,} postings."
        )

    elif disclosed is not None:

        sentences.append(
            f"The research identified "
            f"{disclosed:,} non-predicted salary disclosures."
        )

    if salary.get("confidence") == "Low":

        sentences.append(
            "Compensation benchmarking "
            "requires additional validation."
        )

    skills = registry.get(
        "skills.coverage", {}
    )

    analyzed = skills.get(
        "analyzed_postings"
    )

    if analyzed is not None:

        sentences.append(
            f"Skill extraction analyzed "
            f"{analyzed:,} job descriptions."
        )

    if not sentences:

        sentences.append(
            "The available evidence is insufficient "
            "for a detailed market summary."
        )

    sentences.append(
        "Job advertisements indicate advertised "
        "employer demand, not candidate supply "
        "or measured hiring difficulty."
    )

    return " ".join(sentences)


def build_fallback_recommendations(
    registry: dict[str, dict],
    reason: str,
) -> RecommendationAnalysis:

    recommendations = []

    def add_recommendation(
        category,
        priority,
        action,
        rationale,
        evidence_ids,
        confidence,
    ):

        available_ids = [
            evidence_id
            for evidence_id in evidence_ids
            if evidence_id in registry
        ]

        if not available_ids:
            return

        recommendations.append(
            Recommendation(
                category=category,
                priority=priority,
                action=action,
                rationale=rationale,
                evidence=[
                    make_evidence_reference(
                        evidence_id,
                        registry,
                    )
                    for evidence_id in available_ids
                ],
                confidence=(
                    cap_recommendation_confidence(
                        confidence,
                        available_ids,
                        registry,
                    )
                ),
            )
        )

    add_recommendation(
        category="Sourcing",
        priority="High",
        action=(
            "Validate sourcing channels and "
            "monitor relevant job advertisements."
        ),
        rationale=(
            "Posting evidence describes advertised "
            "recruitment activity rather than "
            "candidate availability."
        ),
        evidence_ids=[
            "demand.sample",
        ],
        confidence="Medium",
    )

    add_recommendation(
        category="Compensation",
        priority="High",
        action=(
            "Validate compensation expectations "
            "using additional salary benchmarks."
        ),
        rationale=(
            "Observed salary disclosures should "
            "be evaluated for coverage and "
            "potential disclosure bias."
        ),
        evidence_ids=[
            "salary.disclosure",
        ],
        confidence="Medium",
    )

    skill_ids = [
        evidence_id
        for evidence_id, evidence
        in registry.items()
        if (
            evidence_id.startswith("skills.")
            and evidence.get("skill")
            and evidence.get("posting_count", 0) > 0
        )
    ][:3]

    if skill_ids:

        add_recommendation(
            category="Skills",
            priority="Medium",
            action=(
                controlled_prose("Skills", skill_ids, registry)[0]
            ),
            rationale=(
                "Observed skill mentions provide "
                "screening context but do not "
                "establish mandatory requirements."
            ),
            evidence_ids=skill_ids,
            confidence="Medium",
        )

    if not recommendations:

        raise ValueError(
            "No evidence is available "
            "for fallback recommendations."
        )

    return RecommendationAnalysis(
        executive_summary=build_grounded_summary(
            registry
        ),
        recommendations=recommendations,
        caveats=[
            "AI-generated recommendations "
            "were unavailable or invalid.",
            "Deterministic fallback recommendations "
            "were generated from available evidence.",
            "Candidate supply and actual hiring "
            "difficulty remain unmeasured.",
        ],
        generation_method="deterministic_fallback",
        fallback_reason=reason,
    )


def controlled_prose(category: str, evidence_ids: list[str], registry: dict[str, dict]):
    """Only allow evidence compatible with the selected action category."""
    if category in {"Sourcing", "Hiring Strategy"}:
        allowed = {"demand.sample", "demand.matching_jobs", "demand.employers", "demand.concentration"}
        prose = ("Monitor relevant job advertisements and validate sourcing channels.",
                 "Advertisement evidence describes observed recruitment activity, not candidate supply or hiring outcomes.")
    elif category == "Compensation":
        allowed = {"salary.disclosure", "salary.median", "salary.quartiles", "salary.provisional", "salary.excluded_predictions"}
        prose = ("Collect additional comparable salary benchmarks before setting an offer range.",
                 "Salary observations require validation of coverage, pay period and role fit before use in offer decisions.")
    elif category == "Skills":
        allowed = {key for key, value in registry.items() if key.startswith("skills.") and value.get("skill") and value.get("posting_count", 0) > 0}
        prose = ("Review the referenced skills when designing screening criteria.",
                 "Observed skill mentions provide screening context but do not establish mandatory requirements.")
    else:
        raise ValueError("Unsupported recommendation category")
    if not evidence_ids or not set(evidence_ids).issubset(allowed):
        raise ValueError("Category-incompatible evidence")
    if category == "Skills":
        names = ", ".join(dict.fromkeys(" ".join(registry[key]["skill"].split()) for key in evidence_ids))
        prose = (f"Review {names} when designing screening criteria.", prose[1])
    return prose

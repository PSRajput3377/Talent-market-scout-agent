from app.schemas.market_intelligence import (
    EvidenceConfidence,
)


def demand_confidence(
    sample_size: int,
    search_status: str,
) -> EvidenceConfidence:

    if sample_size >= 50 and search_status == "success":
        level = "High"
        reason = (
            "At least 50 unique postings were "
            "collected successfully."
        )

    elif sample_size >= 20:
        level = "Medium"
        reason = (
            "A moderate sample of postings "
            "is available."
        )

    else:
        level = "Low"
        reason = (
            "Limited job posting evidence "
            "is available."
        )

    return EvidenceConfidence(
        level=level,
        evidence_count=sample_size,
        reason=reason,
    )


def salary_confidence(
    disclosed_count: int,
    disclosure_rate: float,
    search_status: str,
) -> EvidenceConfidence:

    if (
        disclosed_count >= 30
        and disclosure_rate >= 50
        and search_status == "success"
    ):
        level = "High"
        reason = (
            "At least 30 comparable salaries "
            "and 50% comparable coverage."
        )

    elif (
        disclosed_count >= 10
        and disclosure_rate >= 20
    ):
        level = "Medium"
        reason = (
            "Moderate salary evidence with "
            "at least 20% comparable coverage."
        )

    else:
        level = "Low"
        reason = (
            "Insufficient comparable salary "
            "evidence for reliable benchmarking."
        )

    return EvidenceConfidence(
        level=level,
        evidence_count=disclosed_count,
        reason=reason,
    )


def individual_skill_confidence(posting_count: int, analyzed_postings: int,
                                extraction_confidence: str) -> EvidenceConfidence:
    if not 0 <= posting_count <= analyzed_postings:
        raise ValueError("Invalid skill support count.")
    frequency = posting_count / analyzed_postings * 100 if analyzed_postings else 0
    if posting_count >= 15 and frequency >= 20 and extraction_confidence == "High":
        level = "High"
        reason = "At least 15 supporting postings, 20% frequency and High extraction confidence."
    elif posting_count >= 5 and frequency >= 10 and extraction_confidence in {"High", "Medium"}:
        level = "Medium"
        reason = "At least 5 supporting postings, 10% frequency and at least Medium extraction confidence."
    else:
        level = "Low"
        reason = "Limited individual support, frequency or extraction confidence."
    return EvidenceConfidence(level=level, evidence_count=posting_count, reason=reason)


def resolve_skill_confidence(skill, analysis) -> EvidenceConfidence:
    # Recompute for legacy reports and avoid trusting an inflated stored rating.
    count = min(skill.posting_count, len(set(skill.evidence_posting_ids)), analysis.analyzed_postings)
    return individual_skill_confidence(count, analysis.analyzed_postings, analysis.confidence)

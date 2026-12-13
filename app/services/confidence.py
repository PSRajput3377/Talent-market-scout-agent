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

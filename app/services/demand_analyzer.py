from collections import Counter

from app.schemas.search_result import SearchResult

from app.schemas.market_intelligence import (
    DemandAnalysis,
    EmployerFrequency,
)

from app.services.confidence import (
    demand_confidence,
)


UNKNOWN_EMPLOYERS = {
    "",
    "unknown",
    "confidential",
    "not specified",
    "n/a",
    "none",
}


def analyze_demand(
    result: SearchResult,
) -> DemandAnalysis:

    sample_size = len(result.jobs)

    employer_counts = Counter()
    employer_names = {}

    for job in result.jobs:

        company = " ".join(
            (job.company or "").split()
        )

        key = company.casefold()

        if key in UNKNOWN_EMPLOYERS:
            continue

        employer_counts[key] += 1

        employer_names.setdefault(
            key,
            company,
        )

    known_employer_postings = sum(
        employer_counts.values()
    )

    top_employers = []

    for key, count in employer_counts.most_common(5):

        percentage = (
            count / sample_size * 100
            if sample_size
            else 0
        )

        top_employers.append(
            EmployerFrequency(
                company=employer_names[key],
                posting_count=count,
                percentage=round(percentage, 2),
            )
        )

    top_employer_share = (
        top_employers[0].percentage
        if top_employers
        else None
    )

    coverage = None

    if (
        result.total_matching_jobs is not None
        and result.total_matching_jobs > 0
    ):
        coverage = round(
            sample_size
            / result.total_matching_jobs
            * 100,
            2,
        )

    return DemandAnalysis(
        total_matching_jobs=(
            result.total_matching_jobs
        ),
        sample_size=sample_size,
        unique_employers=len(employer_counts),
        known_employer_postings=(
            known_employer_postings
        ),
        top_employers=top_employers,
        top_employer_share=top_employer_share,
        sample_coverage_rate=coverage,
        search_window_days=result.max_days_old,
        retrieved_at=result.retrieved_at,
        confidence=demand_confidence(
            sample_size,
            result.status,
        ),
    )
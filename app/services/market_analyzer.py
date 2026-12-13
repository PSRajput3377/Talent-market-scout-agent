from app.schemas.search_result import SearchResult

from app.schemas.market_intelligence import (
    MarketIntelligence,
)

from app.services.demand_analyzer import (
    analyze_demand,
)

from app.services.salary_analyzer import (
    analyze_salary,
)


def analyze_market(
    result: SearchResult,
) -> MarketIntelligence:

    demand = analyze_demand(result)

    salary = analyze_salary(result)

    limitations = [
        (
            "Job advertisements represent advertised "
            "employer demand, not candidate supply."
        ),
        (
            "The collected sample may not be "
            "representative of the entire market."
        ),
        (
            "Provider matching counts are not "
            "verified counts of unique vacancies."
        ),
        (
            "Cross-location duplicate vacancies "
            "may remain in the collected sample."
        ),
    ]

    if result.status != "success":

        limitations.append(
            "Job collection was incomplete "
            "or unsuccessful."
        )

    if demand.sample_size < 30:

        limitations.append(
            "The evidence sample is below "
            "the target of 30 postings."
        )

    if salary.comparable_count == 0:

        limitations.append(
            "No eligible disclosed salaries were "
            "available. Salary estimates are "
            "not reported in the strict benchmark."
        )

    elif salary.comparable_rate < 20:

        limitations.append(
            "Comparable salary coverage is low. "
            "Salary estimates may be affected "
            "by disclosure bias."
        )

    if salary.predicted_count > 0:

        limitations.append(
            f"{salary.predicted_count} provider-"
            "predicted salary values were excluded "
            "from the primary salary benchmark."
        )

    if salary.unknown_prediction_count > 0:

        limitations.append(
            "Salary values with unknown prediction "
            "status were excluded."
        )

    limitations.append("Salary periods missing from provider metadata are excluded from the strict benchmark; no period is inferred from amount. Currency may be inferred from market country. Mixed seniority and full-time-equivalent assumptions limit comparability.")
    if salary.provisional is not None:
        limitations.append("A separate Low-confidence provisional Adzuna benchmark assumes annual pay; verify the period and currency before using it for offers.")
    return MarketIntelligence(
        demand=demand,
        salary=salary,
        limitations=limitations,
    )

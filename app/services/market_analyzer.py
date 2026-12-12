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

    if salary.disclosed_count == 0:

        limitations.append(
            "No eligible disclosed salaries were "
            "available. Salary estimates are "
            "not reported."
        )

    elif salary.disclosure_rate < 20:

        limitations.append(
            "Salary disclosure coverage is low. "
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

    return MarketIntelligence(
        demand=demand,
        salary=salary,
        limitations=limitations,
    )
from statistics import median, quantiles

from app.schemas.job_posting import JobPosting
from app.schemas.search_result import SearchResult

from app.schemas.market_intelligence import (
    SalaryAnalysis,
)

from app.services.confidence import (
    salary_confidence,
)


def representative_salary(
    job: JobPosting,
) -> float | None:
    """Calculate one salary value per posting."""

    minimum = job.salary_min
    maximum = job.salary_max

    if minimum is not None and maximum is not None:

        if minimum > maximum:
            return None

        return (minimum + maximum) / 2

    if minimum is not None:
        return minimum

    if maximum is not None:
        return maximum

    return None


def analyze_salary(
    result: SearchResult,
) -> SalaryAnalysis:

    sample_size = len(result.jobs)

    disclosed_salaries = []

    predicted_count = 0
    missing_salary_count = 0
    unknown_prediction_count = 0

    for job in result.jobs:

        salary = representative_salary(job)

        if salary is None:
            missing_salary_count += 1
            continue

        if job.salary_is_predicted is True:
            predicted_count += 1
            continue

        if job.salary_is_predicted is None:
            unknown_prediction_count += 1
            continue

        disclosed_salaries.append(salary)

    disclosed_count = len(disclosed_salaries)

    disclosure_rate = (
        disclosed_count / sample_size * 100
        if sample_size
        else 0
    )

    median_salary = None
    percentile_25 = None
    percentile_75 = None
    iqr = None
    minimum_salary = None
    maximum_salary = None

    if disclosed_salaries:

        median_salary = round(
            median(disclosed_salaries),
            2,
        )

        minimum_salary = round(
            min(disclosed_salaries),
            2,
        )

        maximum_salary = round(
            max(disclosed_salaries),
            2,
        )

    if disclosed_count >= 2:

        quartiles = quantiles(
            disclosed_salaries,
            n=4,
            method="inclusive",
        )

        percentile_25 = round(
            quartiles[0],
            2,
        )

        percentile_75 = round(
            quartiles[2],
            2,
        )

        iqr = round(
            quartiles[2] - quartiles[0],
            2,
        )

    return SalaryAnalysis(
        currency=result.currency,
        sample_size=sample_size,
        disclosed_count=disclosed_count,
        predicted_count=predicted_count,
        unknown_prediction_count=(
            unknown_prediction_count
        ),
        missing_salary_count=(
            missing_salary_count
        ),
        disclosure_rate=round(
            disclosure_rate,
            2,
        ),
        median_salary=median_salary,
        percentile_25=percentile_25,
        percentile_75=percentile_75,
        interquartile_range=iqr,
        minimum_salary=minimum_salary,
        maximum_salary=maximum_salary,
        methodology=(
            "Uses one representative salary per "
            "posting: the midpoint of a disclosed "
            "range, or the available bound. "
            "Predicted salaries and salaries with "
            "unknown prediction status are excluded. "
            "Quartiles use inclusive interpolation. "
            "Values use the provider's annualized "
            "market currency convention."
        ),
        confidence=salary_confidence(
            disclosed_count,
            disclosure_rate,
            result.status,
        ),
    )
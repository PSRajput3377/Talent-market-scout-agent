from statistics import median, quantiles
from math import isfinite

ANNUAL_FACTORS = {"annual": 1, "monthly": 12, "weekly": 52, "daily": 260, "hourly": 2080}

from app.schemas.job_posting import JobPosting
from app.schemas.search_result import SearchResult

from app.schemas.market_intelligence import (
    SalaryAnalysis, ProvisionalSalaryBenchmark, EvidenceConfidence,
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

        return minimum / 2 + maximum / 2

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

    disclosed_count = 0
    unknown_period_count = currency_mismatch_count = conversion_failure_count = 0
    salary_posting_ids = []
    provisional_values = []
    provisional_ids = []
    for index, job in enumerate(result.jobs, 1):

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

        disclosed_count += 1
        if job.currency.strip().upper() != result.currency.strip().upper():
            currency_mismatch_count += 1
            continue
        factor = ANNUAL_FACTORS.get((job.salary_period or "").strip().lower())
        if factor is None:
            unknown_period_count += 1
            if (job.source == "adzuna" and job.salary_period is None
                    and isfinite(salary) and salary > 0):
                provisional_values.append(salary)
                provisional_ids.append(f"job_{index}")
            continue
        annual = salary * factor
        if not isfinite(annual) or annual <= 0:
            conversion_failure_count += 1
            continue
        disclosed_salaries.append(annual)
        salary_posting_ids.append(f"job_{index}")

    comparable_count = len(disclosed_salaries)
    comparable_rate = comparable_count / sample_size * 100 if sample_size else 0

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

    if comparable_count >= 2:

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

    provisional = None
    if provisional_values:
        q = quantiles(provisional_values, n=4, method="inclusive") if len(provisional_values) >= 2 else None
        provisional = ProvisionalSalaryBenchmark(
            currency=result.currency, count=len(provisional_values),
            median_salary=round(median(provisional_values), 2),
            percentile_25=round(q[0], 2) if q else None,
            percentile_75=round(q[2], 2) if q else None,
            posting_ids=provisional_ids,
            confidence=EvidenceConfidence(level="Low", evidence_count=len(provisional_values),
                reason="Salary period is unverified; annual assumption is exploratory only."))

    return SalaryAnalysis(
        provisional=provisional,
        currency=result.currency,
        sample_size=sample_size,
        disclosed_count=disclosed_count,
        comparable_count=comparable_count,
        comparable_rate=round(comparable_rate, 2),
        unknown_period_count=unknown_period_count,
        currency_mismatch_count=currency_mismatch_count,
        conversion_failure_count=conversion_failure_count,
        salary_posting_ids=salary_posting_ids,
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
            "Only explicit supported periods and matching currencies are included in the strict benchmark. Missing Adzuna periods may appear separately in a provisional benchmark. "
            "Annual factors: monthly 12, weekly 52, daily 260, hourly 2080; "
            "full-time equivalents, not guaranteed earnings. Country currency may be inferred."
        ),
        confidence=salary_confidence(
            comparable_count,
            comparable_rate,
            result.status,
        ),
    )

from app.schemas.job_posting import JobPosting
from app.schemas.search_result import SearchResult

from app.services.market_analyzer import (
    analyze_market,
)

from app.services.salary_analyzer import (
    analyze_salary,
)

from app.services.demand_analyzer import (
    analyze_demand,
)


def make_job(
    company="Example Company",
    salary_min=None,
    salary_max=None,
    predicted=False,
):

    return JobPosting(
        title="Data Analyst",
        company=company,
        location="Bangalore",
        currency="INR",
        salary_min=salary_min,
        salary_max=salary_max,
        salary_is_predicted=predicted,
        salary_period="annual",
    )


def make_result(jobs):

    return SearchResult(
        query="Data Analyst",
        location="Bangalore",
        country="in",
        currency="INR",
        max_days_old=30,
        retrieved_at="2026-12-12T00:00:00Z",
        total_matching_jobs=100,
        raw_jobs_retrieved=len(jobs),
        unique_jobs_retrieved=len(jobs),
        jobs=jobs,
        status="success",
    )


def test_salary_median_and_iqr():

    jobs = [
        make_job(salary_min=400000, salary_max=600000),
        make_job(salary_min=600000, salary_max=800000),
        make_job(salary_min=800000, salary_max=1000000),
    ]

    result = analyze_salary(
        make_result(jobs)
    )

    assert result.median_salary == 700000
    assert result.percentile_25 == 600000
    assert result.percentile_75 == 800000
    assert result.interquartile_range == 200000


def test_missing_salary():

    result = analyze_salary(
        make_result([make_job()])
    )

    assert result.disclosed_count == 0
    assert result.missing_salary_count == 1
    assert result.median_salary is None
    assert result.confidence.level == "Low"


def test_predicted_salary_excluded():

    jobs = [
        make_job(salary_min=500000),
        make_job(
            salary_min=2000000,
            predicted=True,
        ),
    ]

    result = analyze_salary(
        make_result(jobs)
    )

    assert result.disclosed_count == 1
    assert result.predicted_count == 1
    assert result.median_salary == 500000
    assert result.disclosure_rate == 50


def test_unknown_prediction_excluded():

    result = analyze_salary(
        make_result([
            make_job(
                salary_min=500000,
                predicted=None,
            )
        ])
    )

    assert result.unknown_prediction_count == 1
    assert result.disclosed_count == 0
    assert result.median_salary is None


def test_single_salary():

    result = analyze_salary(
        make_result([
            make_job(salary_min=500000)
        ])
    )

    assert result.median_salary == 500000
    assert result.interquartile_range is None


def test_employer_normalization():

    jobs = [
        make_job(company="IBM"),
        make_job(company=" ibm "),
        make_job(company="IBM"),
        make_job(company="Microsoft"),
    ]

    result = analyze_demand(
        make_result(jobs)
    )

    assert result.unique_employers == 2
    assert result.top_employers[0].posting_count == 3
    assert result.top_employer_share == 75


def test_unknown_employer_excluded():

    jobs = [
        make_job(company=None),
        make_job(company="Unknown"),
        make_job(company="IBM"),
    ]

    result = analyze_demand(
        make_result(jobs)
    )

    assert result.sample_size == 3
    assert result.unique_employers == 1
    assert result.known_employer_postings == 1


def test_empty_market():

    result = analyze_market(
        make_result([])
    )

    assert result.demand.sample_size == 0
    assert result.salary.median_salary is None
    assert result.salary.disclosure_rate == 0
    assert result.demand.confidence.level == "Low"


def test_salary_accounting():

    jobs = [
        make_job(salary_min=500000),
        make_job(),
        make_job(
            salary_min=800000,
            predicted=True,
        ),
        make_job(
            salary_min=600000,
            predicted=None,
        ),
    ]

    result = analyze_salary(
        make_result(jobs)
    )

    assert (
        result.disclosed_count
        + result.predicted_count
        + result.unknown_prediction_count
        + result.missing_salary_count
        == result.sample_size
    )


def test_combined_analysis():

    jobs = [
        make_job(salary_min=500000),
        make_job(salary_min=700000),
    ]

    result = analyze_market(
        make_result(jobs)
    )

    assert result.demand.sample_size == 2
    assert result.salary.sample_size == 2
    assert result.salary.median_salary == 600000
    assert len(result.limitations) > 0

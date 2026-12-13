import pytest
from app.schemas.job_posting import JobPosting
from app.schemas.search_result import SearchResult
from app.services.salary_analyzer import analyze_salary


def job(period, amount=100, currency="INR", predicted=False):
    return JobPosting(title="Analyst", currency=currency, salary_min=amount,
                      salary_period=period, salary_is_predicted=predicted)


def analyze(jobs):
    return analyze_salary(SearchResult(query="Analyst", location="Bangalore", country="in",
        currency="INR", max_days_old=30, retrieved_at="2026-12-13T00:00:00Z", jobs=jobs))


@pytest.mark.parametrize("period,factor", [("annual",1),("monthly",12),("weekly",52),("daily",260),("hourly",2080)])
def test_conversion(period, factor):
    result = analyze([job(period)])
    assert result.median_salary == 100 * factor
    assert result.comparable_count == 1
    assert result.salary_posting_ids == ["job_1"]


def test_exclusions():
    result = analyze([job(None), job("annual", currency="USD"), job("annual", predicted=True), job("monthly")])
    assert result.disclosed_count == 3
    assert result.comparable_count == 1
    assert result.unknown_period_count == result.currency_mismatch_count == result.predicted_count == 1
    assert result.disclosure_rate == 75
    assert result.comparable_rate == 25
    assert result.median_salary == 1200
    assert result.salary_posting_ids == ["job_4"]


def test_unknown_only():
    result = analyze([job(None)] * 40)
    assert result.disclosed_count == 40
    assert result.comparable_count == 0
    assert result.median_salary is None
    assert result.confidence.level == "Low"
    assert result.provisional.count == 40
    assert result.provisional.confidence.level == "Low"


def test_provisional_separate():
    result = analyze([job(None, 100), job(None, 300), job("annual", 900)])
    assert result.median_salary == 900
    assert result.provisional.median_salary == 200
    assert result.provisional.percentile_25 == 150
    assert result.provisional.percentile_75 == 250
    assert result.provisional.posting_ids == ["job_1", "job_2"]
    assert result.salary_posting_ids == ["job_3"]


def test_provisional_excludes_ineligible():
    other = job(None).model_copy(update={"source": "other"})
    result = analyze([other, job("fortnightly"), job(None, currency="USD"), job(None, predicted=True), job(None, predicted=None)])
    assert result.provisional is None


def test_provisional_single():
    result = analyze([job(None)])
    assert result.provisional.median_salary == 100
    assert result.provisional.percentile_25 is None
    assert result.provisional.percentile_75 is None

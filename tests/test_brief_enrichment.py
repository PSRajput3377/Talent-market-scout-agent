from app.schemas.job_posting import JobPosting
from app.schemas.search_result import SearchResult
from app.services.brief_enrichment import analyze_recency, parse_timestamp


def make_result(dates):
    return SearchResult(query='Data Analyst', location='Bangalore', country='in',
        currency='INR', max_days_old=30, retrieved_at='2026-12-12T12:00:00Z',
        jobs=[JobPosting(title='Data Analyst', currency='INR', created_at=d) for d in dates])


def test_recency_boundaries():
    result = analyze_recency(make_result(['2026-12-05T12:00:00Z', '2026-11-12T12:00:00Z']))
    assert result.valid_count == 2
    assert result.within_7_days == 1
    assert result.within_30_days == 2
    assert result.median_age_days == 18.5
    assert result.posting_ids == ['job_1', 'job_2']


def test_missing_invalid_future_dates():
    result = analyze_recency(make_result([None, 'invalid', '2026-12-13T00:00:00Z']))
    assert result.valid_count == 0
    assert result.unavailable_count == 3
    assert result.median_age_days is None
    assert result.confidence.level == 'Low'


def test_empty_sample():
    result = analyze_recency(make_result([]))
    assert result.valid_count == result.within_7_days == 0
    assert result.median_age_days is None


def test_timezone_offsets():
    assert parse_timestamp('2026-12-12T17:30:00+05:30') == parse_timestamp('2026-12-12T12:00:00Z')


def test_naive_timestamp_rejected():
    assert parse_timestamp('2026-12-12T12:00:00') is None

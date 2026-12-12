from app.services.job_normalizer import (
    normalize_job,
    job_fingerprint,
)


def make_raw_job():
    return {
        "id": "123",
        "title": "Data Analyst",
        "company": {
            "display_name": "Example Company"
        },
        "location": {
            "display_name": "Bangalore"
        },
        "description": "Python, SQL and Excel",
        "salary_min": None,
        "salary_max": None,
        "salary_is_predicted": "0",
    }


def test_missing_salary_remains_none():

    job = normalize_job(
        make_raw_job(),
        "in",
    )

    assert job.salary_min is None
    assert job.salary_max is None
    assert job.salary_is_predicted is False


def test_currency_mapping():

    job = normalize_job(
        make_raw_job(),
        "us",
    )

    assert job.currency == "USD"


def test_invalid_salary_range():

    raw = make_raw_job()

    raw["salary_min"] = 100000
    raw["salary_max"] = 50000

    job = normalize_job(raw, "in")

    assert job.salary_min is None
    assert job.salary_max is None


def test_predicted_salary_flag():

    raw = make_raw_job()

    raw["salary_is_predicted"] = "1"

    job = normalize_job(raw, "in")

    assert job.salary_is_predicted is True


def test_duplicate_fingerprint():

    first = normalize_job(
        make_raw_job(),
        "in",
    )

    raw = make_raw_job()
    raw["id"] = "456"

    second = normalize_job(raw, "in")

    assert job_fingerprint(first) is not None

    assert (
        job_fingerprint(first)
        == job_fingerprint(second)
    )


def test_different_locations_not_duplicates():

    first = normalize_job(
        make_raw_job(),
        "in",
    )

    raw = make_raw_job()

    raw["location"]["display_name"] = "Delhi"

    second = normalize_job(raw, "in")

    assert (
        job_fingerprint(first)
        != job_fingerprint(second)
    )
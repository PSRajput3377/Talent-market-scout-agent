import hashlib
import json

from app.schemas.job_posting import JobPosting


COUNTRY_CURRENCIES = {
    "in": "INR",
    "us": "USD",
    "gb": "GBP",
    "au": "AUD",
    "ca": "CAD",
    "de": "EUR",
    "fr": "EUR",
}


def normalize_salary(value) -> float | None:
    """Convert valid positive salary values."""

    try:
        if value is None or isinstance(value, bool):
            return None

        salary = float(value)

        if 0 < salary < float("inf"):
            return salary

        return None

    except (TypeError, ValueError, OverflowError):
        return None


def normalize_prediction_flag(value) -> bool | None:
    """Preserve unknown salary prediction status."""

    if value is True or value in (1, "1", "true"):
        return True

    if value is False or value in (0, "0", "false"):
        return False

    return None


def normalize_job(
    raw_job: dict,
    country: str,
) -> JobPosting:
    """Convert an Adzuna record into our internal schema."""

    salary_min = normalize_salary(
        raw_job.get("salary_min")
    )

    salary_max = normalize_salary(
        raw_job.get("salary_max")
    )

    # Discard inconsistent salary ranges
    if (
        salary_min is not None
        and salary_max is not None
        and salary_min > salary_max
    ):
        salary_min = None
        salary_max = None

    title = str(
        raw_job.get("title") or ""
    ).strip()

    if not title:
        raise ValueError("Job title is missing.")

    raw_id = raw_job.get("id")

    return JobPosting(
        job_id=str(raw_id) if raw_id else None,
        title=title,
        company=(
            raw_job.get("company") or {}
        ).get("display_name"),
        location=(
            raw_job.get("location") or {}
        ).get("display_name"),
        description=raw_job.get("description") or "",
        salary_min=salary_min,
        salary_max=salary_max,
        salary_is_predicted=normalize_prediction_flag(
            raw_job.get("salary_is_predicted")
        ),
        currency=str(raw_job.get("currency") or COUNTRY_CURRENCIES[country]).strip().upper(),
        salary_period=raw_job.get("salary_period") if isinstance(raw_job.get("salary_period"), str) else None,
        currency_source="provider" if raw_job.get("currency") else "market_country_assumption",
        salary_period_source="provider" if raw_job.get("salary_period") else "missing",
        contract_type=raw_job.get("contract_type"),
        contract_time=raw_job.get("contract_time"),
        created_at=raw_job.get("created"),
        source_url=raw_job.get("redirect_url"),
        source="adzuna",
    )


def normalize_text(value: str | None) -> str:
    """Normalize text for duplicate detection."""

    return " ".join(
        (value or "").casefold().split()
    )


def job_fingerprint(job: JobPosting) -> str | None:
    """Generate a conservative duplicate fingerprint."""

    if not (
        job.company
        and job.location
        and job.description
    ):
        return None

    content = [
        normalize_text(job.title),
        normalize_text(job.company),
        normalize_text(job.location),
        normalize_text(job.description),
    ]

    return hashlib.sha256(
        json.dumps(
            content,
            ensure_ascii=False,
        ).encode("utf-8")
    ).hexdigest()

import time
from datetime import datetime, timezone

import httpx

from app.config import settings

from app.schemas.search_result import SearchResult

from app.services.job_normalizer import (
    COUNTRY_CURRENCIES,
    normalize_job,
    job_fingerprint,
)


BASE_URL = "https://api.adzuna.com/v1/api/jobs"

MAX_RETRIES = 2

RETRYABLE_STATUS_CODES = {
    429,
    500,
    502,
    503,
    504,
}


class JobSearchError(Exception):
    """Safe exception for job search failures."""


def fetch_page(
    client: httpx.Client,
    country: str,
    page: int,
    params: dict,
    result: SearchResult,
) -> dict:
    """Fetch one API page with bounded retries."""

    url = f"{BASE_URL}/{country}/search/{page}"

    for attempt in range(MAX_RETRIES + 1):

        result.api_requests += 1

        try:
            response = client.get(
                url,
                params=params,
            )

        except httpx.TransportError as exc:

            if attempt == MAX_RETRIES:
                raise JobSearchError(
                    f"Network failure: "
                    f"{type(exc).__name__}"
                ) from None

            time.sleep(2 ** attempt)
            continue

        if response.status_code == 200:

            try:
                data = response.json()

            except ValueError:
                raise JobSearchError(
                    "API returned invalid JSON."
                ) from None

            if (
                not isinstance(data, dict)
                or not isinstance(
                    data.get("results"), list
                )
            ):
                raise JobSearchError(
                    "Unexpected API response structure."
                )

            return data

        if (
            response.status_code
            in RETRYABLE_STATUS_CODES
            and attempt < MAX_RETRIES
        ):

            delay = 2 ** attempt

            retry_after = response.headers.get(
                "Retry-After"
            )

            if retry_after:
                try:
                    delay = max(
                        delay,
                        float(retry_after),
                    )
                except ValueError:
                    raise JobSearchError(
                        "Provider requested a later retry."
                    ) from None

            if delay > 30:
                raise JobSearchError(
                    "Provider retry delay exceeds limit."
                )

            time.sleep(delay)
            continue

        raise JobSearchError(
            f"Adzuna returned HTTP "
            f"{response.status_code}."
        )

    raise JobSearchError("Retry limit exhausted.")


def search_adzuna_jobs(
    query: str,
    location: str,
    country: str,
    max_pages: int = 3,
    results_per_page: int = 20,
    max_days_old: int = 30,
) -> SearchResult:
    """Retrieve and normalize job market evidence."""

    country = country.strip().lower()

    if country not in COUNTRY_CURRENCIES:
        raise ValueError(
            f"Unsupported country code: {country}"
        )

    if not query.strip() or not location.strip():
        raise ValueError(
            "Query and location are required."
        )

    if not 1 <= max_pages <= 10:
        raise ValueError(
            "max_pages must be between 1 and 10."
        )

    if not 1 <= results_per_page <= 50:
        raise ValueError(
            "results_per_page must be between 1 and 50."
        )

    if not 1 <= max_days_old <= 90:
        raise ValueError(
            "max_days_old must be between 1 and 90."
        )

    result = SearchResult(
        query=query,
        location=location,
        country=country,
        currency=COUNTRY_CURRENCIES[country],
        max_days_old=max_days_old,
        retrieved_at=datetime.now(
            timezone.utc
        ).isoformat(),
    )

    if (
        not settings.ADZUNA_APP_ID
        or not settings.ADZUNA_APP_KEY
    ):
        result.status = "failed"

        result.errors.append(
            "Missing Adzuna API credentials."
        )

        return result

    params = {
        "app_id": settings.ADZUNA_APP_ID,
        "app_key": settings.ADZUNA_APP_KEY,
        "what": query,
        "where": location,
        "results_per_page": results_per_page,
        "max_days_old": max_days_old,
    }

    seen_ids = set()
    seen_fingerprints = set()

    with httpx.Client(
        timeout=20.0,
        headers={
            "Accept": "application/json"
        },
    ) as client:

        for page in range(1, max_pages + 1):

            try:
                data = fetch_page(
                    client=client,
                    country=country,
                    page=page,
                    params=params,
                    result=result,
                )

            except JobSearchError as exc:

                result.errors.append(
                    f"Page {page}: {exc}"
                )

                result.status = (
                    "partial"
                    if result.pages_fetched
                    else "failed"
                )

                break

            result.pages_fetched += 1

            if page == 1:
                count = data.get("count")

                if (
                    isinstance(count, int)
                    and not isinstance(count, bool)
                    and count >= 0
                ):
                    result.total_matching_jobs = count

            raw_jobs = data["results"]

            if not raw_jobs:
                break

            result.raw_jobs_retrieved += len(
                raw_jobs
            )

            for raw_job in raw_jobs:

                try:
                    job = normalize_job(
                        raw_job,
                        country,
                    )

                except (
                    ValueError,
                    TypeError,
                    AttributeError,
                ):
                    result.invalid_records_skipped += 1
                    continue

                fingerprint = job_fingerprint(job)

                duplicate_id = (
                    job.job_id is not None
                    and job.job_id in seen_ids
                )

                duplicate_content = (
                    fingerprint is not None
                    and fingerprint in seen_fingerprints
                )

                if duplicate_id or duplicate_content:

                    result.duplicates_removed += 1

                    if job.job_id:
                        seen_ids.add(job.job_id)

                    if fingerprint:
                        seen_fingerprints.add(
                            fingerprint
                        )

                    continue

                if job.job_id:
                    seen_ids.add(job.job_id)

                if fingerprint:
                    seen_fingerprints.add(
                        fingerprint
                    )

                result.jobs.append(job)

            if len(raw_jobs) < results_per_page:
                break

            if (
                result.total_matching_jobs is not None
                and result.raw_jobs_retrieved
                >= result.total_matching_jobs
            ):
                break

    result.unique_jobs_retrieved = len(
        result.jobs
    )

    if result.invalid_records_skipped:

        result.errors.append(
            f"Skipped "
            f"{result.invalid_records_skipped} "
            f"invalid records."
        )

        if result.status == "success":
            result.status = "partial"

    return result
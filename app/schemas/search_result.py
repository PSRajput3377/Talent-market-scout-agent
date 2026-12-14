from typing import Literal

from pydantic import BaseModel, Field

from app.schemas.job_posting import JobPosting


class SearchResult(BaseModel):
    """Job search evidence and execution metadata."""

    query: str

    location: str

    country: str

    currency: str

    max_days_old: int

    retrieved_at: str

    total_matching_jobs: int | None = None

    raw_jobs_retrieved: int = 0

    unique_jobs_retrieved: int = 0

    duplicates_removed: int = 0

    invalid_records_skipped: int = 0

    pages_fetched: int = 0

    api_requests: int = 0

    relevance: dict[str, int] | None = None

    semantic_relevance: dict | None = None

    jobs: list[JobPosting] = Field(
        default_factory=list
    )

    status: Literal[
        "success",
        "partial",
        "failed",
    ] = "success"

    errors: list[str] = Field(
        default_factory=list
    )

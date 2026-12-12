from langchain_core.tools import tool

from pydantic import BaseModel, Field

from app.services.adzuna_client import (
    search_adzuna_jobs,
)


class JobSearchInput(BaseModel):
    """Input contract for the job search tool."""

    query: str = Field(
        min_length=1,
        description="Specific job role or search keywords.",
    )

    location: str = Field(
        min_length=1,
        description="Geographical hiring location.",
    )

    country: str = Field(
        description=(
            "Supported Adzuna country code, "
            "such as in, us or gb."
        ),
    )

    max_pages: int = Field(
        default=3,
        ge=1,
        le=10,
    )

    results_per_page: int = Field(
        default=20,
        ge=1,
        le=50,
    )

    max_days_old: int = Field(
        default=30,
        ge=1,
        le=90,
    )


@tool(args_schema=JobSearchInput)
def search_jobs(
    query: str,
    location: str,
    country: str,
    max_pages: int = 3,
    results_per_page: int = 20,
    max_days_old: int = 30,
) -> dict:
    """Retrieve real job postings and market evidence
    from Adzuna for a specific role and location.
    """

    result = search_adzuna_jobs(
        query=query,
        location=location,
        country=country,
        max_pages=max_pages,
        results_per_page=results_per_page,
        max_days_old=max_days_old,
    )

    return result.model_dump(mode="json")
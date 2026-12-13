from pydantic import BaseModel, Field


class JobPosting(BaseModel):
    """Provider-independent representation of a job posting."""

    job_id: str | None = None

    title: str

    company: str | None = None

    location: str | None = None

    description: str = ""

    salary_min: float | None = Field(
        default=None,
        gt=0,
    )

    salary_max: float | None = Field(
        default=None,
        gt=0,
    )

    salary_is_predicted: bool | None = None

    currency: str

    salary_period: str | None = None
    currency_source: str = "unspecified"
    salary_period_source: str = "unspecified"

    contract_type: str | None = None

    contract_time: str | None = None

    created_at: str | None = None

    source_url: str | None = None

    source: str = "adzuna"

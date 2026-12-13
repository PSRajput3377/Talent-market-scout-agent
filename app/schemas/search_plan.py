from pydantic import BaseModel, Field

from app.services.job_normalizer import (
    COUNTRY_CURRENCIES,
)


class SearchIntent(BaseModel):
    """LLM-generated search parameters."""

    title_variants: list[str] = Field(default_factory=list, max_length=5)

    query: str = Field(min_length=1)

    location: str = Field(min_length=1)

    country: str = Field(
        description=(
            "Two-letter country code for "
            "the geographical hiring market."
        )
    )


class SearchPlan(BaseModel):
    """Validated and bounded API search plan."""

    title_variants: list[str] = Field(default_factory=list, max_length=5)

    query: str

    location: str

    country: str

    currency: str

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

    target_sample_size: int = Field(
        default=30,
        ge=1,
    )

    broadening_round: int = Field(
        default=0,
        ge=0,
        le=2,
    )

    def tool_arguments(self) -> dict:
        return self.model_dump(
            include={
                "query",
                "location",
                "country",
                "max_pages",
                "results_per_page",
                "max_days_old",
            }
        )

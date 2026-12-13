from typing import Literal
from app.schemas.brief_enrichment import BriefEnrichment

from pydantic import BaseModel, Field

from app.schemas.combined_intelligence import (
    CombinedIntelligence,
)

from app.schemas.recommendations import (
    RecommendationAnalysis,
)

from app.schemas.hiring_outlook import (
    HiringOutlook,
)


class BriefHiringRequirements(BaseModel):

    original_request: str

    role: str

    location: str

    seniority: str | None = None

    work_mode: str | None = None

    requested_currency: str | None = None

    clarification_count: int = 0

    clarification_history: list[str] = Field(
        default_factory=list
    )


class ResearchMetadata(BaseModel):

    source: str = "Adzuna"

    query: str

    location: str

    country: str

    currency: str

    search_window_days: int

    retrieved_at: str

    total_matching_jobs: int | None = None

    raw_jobs_retrieved: int

    unique_jobs_retrieved: int

    duplicates_removed: int

    invalid_records_skipped: int

    api_requests: int

    broadening_count: int

    search_history: list[dict] = Field(
        default_factory=list
    )


class PostingReference(BaseModel):

    evidence_posting_id: str

    provider_job_id: str | None = None

    title: str

    company: str | None = None

    location: str | None = None

    source_url: str | None = None
    created_at: str | None = None


class TalentMarketBrief(BaseModel):

    schema_version: str = "1.0"

    enrichment: BriefEnrichment | None = None

    report_id: str

    generated_at: str

    title: str

    hiring_requirements: BriefHiringRequirements

    research: ResearchMetadata

    intelligence: CombinedIntelligence

    hiring_outlook: HiringOutlook

    recommendation_analysis: (
        RecommendationAnalysis | None
    ) = None

    evidence_registry: dict[str, dict]

    posting_references: list[PostingReference] = Field(
        default_factory=list
    )

    status: Literal[
        "complete",
        "partial",
        "insufficient_evidence",
    ]

    limitations: list[str] = Field(
        default_factory=list
    )

    run_notes: list[str] = Field(
        default_factory=list
    )

    errors: list[str] = Field(
        default_factory=list
    )

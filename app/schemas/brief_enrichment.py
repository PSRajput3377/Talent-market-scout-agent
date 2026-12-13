from typing import Literal
from pydantic import BaseModel, Field
from app.schemas.market_intelligence import EvidenceConfidence


class MarketInsight(BaseModel):
    finding: str
    confidence: EvidenceConfidence
    evidence_ids: list[str]


class PostingRecency(BaseModel):
    valid_count: int = Field(ge=0)
    unavailable_count: int = Field(ge=0)
    within_7_days: int = Field(ge=0)
    within_30_days: int = Field(ge=0)
    median_age_days: float | None = None
    confidence: EvidenceConfidence
    posting_ids: list[str]


class SalaryBand(BaseModel):
    lower: float | None = None
    upper: float | None = None
    currency: str
    period: str
    status: Literal['benchmark_only', 'unavailable']
    confidence: EvidenceConfidence
    evidence_ids: list[str]
    guidance: str


class HiringRecommendations(BaseModel):
    suggested_title: str
    title_confidence: EvidenceConfidence
    title_evidence_ids: list[str]
    salary_band: SalaryBand
    jd_skills: list[MarketInsight]


class BriefEnrichment(BaseModel):
    executive_summary: str
    insights: list[MarketInsight]
    recency: PostingRecency
    hiring_recommendations: HiringRecommendations
    assumptions: list[str]

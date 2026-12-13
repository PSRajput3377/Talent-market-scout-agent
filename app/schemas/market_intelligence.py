from typing import Literal

from pydantic import BaseModel, Field


ConfidenceLevel = Literal[
    "High",
    "Medium",
    "Low",
]


class EvidenceConfidence(BaseModel):
    level: ConfidenceLevel
    evidence_count: int = Field(ge=0)
    reason: str


class EmployerFrequency(BaseModel):
    company: str
    posting_count: int
    percentage: float


class DemandAnalysis(BaseModel):
    total_matching_jobs: int | None = None
    sample_size: int
    unique_employers: int
    known_employer_postings: int
    top_employers: list[EmployerFrequency]
    top_employer_share: float | None = None
    sample_coverage_rate: float | None = None
    search_window_days: int
    retrieved_at: str
    confidence: EvidenceConfidence


class ProvisionalSalaryBenchmark(BaseModel):
    currency: str
    period: str = "annual_assumed_unverified"
    count: int
    median_salary: float
    percentile_25: float | None = None
    percentile_75: float | None = None
    posting_ids: list[str]
    confidence: EvidenceConfidence
    assumption: str = "Adzuna amounts are treated as annual solely for exploratory research; period is unverified."


class SalaryAnalysis(BaseModel):
    provisional: ProvisionalSalaryBenchmark | None = None
    currency: str
    salary_period: str = "annual"
    sample_size: int
    disclosed_count: int
    predicted_count: int
    unknown_prediction_count: int
    missing_salary_count: int
    disclosure_rate: float
    comparable_count: int | None = None
    comparable_rate: float | None = None
    unknown_period_count: int = 0
    currency_mismatch_count: int = 0
    conversion_failure_count: int = 0
    salary_posting_ids: list[str] = Field(default_factory=list)

    median_salary: float | None = None
    percentile_25: float | None = None
    percentile_75: float | None = None
    interquartile_range: float | None = None
    minimum_salary: float | None = None
    maximum_salary: float | None = None

    methodology: str
    confidence: EvidenceConfidence


class MarketIntelligence(BaseModel):
    demand: DemandAnalysis
    salary: SalaryAnalysis
    limitations: list[str] = Field(
        default_factory=list
    )

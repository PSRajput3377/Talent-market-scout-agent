from pydantic import BaseModel, Field
from app.schemas.market_intelligence import EvidenceConfidence


class ExtractedSkill(BaseModel):
    name: str
    evidence: str = Field(
        description="Exact supporting phrase from the job description."
    )


class PostingSkills(BaseModel):
    posting_id: str
    skills: list[ExtractedSkill] = Field(
        default_factory=list
    )


class BatchSkillExtraction(BaseModel):
    postings: list[PostingSkills]


class SkillFrequency(BaseModel):
    skill: str
    posting_count: int = Field(ge=0)
    percentage: float = Field(ge=0, le=100)
    evidence_posting_ids: list[str]
    confidence: EvidenceConfidence | None = None


class SkillsAnalysis(BaseModel):
    total_postings: int
    eligible_postings: int
    analyzed_postings: int
    missing_description_count: int
    failed_postings: int

    batches_attempted: int
    batches_failed: int

    extraction_coverage: float
    top_skills: list[SkillFrequency]

    confidence: str
    confidence_reason: str

    errors: list[str] = Field(
        default_factory=list
    )

from typing import Literal
from pydantic import BaseModel, Field


class RelevanceDecision(BaseModel):
    posting_id: str
    classification: Literal['relevant', 'uncertain', 'irrelevant']
    evidence: str = Field(default='', max_length=500)
    reason: str = Field(min_length=1, max_length=500)


class RelevanceBatch(BaseModel):
    decisions: list[RelevanceDecision]


class RelevanceAudit(BaseModel):
    decisions: list[RelevanceDecision] = Field(default_factory=list)
    batches_attempted: int = 0
    batches_failed: int = 0
    candidates_skipped: int = 0
    errors: list[str] = Field(default_factory=list)

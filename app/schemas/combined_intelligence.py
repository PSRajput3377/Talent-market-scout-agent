from typing import Literal

from pydantic import BaseModel, Field

from app.schemas.market_intelligence import (
    MarketIntelligence,
)

from app.schemas.skills import SkillsAnalysis


class CombinedIntelligence(BaseModel):

    market: MarketIntelligence

    skills: SkillsAnalysis | None = None

    status: Literal[
        "complete",
        "partial",
        "insufficient_evidence",
    ]

    limitations: list[str] = Field(
        default_factory=list
    )
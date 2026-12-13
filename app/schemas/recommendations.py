from typing import Literal

from pydantic import BaseModel, Field


ConfidenceLevel = Literal[
    "High",
    "Medium",
    "Low",
]


class EvidenceReference(BaseModel):
    """Reference to a verified analytical observation."""

    evidence_id: str = Field(min_length=1)

    observation: str = Field(min_length=1)


class Recommendation(BaseModel):

    category: Literal[
        "Sourcing",
        "Compensation",
        "Skills",
        "Hiring Strategy",
    ]

    priority: Literal[
        "High",
        "Medium",
        "Low",
    ]

    action: str = Field(min_length=10)

    rationale: str = Field(min_length=10)

    evidence: list[EvidenceReference] = Field(
        min_length=1,
        max_length=5,
    )

    confidence: ConfidenceLevel


class RecommendationAnalysis(BaseModel):

    executive_summary: str = Field(
        min_length=20
    )

    recommendations: list[Recommendation] = Field(
        min_length=1,
        max_length=6,
    )

    caveats: list[str] = Field(
        default_factory=list
    )

    rejected_count: int = Field(
        default=0,
        ge=0,
    )

    rejection_reasons: list[str] = Field(default_factory=list)

    generation_method: Literal[
        "ai",
        "deterministic_fallback",
    ] = "ai"

    fallback_reason: str | None = None

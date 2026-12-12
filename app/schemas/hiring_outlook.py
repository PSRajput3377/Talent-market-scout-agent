from typing import Literal

from pydantic import BaseModel, Field


class HiringOutlook(BaseModel):

    classification: Literal[
        "Favourable",
        "Competitive",
        "Hard to fill",
    ]

    confidence: Literal[
        "High",
        "Medium",
        "Low",
    ]

    assessment_type: Literal[
        "directional"
    ] = "directional"

    rationale: str

    evidence_ids: list[str] = Field(
        default_factory=list
    )

    limitations: list[str] = Field(
        default_factory=list
    )

    candidate_supply_available: bool = False
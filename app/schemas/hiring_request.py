from pydantic import BaseModel, Field


class HiringRequest(BaseModel):

    role: str | None = Field(
        default=None,
        description=(
            "One specific job role. "
            "Null if missing or ambiguous."
        ),
    )

    location: str | None = Field(
        default=None,
        description=(
            "A meaningful geographical hiring location. "
            "Null if missing or invalid."
        ),
    )

    seniority: str | None = Field(
        default=None,
        description="Requested seniority, if specified.",
    )

    work_mode: str | None = Field(
        default=None,
        description="Remote, hybrid or onsite, if specified.",
    )

    currency: str | None = Field(
        default=None,
        description="Requested currency, if specified.",
    )

    needs_clarification: bool = Field(
        description=(
            "Whether additional human input is required."
        ),
    )

    clarification_questions: list[str] = Field(
        default_factory=list,
        max_length=3,
        description=(
            "Focused questions to resolve missing "
            "or ambiguous hiring requirements."
        ),
    )
from typing import TypedDict, NotRequired

from app.schemas.search_plan import SearchPlan
from app.schemas.search_result import SearchResult
from app.schemas.market_intelligence import (
    MarketIntelligence,
)

from app.schemas.skills import SkillsAnalysis

from app.schemas.combined_intelligence import (
    CombinedIntelligence,
)
from app.schemas.talent_market_brief import (
    TalentMarketBrief,
)

class AgentState(TypedDict):

    # Original request
    user_request: str

    # Validated hiring requirements
    role: NotRequired[str | None]
    location: NotRequired[str | None]
    seniority: NotRequired[str | None]
    work_mode: NotRequired[str | None]
    currency: NotRequired[str | None]

    # Human-in-the-loop
    needs_clarification: NotRequired[bool]
    clarification_questions: NotRequired[list[str]]
    clarification_answers: NotRequired[list[str]]
    pending_fields: NotRequired[list[str]]
    clarification_count: NotRequired[int]

    # Market research
    search_plan: NotRequired[SearchPlan]
    search_result: NotRequired[SearchResult]
    search_history: NotRequired[list[dict]]

    broadening_count: NotRequired[int]
    evidence_sufficient: NotRequired[bool]

    # Execution tracking
    status: NotRequired[str]
    errors: NotRequired[list[str]]
    run_notes: NotRequired[list[str]]
    market_intelligence: NotRequired[
        MarketIntelligence | None
    ]

    skills_analysis: NotRequired[
        SkillsAnalysis | None
    ]

    combined_intelligence: NotRequired[
        CombinedIntelligence | None
    ]
    talent_market_brief: NotRequired[
        TalentMarketBrief | None
    ]
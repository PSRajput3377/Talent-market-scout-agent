import json

from langchain_core.messages import (
    SystemMessage,
    HumanMessage,
)

from app.services.llm import get_llm

from app.schemas.search_plan import (
    SearchIntent,
    SearchPlan,
)

from app.prompts.search_planning import (
    SEARCH_PLANNING_PROMPT,
)

from app.services.job_normalizer import (
    COUNTRY_CURRENCIES,
)


def create_search_plan(
    role: str,
    location: str,
    seniority: str | None = None,
    work_mode: str | None = None,
) -> SearchPlan:

    structured_llm = get_llm().with_structured_output(
        SearchIntent
    )

    requirements = {
        "role": role,
        "location": location,
        "seniority": seniority,
        "work_mode": work_mode,
    }

    intent = structured_llm.invoke([
        SystemMessage(
            content=SEARCH_PLANNING_PROMPT
        ),
        HumanMessage(
            content=json.dumps(requirements)
        ),
    ])

    if not isinstance(intent, SearchIntent):
        raise ValueError("Invalid search intent.")

    country = intent.country.strip().lower()

    if country not in COUNTRY_CURRENCIES:
        raise ValueError(
            "Hiring country is not supported."
        )

    query = intent.query.strip()

    if not query:
        raise ValueError("Empty search query.")

    return SearchPlan(
        title_variants=list(dict.fromkeys(
            v.strip() for v in intent.title_variants if v.strip()
        )),
        query=query,
        location=location.strip(),
        country=country,
        currency=COUNTRY_CURRENCIES[country],
        max_pages=3,
        results_per_page=20,
        max_days_old=30,
        target_sample_size=30,
    )


def broaden_search_plan(
    plan: SearchPlan,
) -> SearchPlan:
    """Expand the time window without changing
    the requested role or geographical market.
    """

    if plan.broadening_round >= 2:
        raise ValueError(
            "Search broadening limit reached."
        )

    next_round = plan.broadening_round + 1

    return plan.model_copy(
        update={
            "broadening_round": next_round,
            "max_days_old": (
                60 if next_round == 1 else 90
            ),
        }
    )

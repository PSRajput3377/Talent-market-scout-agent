import json

from langchain_core.messages import (
    SystemMessage,
    HumanMessage,
)

from app.services.llm import get_llm

from app.schemas.skills import (
    BatchSkillExtraction,
)

from app.prompts.skill_extraction import (
    SKILL_EXTRACTION_SYSTEM_PROMPT,
)


def extract_skill_batch(
    postings: list[dict],
) -> BatchSkillExtraction:

    if not postings:
        return BatchSkillExtraction(
            postings=[]
        )

    llm = get_llm()

    structured_llm = llm.with_structured_output(
        BatchSkillExtraction
    )

    messages = [
        SystemMessage(
            content=SKILL_EXTRACTION_SYSTEM_PROMPT
        ),
        HumanMessage(
            content=json.dumps(
                postings,
                ensure_ascii=False,
            )
        ),
    ]

    result = structured_llm.invoke(messages)

    if result is None:
        raise ValueError(
            "Gemini returned no structured skill output."
        )

    return BatchSkillExtraction.model_validate(
        result
    )
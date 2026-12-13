import re

from app.schemas.search_result import SearchResult


def tokens(text: str) -> list[str]:
    return re.findall(r"[\w+#]+", text.casefold())


def contains_phrase(text: list[str], phrase: list[str]) -> bool:
    return bool(phrase) and any(
        text[i:i + len(phrase)] == phrase
        for i in range(len(text) - len(phrase) + 1)
    )


def classify_title(title: str, role: str, variants: list[str],
                   seniority: str | None = None) -> str:
    words = tokens(title)
    role_words = tokens(role)
    phrases = [role_words, *(tokens(v) for v in variants)]
    # Explicit seniority is conservative: unknown levels are uncertain.
    if seniority and not contains_phrase(words, tokens(seniority)):
        return "uncertain"
    modifiers = {"senior", "junior", "sr", "jr", "lead", "principal",
                 "staff", "associate", "entry", "level", "i", "ii", "iii",
                 "iv", "intern", "internship", "remote", "hybrid"}
    core = [w for w in words if w not in modifiers]
    for phrase in phrases:
        if phrase and (words == phrase or core == phrase):
            return "relevant"
    if any(contains_phrase(words, phrase) for phrase in phrases):
        return "uncertain"
    if set(words) & set(role_words):
        return "uncertain"
    return "irrelevant"


def filter_relevance(result: SearchResult, role: str, variants: list[str],
                     seniority: str | None = None) -> SearchResult:
    if result.status == "failed" or result.relevance is not None:
        return result
    counts = {"collected": len(result.jobs), "relevant": 0,
              "uncertain": 0, "irrelevant": 0}
    retained = []
    for job in result.jobs:
        category = classify_title(job.title, role, variants, seniority)
        counts[category] += 1
        if category == "relevant":
            retained.append(job)
    return result.model_copy(update={"jobs": retained,
        "unique_jobs_retrieved": len(retained), "relevance": counts})

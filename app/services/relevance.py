import re
from collections import Counter
import unicodedata

from app.schemas.search_result import SearchResult


def tokens(text: str) -> list[str]:
    return re.findall(r"[^\W_]+(?:[+#]+)?", unicodedata.normalize("NFKC", text).casefold())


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
    # Preserve explicit seniority and do not equate internships with regular roles.
    aliases = {"sr": "senior", "jr": "junior"}
    normalized = [aliases.get(w, w) for w in words]
    requested = [aliases.get(w, w) for w in tokens(seniority or "")]
    if requested and not contains_phrase(normalized, requested):
        return "uncertain"
    if {"intern", "internship", "trainee"} & set(words) and not (
        {"intern", "internship", "trainee"} & set(role_words + requested)
    ):
        return "uncertain"
    modifiers = {"senior", "junior", "sr", "jr", "lead", "principal",
                 "staff", "associate", "entry", "level", "i", "ii", "iii",
                 "iv", "remote", "hybrid", "onsite"}

    def core(items: list[str]) -> list[str]:
        return [w for w in items if w not in modifiers
                and not re.fullmatch(r"id[0-9]+", w)]

    for phrase in phrases:
        if not phrase:
            continue
        if words == phrase or core(words) == phrase:
            return "relevant"
        # Reordering equivalent tokens is safe only when all tokens match.
        # Never accept a generic model variant that drops requested role tokens
        # solely on the strength of this new normalization rule.
        if (set(core(role_words)) <= set(core(phrase))
                and core(phrase) and Counter(core(words)) == Counter(core(phrase))):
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

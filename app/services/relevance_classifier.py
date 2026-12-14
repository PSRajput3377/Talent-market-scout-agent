import json
from collections import Counter
from collections.abc import Callable

from app.schemas.job_posting import JobPosting
from app.schemas.relevance import RelevanceAudit, RelevanceBatch, RelevanceDecision
from app.prompts.relevance import RELEVANCE_SYSTEM_PROMPT
from app.services.relevance import tokens, contains_phrase

BATCH_SIZE = 10
MAX_BATCHES = 3
DESCRIPTION_LIMIT = 1500


def classify_batch(role: str, seniority: str | None, postings: list[dict]) -> RelevanceBatch:
    # Lazy imports allow offline validation without initializing a model client.
    from langchain_core.messages import SystemMessage, HumanMessage
    from app.services.llm import get_llm

    model = get_llm().with_structured_output(RelevanceBatch)
    result = model.invoke([
        SystemMessage(content=RELEVANCE_SYSTEM_PROMPT),
        HumanMessage(content=json.dumps({'role': role, 'seniority': seniority,
                                         'postings': postings}, ensure_ascii=False)),
    ])
    return RelevanceBatch.model_validate(result)


def evaluate_candidates(
    jobs: list[JobPosting], role: str, seniority: str | None = None,
    *, batch_size: int = BATCH_SIZE, max_batches: int = MAX_BATCHES,
    classifier: Callable = classify_batch,
    target_location: str | None = None,
) -> RelevanceAudit:
    """Evaluate preselected candidates in input order; never mutate postings."""
    if not 1 <= batch_size <= BATCH_SIZE or not 0 <= max_batches <= MAX_BATCHES:
        raise ValueError('Invalid semantic classification budget')
    audit = RelevanceAudit()
    payload = [{'posting_id': f'job_{i}', 'title': job.title,
                'description': job.description[:DESCRIPTION_LIMIT],
                'location': job.location, 'target_location': target_location}
               for i, job in enumerate(jobs)]
    limit = batch_size * max_batches
    audit.candidates_skipped = max(0, len(payload) - limit)
    aliases = {'sr': 'senior', 'jr': 'junior'}
    requested = [aliases.get(w, w) for w in tokens(seniority or '')]
    for start in range(0, min(len(payload), limit), batch_size):
        batch = payload[start:start + batch_size]
        audit.batches_attempted += 1
        try:
            result = RelevanceBatch.model_validate(classifier(role, seniority, batch))
        except Exception as exc:
            audit.batches_failed += 1
            audit.errors.append(f'batch_{start}: {type(exc).__name__}')
            continue
        by_id = {p['posting_id']: p for p in batch}
        counts = Counter(d.posting_id for d in result.decisions)
        for pid in by_id:
            if counts[pid] != 1:
                audit.errors.append(f'{pid}: missing or duplicate decision')
        for decision in result.decisions:
            pid = decision.posting_id
            if pid not in by_id:
                audit.errors.append('unexpected posting ID')
                continue
            if counts[pid] != 1:
                continue
            posting = by_id[pid]
            if decision.classification == 'relevant':
                evidence = decision.evidence.strip()
                title = [aliases.get(w, w) for w in tokens(posting['title'])]
                internship = {'intern', 'internship', 'trainee'}
                core_evidence = decision.core_evidence.strip()
                if (decision.occupation_match != 'yes'
                    or decision.core_requirements_match != 'yes'
                    or decision.location_match == 'no'
                    or decision.employment_match == 'no'
                    or not core_evidence
                    or not any(core_evidence.casefold() in posting[k].casefold() for k in ('title', 'description'))
                    or not evidence or not any(evidence.casefold() in posting[k].casefold()
                                            for k in ('title', 'description'))
                    or (requested and not contains_phrase(title, requested))
                    or (internship & set(title) and not internship & set(tokens(role) + requested))):
                    audit.errors.append(f'{pid}: unsupported relevance decision')
                    continue
            audit.decisions.append(decision)
    return audit

from collections import Counter

from app.schemas.search_result import SearchResult
from app.services.relevance import classify_title, tokens
from app.services.relevance_classifier import evaluate_candidates, DESCRIPTION_LIMIT


def filter_hybrid_relevance(result: SearchResult, role: str, variants: list[str],
                            seniority: str | None = None) -> SearchResult:
    """Preserve title matches; review ranked excluded postings within budget."""
    if result.status == 'failed' or result.relevance is not None:
        return result
    categories = [classify_title(j.title, role, variants, seniority) for j in result.jobs]
    original_categories = categories.copy()
    initial = Counter(categories)
    role_words = set(tokens(role))
    candidates = []
    for i, job in enumerate(result.jobs):
        if categories[i] == 'relevant' or not job.description.strip():
            continue
        title_words = set(tokens(job.title))
        description_words = set(tokens(job.description[:DESCRIPTION_LIMIT]))
        overlap = role_words & (title_words | description_words)
        if overlap:
            score = (len(overlap), len(role_words & title_words),
                     len(role_words & description_words), categories[i] == 'uncertain')
            candidates.append((score, i))
    indices = [i for _, i in sorted(candidates, key=lambda x: x[0], reverse=True)]
    audit = evaluate_candidates([result.jobs[i] for i in indices], role, seniority, target_location=result.location)
    promoted = 0
    decisions = []
    for decision in audit.decisions:
        index = indices[int(decision.posting_id.removeprefix('job_'))]
        if decision.classification == 'relevant':
            categories[index] = 'relevant'
            promoted += 1
        # Keep attempt-local IDs separate from final report posting IDs.
        decisions.append({'candidate_id': decision.posting_id, 'raw_index': index,
                          'classification': decision.classification,
                          'evidence': decision.evidence, 'core_evidence': decision.core_evidence,
                          'reason': decision.reason,
                          'occupation_match': decision.occupation_match,
                          'core_requirements_match': decision.core_requirements_match,
                          'location_match': decision.location_match,
                          'employment_match': decision.employment_match})
    by_index = {d['raw_index']: d for d in decisions}
    provenance = [{'raw_index': i, 'deterministic_classification': original_categories[i],
                   'semantic_classification': by_index.get(i, {}).get('classification'),
                   'final_classification': category,
                   'decision_source': 'semantic' if category == 'relevant' and original_categories[i] != 'relevant' else 'deterministic'}
                  for i, category in enumerate(categories)]
    counts = Counter(categories)
    retained = [job for job, category in zip(result.jobs, categories) if category == 'relevant']
    metadata = {'deterministic_relevant': initial['relevant'], 'promoted': promoted,
                'eligible_candidates': len(indices), 'not_screened': len(result.jobs)-initial['relevant']-len(indices),
                'batches_attempted': audit.batches_attempted, 'batches_failed': audit.batches_failed,
                'candidates_skipped': audit.candidates_skipped, 'errors': audit.errors,
                'decisions': decisions, 'posting_decisions': provenance}
    return result.model_copy(update={'jobs': retained, 'unique_jobs_retrieved': len(retained),
        'relevance': {'collected': len(result.jobs), **{k: counts[k] for k in ('relevant','uncertain','irrelevant')}},
        'semantic_relevance': metadata})

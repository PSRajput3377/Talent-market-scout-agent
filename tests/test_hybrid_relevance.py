from app.schemas.job_posting import JobPosting
from app.schemas.search_result import SearchResult
from app.schemas.relevance import RelevanceAudit, RelevanceDecision
from app.services import hybrid_relevance as hybrid


def sample():
    return SearchResult(query='Python Developer', location='Hyderabad', country='in',
        currency='INR', max_days_old=30, retrieved_at='2026-01-01',
        jobs=[JobPosting(title=t, description=d, currency='INR') for t,d in [
            ('Python Developer','Build apps'), ('Consultant','Develop Python APIs'),
            ('Sales Executive','Sell products')]], unique_jobs_retrieved=3)


def test_promote_description_candidate(monkeypatch):
    def evaluate(jobs, role, seniority, **kwargs):
        assert [j.title for j in jobs] == ['Consultant']
        return RelevanceAudit(decisions=[RelevanceDecision(posting_id='job_0',
            classification='relevant', evidence='Develop Python APIs', reason='Development')], batches_attempted=1)
    monkeypatch.setattr(hybrid, 'evaluate_candidates', evaluate)
    original = sample()
    result = hybrid.filter_hybrid_relevance(original, 'Python Developer', [])
    assert [j.title for j in result.jobs] == ['Python Developer','Consultant']
    assert result.relevance == {'collected':3,'relevant':2,'uncertain':0,'irrelevant':1}
    assert result.semantic_relevance['promoted'] == 1
    assert result.semantic_relevance['posting_decisions'][1]['decision_source'] == 'semantic'
    assert result.semantic_relevance['decisions'][0]['evidence'] == 'Develop Python APIs'
    assert len(original.jobs) == 3
    assert SearchResult.model_validate_json(result.model_dump_json()).semantic_relevance == result.semantic_relevance


def test_failed_batch_preserves_matches(monkeypatch):
    monkeypatch.setattr(hybrid, 'evaluate_candidates', lambda *a, **kw: RelevanceAudit(batches_attempted=1,batches_failed=1,errors=['failure']))
    result = hybrid.filter_hybrid_relevance(sample(), 'Python Developer', [])
    assert result.unique_jobs_retrieved == 1
    assert result.semantic_relevance['batches_failed'] == 1
    assert hybrid.filter_hybrid_relevance(result, 'Python Developer', []) is result


def test_failed_search_unchanged():
    result = sample().model_copy(update={'status':'failed'})
    assert hybrid.filter_hybrid_relevance(result, 'Python Developer', []) is result

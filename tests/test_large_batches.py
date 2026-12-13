"""Verify large-sample batching without external API or model calls."""
from app.schemas.job_posting import JobPosting
from app.schemas.search_result import SearchResult
from app.services.skills_analyzer import analyze_skills


def make_result():
    jobs = [JobPosting(title='Data Analyst', currency='INR',
                       description='Python and SQL' if i % 2 == 0 else 'Python')
            for i in range(251)]
    return SearchResult(query='Data Analyst', location='Bangalore', country='in',
                        currency='INR', max_days_old=30,
                        retrieved_at='2026-12-12T00:00:00Z',
                        unique_jobs_retrieved=len(jobs), jobs=jobs)


def extract(batch):
    return {'postings': [{'posting_id': item['posting_id'], 'skills': [
        {'name': name, 'evidence': name} for name in ('Python', 'SQL')
        if name in item['description']]} for item in batch]}


def test_large_sample_batches_and_merges():
    batches = []

    def recorder(batch):
        batches.append([item['posting_id'] for item in batch])
        return extract(batch)

    analysis = analyze_skills(make_result(), extractor=recorder)
    assert [len(batch) for batch in batches] == [10] * 25 + [1]
    assert [pid for batch in batches for pid in batch] == [f'job_{i}' for i in range(1, 252)]
    assert analysis.batches_attempted == 26
    assert analysis.batches_failed == 0
    assert analysis.analyzed_postings == 251
    assert analysis.extraction_coverage == 100
    skills = {skill.skill: skill for skill in analysis.top_skills}
    assert skills['Python'].posting_count == 251
    assert skills['Python'].percentage == 100
    assert skills['SQL'].posting_count == 126
    assert skills['SQL'].percentage == round(126 / 251 * 100, 2)
    assert skills['SQL'].evidence_posting_ids == [f'job_{i}' for i in range(1, 252, 2)]


def test_large_sample_recovers_after_failed_batch():
    def intermittent(batch):
        if batch[0]['posting_id'] == 'job_101':
            raise TimeoutError('Simulated model timeout')
        return extract(batch)

    analysis = analyze_skills(make_result(), extractor=intermittent)
    assert analysis.batches_attempted == 26
    assert analysis.batches_failed == 1
    assert analysis.analyzed_postings == 241
    assert analysis.failed_postings == 10
    assert analysis.extraction_coverage == round(241 / 251 * 100, 2)
    skills = {skill.skill: skill for skill in analysis.top_skills}
    assert skills['Python'].posting_count == 241
    assert skills['SQL'].posting_count == 121
    assert 'job_251' in skills['Python'].evidence_posting_ids
    assert not set(skills['Python'].evidence_posting_ids) & {f'job_{i}' for i in range(101, 111)}
    assert analysis.errors

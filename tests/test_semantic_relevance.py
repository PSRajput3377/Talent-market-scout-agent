import pytest
from app.schemas.job_posting import JobPosting
from app.services.relevance_classifier import evaluate_candidates


def job(title='Backend Engineer', description='Build Python APIs'):
    return JobPosting(title=title, description=description, currency='INR')


def decision(pid='job_0', evidence='Build Python APIs', classification='relevant'):
    return dict(posting_id=pid, evidence=evidence, classification=classification, reason='Role assessment', occupation_match='yes', core_requirements_match='yes', core_evidence=evidence)


def run(jobs, decisions, **kwargs):
    return evaluate_candidates(jobs, 'Python Developer', classifier=lambda *a: {'decisions': decisions}, **kwargs)


def test_valid():
    assert len(run([job()], [decision()]).decisions) == 1


@pytest.mark.parametrize('evidence', ['', 'invented', 'Python APIs extra'])
def test_invalid_evidence(evidence):
    assert not run([job()], [decision(evidence=evidence)]).decisions


def test_duplicate():
    assert not run([job()], [decision(), decision()]).decisions


def test_unknown():
    assert not run([job()], [decision('job_99')]).decisions


def test_missing():
    assert run([job()], []).errors


def test_seniority():
    assert not run([job('Junior Engineer')], [decision()], seniority='Senior').decisions


def test_internship():
    assert not run([job('Python Developer Intern')], [decision()]).decisions


def test_uncertain():
    assert run([job()], [decision(classification='uncertain')]).decisions[0].classification == 'uncertain'


def test_budget():
    calls = []
    def model(*args):
        calls.append(args[-1])
        return {'decisions': []}
    audit = evaluate_candidates([job()] * 35, 'Python Developer', classifier=model)
    assert len(calls) == 3 and audit.candidates_skipped == 5


def test_failure():
    def model(*args):
        raise RuntimeError('secret')
    audit = evaluate_candidates([job()], 'Python Developer', classifier=model)
    assert audit.batches_failed == 1 and 'secret' not in str(audit.errors)


def test_truncated_evidence():
    assert not run([job(description='x'*1500+'Build Python APIs')], [decision()]).decisions


def test_invalid_budget():
    with pytest.raises(ValueError):
        run([], [], max_batches=4)


def test_malformed():
    audit = evaluate_candidates([job()], 'Python Developer', classifier=lambda *a: {'decisions': 'bad'})
    assert audit.batches_failed == 1


@pytest.mark.parametrize('field,value', [('occupation_match','no'), ('occupation_match','unknown'), ('core_requirements_match','no'), ('core_requirements_match','unknown'), ('location_match','no'), ('employment_match','no'), ('core_evidence','invented'), ('core_evidence','')])
def test_quality_gate(field, value):
    d = decision()
    d[field] = value
    assert not run([job()], [d]).decisions

def test_location_context():
    def model(role, seniority, postings):
        assert postings[0]['target_location'] == 'Mumbai'
        assert postings[0]['location'] == 'Pune'
        return {'decisions': []}
    evaluate_candidates([job().model_copy(update={'location':'Pune'})], 'Developer', target_location='Mumbai', classifier=model)

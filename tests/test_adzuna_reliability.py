"""Offline HTTP failure and retry regression tests."""
import httpx
import pytest

from app.services import adzuna_client as api


@pytest.fixture
def simulate(monkeypatch):
    real_client = httpx.Client
    monkeypatch.setattr(api.settings, 'ADZUNA_APP_ID', 'test-id')
    monkeypatch.setattr(api.settings, 'ADZUNA_APP_KEY', 'test-key')
    delays = []
    monkeypatch.setattr(api.time, 'sleep', delays.append)

    def install(*events):
        pending = iter(events)
        def handler(request):
            event = next(pending)
            if event == 'timeout':
                raise httpx.ReadTimeout('test-key', request=request)
            return httpx.Response(request=request, **event)
        monkeypatch.setattr(api.httpx, 'Client', lambda **kwargs: real_client(
            transport=httpx.MockTransport(handler), **kwargs))
        return delays
    return install


def search(**kwargs):
    return api.search_adzuna_jobs('Data Analyst', 'Bangalore', 'in', **kwargs)


def success():
    return {'status_code': 200, 'json': {'count': 2, 'results': [
        {'id': '1', 'title': 'Data Analyst', 'description': 'SQL',
         'company': {'display_name': 'Example'},
         'location': {'display_name': 'Bangalore'}}]}}


@pytest.mark.parametrize('failure', [429, 500, 502, 503, 504])
def test_retryable_status_recovers(simulate, failure):
    delays = simulate({'status_code': failure}, success())
    result = search()
    assert result.status == 'success'
    assert result.api_requests == 2
    assert result.unique_jobs_retrieved == 1
    assert delays == [1]


def test_retry_after_respected(simulate):
    delays = simulate({'status_code': 429, 'headers': {'Retry-After': '5'}}, success())
    assert search().status == 'success'
    assert delays == [5]


def test_retry_after_excessive_stops(simulate):
    delays = simulate({'status_code': 429, 'headers': {'Retry-After': '60'}})
    result = search()
    assert result.status == 'failed'
    assert result.api_requests == 1
    assert not delays


def test_timeout_exhaustion(simulate):
    delays = simulate('timeout', 'timeout', 'timeout')
    result = search()
    assert result.status == 'failed'
    assert result.api_requests == 3
    assert result.total_matching_jobs is None
    assert delays == [1, 2]
    assert 'test-key' not in str(result.errors)


def test_timeout_recovery(simulate):
    delays = simulate('timeout', success())
    assert search().status == 'success'
    assert delays == [1]


@pytest.mark.parametrize('response', [
    {'status_code': 401},
    {'status_code': 200, 'content': b'not json'},
    {'status_code': 200, 'json': {'results': None}},
])
def test_nonretryable_failure(simulate, response):
    delays = simulate(response)
    result = search()
    assert result.status == 'failed'
    assert result.api_requests == 1
    assert result.errors
    assert not delays


def test_later_page_failure_preserves_evidence(simulate):
    simulate(success(), {'status_code': 403})
    result = search(results_per_page=1)
    assert result.status == 'partial'
    assert result.pages_fetched == 1
    assert result.api_requests == 2
    assert result.unique_jobs_retrieved == 1
    assert result.total_matching_jobs == 2
    assert result.errors

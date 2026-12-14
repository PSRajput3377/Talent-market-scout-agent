import json
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

import pytest
import streamlit as st
from langgraph.types import Command
from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parents[1]
APP_PATH = ROOT / 'streamlit_app.py'


@pytest.fixture
def clear_report():
    return json.loads((ROOT / 'samples/clear_request/report.json').read_text(encoding='utf-8'))


@pytest.fixture
def ambiguous_report():
    return json.loads((ROOT / 'samples/ambiguous_request/report.json').read_text(encoding='utf-8'))


def launch_app():
    app = AppTest.from_file(str(APP_PATH), default_timeout=30)
    app.run()
    assert not app.exception
    return app


def click_button(app, label):
    next(button for button in app.button if button.label == label).click().run()
    assert not app.exception


def submit_request(app, request):
    app.text_area[0].set_value(request)
    click_button(app, 'Analyze talent market')


def mock_graph(monkeypatch, *results):
    graph = Mock()
    graph.invoke.side_effect = list(results)
    factory = Mock(return_value=graph)
    monkeypatch.setattr('app.graph.workflow.build_graph', factory)
    return graph, factory


def test_application_launches_in_dark_mode():
    app = launch_app()
    assert app.session_state['phase'] == 'idle'
    assert app.session_state['light_mode'] is False
    assert app.session_state['thread_id']
    assert len(app.text_area) == 1


def test_empty_request_does_not_execute_graph(monkeypatch):
    graph, factory = mock_graph(monkeypatch)
    app = launch_app()
    submit_request(app, '   ')
    assert app.session_state['phase'] == 'idle'
    assert app.warning
    factory.assert_not_called()
    graph.invoke.assert_not_called()


def test_new_research_creates_new_thread():
    app = launch_app()
    previous_thread = app.session_state['thread_id']
    click_button(app, '＋ New research')
    assert app.session_state['thread_id'] != previous_thread
    assert app.session_state['phase'] == 'idle'
    assert app.session_state['result'] is None
    assert app.session_state['graph'] is None


def test_theme_toggle_preserves_thread():
    app = launch_app()
    thread_id = app.session_state['thread_id']
    app.toggle[0].set_value(True).run()
    assert not app.exception
    assert app.session_state['light_mode'] is True
    assert app.session_state['thread_id'] == thread_id
    app.toggle[0].set_value(False).run()
    assert not app.exception
    assert app.session_state['light_mode'] is False
    assert app.session_state['thread_id'] == thread_id


def test_clear_request_renders_dashboard(monkeypatch, clear_report):
    graph, factory = mock_graph(monkeypatch, {'talent_market_brief': clear_report, 'status': 'brief_ready'})
    app = launch_app()
    submit_request(app, 'Data Analyst, Bangalore')
    assert app.session_state['phase'] == 'complete'
    assert [tab.label for tab in app.tabs] == ['Overview', 'Demand', 'Compensation', 'Skills', 'Recommendations', 'Evidence']
    assert len(app.metric) >= 4
    factory.assert_called_once()
    graph.invoke.assert_called_once()
    assert graph.invoke.call_args.args[0] == {'user_request': 'Data Analyst, Bangalore'}


def test_dashboard_charts_render(monkeypatch, clear_report):
    mock_graph(monkeypatch, {'talent_market_brief': clear_report})
    original = st.altair_chart
    specs = []

    def record_chart(chart, *args, **kwargs):
        spec = chart.to_dict(validate=True)
        result = original(chart, *args, **kwargs)
        specs.append(spec)
        return result

    monkeypatch.setattr(st, 'altair_chart', record_chart)
    app = launch_app()
    submit_request(app, 'Data Analyst, Bangalore')
    assert not app.exception
    assert len(specs) >= 4
    pairs = [(spec['encoding']['y']['field'], spec['encoding']['x']['field']) for spec in specs]
    assert pairs.count(('Skill', 'Postings')) >= 2
    assert ('Employer', 'Postings') in pairs
    assert ('Window', 'Relevant postings') in pairs
    for spec in specs:
        assert spec['encoding']['x']['type'] == 'quantitative'
        assert spec['encoding']['y']['type'] == 'nominal'
        assert all('type' in field for field in spec['encoding']['tooltip'])


def test_theme_switch_preserves_completed_report(monkeypatch, clear_report):
    graph, factory = mock_graph(monkeypatch, {'talent_market_brief': clear_report})
    app = launch_app()
    submit_request(app, 'Data Analyst, Bangalore')
    thread_id = app.session_state['thread_id']
    report_id = clear_report['report_id']
    app.toggle[0].set_value(True).run()
    assert not app.exception
    assert app.session_state['light_mode'] is True
    assert app.session_state['thread_id'] == thread_id
    assert app.session_state['result']['talent_market_brief']['report_id'] == report_id
    app.toggle[0].set_value(False).run()
    assert not app.exception
    assert app.session_state['phase'] == 'complete'
    factory.assert_called_once()
    graph.invoke.assert_called_once()


def test_clarification_resumes_same_thread(monkeypatch, ambiguous_report):
    interruption = SimpleNamespace(value={'questions': ['What type of engineer are you hiring?'], 'fields': ['role']})
    graph, factory = mock_graph(monkeypatch, {'__interrupt__': [interruption], 'clarification_count': 0}, {'talent_market_brief': ambiguous_report, 'status': 'brief_ready'})
    app = launch_app()
    submit_request(app, 'Engineer, Texas')
    assert app.session_state['phase'] == 'clarification'
    thread_id = app.session_state['thread_id']
    app.text_input[0].set_value('Software Engineer')
    click_button(app, 'Resume research')
    assert app.session_state['phase'] == 'complete'
    assert app.session_state['thread_id'] == thread_id
    assert graph.invoke.call_count == 2
    initial_call, resume_call = graph.invoke.call_args_list
    assert initial_call.kwargs['config'] == resume_call.kwargs['config']
    command = resume_call.args[0]
    assert isinstance(command, Command)
    assert command.resume == {'role': 'Software Engineer'}
    factory.assert_called_once()


def test_empty_clarification_does_not_resume(monkeypatch):
    interruption = SimpleNamespace(value={'questions': ['Which engineering role?'], 'fields': ['role']})
    graph, _ = mock_graph(monkeypatch, {'__interrupt__': [interruption], 'clarification_count': 0})
    app = launch_app()
    submit_request(app, 'Engineer, Texas')
    click_button(app, 'Resume research')
    assert app.session_state['phase'] == 'clarification'
    assert graph.invoke.call_count == 1
    assert app.warning


def test_failed_graph_displays_error(monkeypatch):
    mock_graph(monkeypatch, {'status': 'research_failed', 'errors': ['Search unavailable']})
    app = launch_app()
    submit_request(app, 'Data Analyst, Bangalore')
    assert app.session_state['phase'] == 'failed'
    assert app.error
    assert not app.exception


def test_exception_does_not_expose_raw_message(monkeypatch):
    graph = Mock()
    graph.invoke.side_effect = RuntimeError('private-test-credential')
    monkeypatch.setattr('app.graph.workflow.build_graph', Mock(return_value=graph))
    app = launch_app()
    submit_request(app, 'Data Analyst, Bangalore')
    assert app.session_state['phase'] == 'failed'
    assert app.session_state['execution_error'] == 'RuntimeError'
    assert 'private-test-credential' not in str(app.error)
    assert not app.exception


def test_independent_sessions_have_distinct_threads():
    first = launch_app()
    second = launch_app()
    assert first.session_state['thread_id'] != second.session_state['thread_id']
    first.toggle[0].set_value(True).run()
    assert first.session_state['light_mode'] is True
    assert second.session_state['light_mode'] is False


def test_report_download_controls(monkeypatch, clear_report):
    mock_graph(monkeypatch, {'talent_market_brief': clear_report})
    app = launch_app()
    submit_request(app, 'Data Analyst, Bangalore')
    downloads = app.get('download_button')
    assert len(downloads) == 2
    assert {button.proto.label for button in downloads} == {'Export JSON', 'Export Markdown'}

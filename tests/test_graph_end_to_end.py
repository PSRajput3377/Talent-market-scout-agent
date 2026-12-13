"""Exercise the compiled graph with mocked external model and job responses."""
import json
from uuid import uuid4
from unittest.mock import Mock

import pytest
from langgraph.types import Command

from app.graph.workflow import build_graph
from app.schemas.hiring_request import HiringRequest
from app.schemas.job_posting import JobPosting
from app.schemas.search_plan import SearchPlan
from app.schemas.search_result import SearchResult
from app.schemas.talent_market_brief import TalentMarketBrief
from app.services.report_exporter import export_report
from app.services.tool_calling import ToolCallDecision


def config():
    return {'configurable': {'thread_id': str(uuid4())}, 'recursion_limit': 60}


def parsed(clear=True):
    return HiringRequest(role='Data Analyst' if clear else None,
                         location='Bangalore', needs_clarification=not clear,
                         clarification_questions=[] if clear else ['Which role?'])


@pytest.fixture
def boundaries(monkeypatch):
    parser = Mock(return_value=parsed())
    monkeypatch.setattr('app.graph.nodes.parse_hiring_request', parser)
    planner = Mock(return_value=SearchPlan(query='Data Analyst', location='Bangalore',
                                          country='in', currency='INR'))
    monkeypatch.setattr('app.graph.research_nodes.create_search_plan', planner)
    monkeypatch.setattr('app.graph.research_nodes.prepare_tool_call',
                        lambda plan: ToolCallDecision(plan.tool_arguments(), 'model_bound'))
    def result(args, count=35, status='success'):
        jobs = [JobPosting(job_id=str(i), title='Data Analyst', company=f'Employer {i % 5}',
                           location='Bangalore', currency='INR', description='Python and SQL',
                           salary_min=100000 + i * 1000, salary_is_predicted=False,
                           salary_period='annual', created_at='2026-12-10T00:00:00Z')
                for i in range(count)]
        return SearchResult(query=args['query'], location=args['location'], country=args['country'],
                            currency='INR', max_days_old=args['max_days_old'],
                            retrieved_at='2026-12-12T00:00:00Z', jobs=jobs,
                            total_matching_jobs=count if status != 'failed' else None,
                            raw_jobs_retrieved=count, unique_jobs_retrieved=count,
                            api_requests=1, status=status,
                            errors=['Simulated API failure'] if status == 'failed' else []).model_dump()
    tool = Mock(name='job_tool')
    tool.name = 'search_jobs'
    tool.invoke.side_effect = result
    monkeypatch.setattr('app.graph.research_nodes.search_jobs', tool)
    skill_model = Mock()
    def extract(messages):
        postings = json.loads(messages[-1].content)
        return {'postings': [{'posting_id': p['posting_id'], 'skills': [
            {'name': 'Python', 'evidence': 'Python'}, {'name': 'SQL', 'evidence': 'SQL'}]}
            for p in postings]}
    skill_model.with_structured_output.return_value.invoke.side_effect = extract
    monkeypatch.setattr('app.services.skill_extractor.get_llm', lambda: skill_model)
    # Exercise the real recommendation fallback without contacting Gemini.
    recommendation_model = Mock(side_effect=TimeoutError('Simulated model timeout'))
    monkeypatch.setattr('app.services.recommendation_engine.get_llm', recommendation_model)
    return parser, planner, tool, result


def test_clear_request_exports_valid_brief(boundaries, tmp_path):
    parser, planner, tool, _ = boundaries
    state = build_graph().invoke({'user_request': 'Data Analyst, Bangalore'}, config())
    assert not state.get('__interrupt__')
    assert state['status'] == 'brief_ready', state.get('errors')
    assert tool.invoke.call_count == 1
    brief = state['talent_market_brief']
    assert brief.intelligence.market.demand.sample_size == 35
    assert brief.intelligence.market.salary.comparable_count == 35
    assert brief.intelligence.skills.analyzed_postings == 35
    assert len(brief.posting_references) == 35
    assert brief.recommendation_analysis.generation_method == 'deterministic_fallback'
    export_report(brief, tmp_path)
    restored = TalentMarketBrief.model_validate_json((tmp_path / 'report.json').read_text())
    assert restored.report_id == brief.report_id
    assert (tmp_path / 'report.md').read_text().strip()


def test_interrupt_and_resume_same_thread(boundaries):
    parser, planner, tool, _ = boundaries
    parser.side_effect = [parsed(False), parsed()]
    graph, cfg = build_graph(), config()
    paused = graph.invoke({'user_request': 'Analyst, Bangalore'}, cfg)
    payload = paused['__interrupt__'][0].value
    assert payload['questions'] == ['Which role?']
    assert graph.get_state(cfg).next == ('clarify_request',)
    planner.assert_not_called()
    tool.invoke.assert_not_called()
    final = graph.invoke(Command(resume={payload['fields'][0]: 'Data Analyst'}), cfg)
    assert final['status'] == 'brief_ready', final.get('errors')
    assert final['clarification_count'] == 1
    assert 'Answer: Data Analyst' in final['clarification_answers'][0]
    assert final['talent_market_brief'].hiring_requirements.clarification_count == 1
    assert graph.get_state(cfg).next == ()


def test_vague_answers_stop_after_three_rounds(boundaries):
    parser, planner, tool, _ = boundaries
    parser.return_value = parsed(False)
    graph, cfg = build_graph(), config()
    state = graph.invoke({'user_request': 'Analyst'}, cfg)
    for _ in range(3):
        payload = state['__interrupt__'][0].value
        state = graph.invoke(Command(resume={payload['fields'][0]: ''}), cfg)
    assert not state.get('__interrupt__')
    assert state['status'] == 'clarification_failed'
    assert state['clarification_count'] == 3
    tool.invoke.assert_not_called()
    planner.assert_not_called()


def test_sparse_search_broadens_at_most_twice(boundaries):
    _, _, tool, result = boundaries
    tool.invoke.side_effect = lambda args: result(args, count=5)
    state = build_graph().invoke({'user_request': 'Data Analyst, Bangalore'}, config())
    assert state['status'] == 'brief_ready', state.get('errors')
    assert state['broadening_count'] == 2
    assert [c.args[0]['max_days_old'] for c in tool.invoke.call_args_list] == [30, 60, 90]
    assert state['evidence_sufficient'] is False
    assert state['talent_market_brief'].status == 'insufficient_evidence'


def test_failed_search_terminates_without_brief(boundaries):
    _, _, tool, result = boundaries
    tool.invoke.side_effect = lambda args: result(args, count=0, status='failed')
    state = build_graph().invoke({'user_request': 'Data Analyst, Bangalore'}, config())
    assert state['status'] == 'research_failed'
    assert not state.get('talent_market_brief')
    assert tool.invoke.call_count == 1
    assert state['errors']


def test_threads_are_isolated(boundaries):
    parser, _, _, _ = boundaries
    parser.side_effect = [parsed(False), parsed()]
    graph, first, second = build_graph(), config(), config()
    paused = graph.invoke({'user_request': 'Analyst'}, first)
    assert paused.get('__interrupt__')
    finished = graph.invoke({'user_request': 'Data Analyst, Bangalore'}, second)
    assert finished['status'] == 'brief_ready', finished.get('errors')
    assert graph.get_state(first).next == ('clarify_request',)
    assert graph.get_state(first).values['user_request'] == 'Analyst'
    assert graph.get_state(second).values['clarification_count'] == 0

from uuid import uuid4

import altair as alt
import streamlit as st
from langgraph.types import Command

from app.graph.workflow import build_graph
from app.schemas.talent_market_brief import TalentMarketBrief
from app.services.report_exporter import render_markdown

st.set_page_config(page_title='Talent Market Scout', page_icon='📊', layout='wide')


def reset_session():
    st.session_state.update(graph=None, thread_id=str(uuid4()), result=None,
                            execution_error=None, original_request='', phase='idle')


def initialize_session():
    if 'thread_id' not in st.session_state:
        reset_session()
    st.session_state.setdefault('light_mode', False)


def graph_config():
    return {'configurable': {'thread_id': st.session_state.thread_id}}


def update_result(result):
    st.session_state.result = result
    if result.get('__interrupt__'):
        st.session_state.phase = 'clarification'
    elif result.get('talent_market_brief') is not None:
        TalentMarketBrief.model_validate(result['talent_market_brief'])
        st.session_state.phase = 'complete'
    else:
        st.session_state.phase = 'failed'


def start_research(request):
    reset_session()
    st.session_state.original_request = request
    try:
        st.session_state.graph = build_graph()
        update_result(st.session_state.graph.invoke({'user_request': request}, config=graph_config()))
    except Exception as exc:
        st.session_state.execution_error = type(exc).__name__
        st.session_state.phase = 'failed'


def resume_research(answers):
    try:
        update_result(st.session_state.graph.invoke(Command(resume=answers), config=graph_config()))
    except Exception as exc:
        st.session_state.execution_error = type(exc).__name__
        st.session_state.phase = 'failed'


def palette():
    if st.session_state.light_mode:
        return dict(bg='#F5F7FC', panel='#FFFFFF', text='#17243A', muted='#52627A', border='#DCE3EF', accent='#4F46E5')
    return dict(bg='#0B1120', panel='#151E30', text='#E8EDF7', muted='#AAB8CE', border='#29364D', accent='#818CF8')


def apply_theme():
    p = palette()
    # Only trusted, fixed palette values are interpolated into CSS.
    st.markdown(f'''<style>
    .stApp, [data-testid="stHeader"], [data-testid="stMain"] {{background:{p['bg']}; color:{p['text']};}}
    [data-testid="stSidebar"], [data-testid="stMetric"], [data-testid="stExpander"], [data-testid="stForm"], [data-testid="stVerticalBlockBorderWrapper"] {{background:{p['panel']}; border-color:{p['border']} !important; border-radius:14px;}}
    .stApp h1,.stApp h2,.stApp h3,.stApp p,.stApp label,.stApp summary,.stApp [data-testid="stMetricValue"],.stApp [data-testid="stMetricLabel"] {{color:{p['text']};}}
    .stApp [data-testid="stCaptionContainer"] p {{color:{p['muted']};}}
    .stApp textarea,.stApp input:not([type="checkbox"]),.stApp [data-baseweb="input"],.stApp [data-baseweb="textarea"] {{background:{p['panel']};color:{p['text']};}}
    .stApp button[kind="secondary"], .stApp button[role="tab"] {{color:{p['text']};background:{p['panel']};border-color:{p['border']};}}
    .stApp button[kind="primary"] {{background:#4F46E5;color:white;border:0;}}
    .stApp button[kind="primary"] p {{color:white;}}
    .stApp [data-testid="stCode"] {{background:{p['panel']};color:{p['text']};}}
    .stApp [data-testid="stAlert"] p {{color:{p['text']};}}
    .block-container {{max-width:1440px;padding-top:2.5rem;padding-bottom:3rem;}}
    h1 {{letter-spacing:-0.045em;}} h2,h3 {{letter-spacing:-0.025em;}}
    </style>''', unsafe_allow_html=True)


def sidebar():
    with st.sidebar:
        st.subheader('Talent Market Scout')
        st.caption('Market intelligence')
        st.toggle('Light mode', key='light_mode')
        st.button('＋ New research', on_click=reset_session, type='primary', width='stretch')
        st.divider()
        st.caption({'idle':'Ready', 'clarification':'Awaiting clarification', 'complete':'Report generated', 'failed':'Research unsuccessful'}[st.session_state.phase])
        with st.expander('Session details'):
            st.caption('LangGraph thread ID')
            st.code(st.session_state.thread_id, language=None)
        st.caption('Market data: Adzuna')


def request_form():
    st.title('Understand your hiring market.')
    st.caption('Research demand, compensation and skills for any supported role and location.')
    with st.form('hiring_request_form', border=True):
        request = st.text_area('Hiring request', placeholder='Data Analyst, Bangalore', height=140, max_chars=2000)
        st.caption('Optional: seniority, work mode and currency.')
        submitted = st.form_submit_button('Analyze talent market', type='primary', width='stretch')
    if submitted:
        if not request.strip():
            st.warning('Enter a hiring request.')
            return
        with st.spinner('Gathering and analyzing market evidence…'):
            start_research(request.strip())
        st.rerun()
    st.caption('Try: Data Analyst, Bangalore  ·  Engineer, Texas')


def clarification():
    result = st.session_state.result
    payload = result['__interrupt__'][0].value
    round_number = result.get('clarification_count', 0)
    st.title('Clarify your request')
    st.caption(f'Round {round_number + 1} · Research paused; your session is preserved.')
    st.text(st.session_state.original_request)
    with st.form(f'clarification_{st.session_state.thread_id}_{round_number}'):
        answers = {field: st.text_input(question, key=f'{st.session_state.thread_id}_{round_number}_{field}', max_chars=1000).strip() for field, question in zip(payload['fields'], payload['questions'])}
        submitted = st.form_submit_button('Resume research', type='primary', width='stretch')
    if submitted:
        if not answers or not all(answers.values()):
            st.warning('Answer every question before continuing.')
            return
        with st.spinner('Resuming the same research thread…'):
            resume_research(answers)
        st.rerun()


def number(value):
    return 'Unavailable' if value is None else f'{value:,}'


def percent(value):
    return 'Unavailable' if value is None else f'{value:.2f}%'


def money(value, currency):
    return 'Unavailable' if value is None else f'{currency} {value:,.0f}'


def metrics(items):
    for col, (label, value) in zip(st.columns(len(items)), items):
        with col:
            with st.container(border=True):
                st.metric(label, value)


def chart(rows, category, value):
    if not rows:
        st.caption('No evidence available.')
        return
    p = palette()
    plot = alt.Chart(alt.Data(values=rows)).mark_bar(color=p['accent'], cornerRadiusEnd=4).encode(
        y=alt.Y(f'{category}:N', sort='-x', title=None),
        x=alt.X(f'{value}:Q', title=value, scale=alt.Scale(zero=True)),
        tooltip=[
            alt.Tooltip(field=category, type="nominal"),
            alt.Tooltip(field=value, type="quantitative"),
        ],
    ).properties(height=max(130, 32*len(rows)), background=p['panel']).configure_axis(
        labelColor=p['text'], titleColor=p['muted'], gridColor=p['border'], domain=False, tickColor=p['border']
    ).configure_view(stroke=None)
    st.altair_chart(plot, theme=None, width='stretch')


def skill_rows(skills):
    return [{'Skill': s['skill'], 'Postings': s['posting_count'], 'Frequency (%)': s['percentage'], 'Confidence': (s.get('confidence') or {}).get('level', 'Unavailable')} for s in (skills or {}).get('top_skills', [])]


def overview(data):
    e = data.get('enrichment') or {}
    o = data['hiring_outlook']
    left, right = st.columns([3,2])
    with left:
        with st.container(border=True):
            st.subheader('Market summary')
            st.write(e.get('executive_summary') or (data.get('recommendation_analysis') or {}).get('executive_summary') or 'Unavailable')
    with right:
        with st.container(border=True):
            st.caption('Hiring outlook')
            st.subheader(o['classification'])
            st.caption(f"{o['confidence']} confidence · Directional")
            st.write(o['rationale'])
    st.subheader('Top market skills')
    chart(skill_rows(data['intelligence'].get('skills'))[:5], 'Skill', 'Postings')
    with st.expander('Supporting insights'):
        for insight in e.get('insights', []):
            st.write(insight['finding'])
            c = insight['confidence']
            st.caption(f"{c['level']} confidence · {c['evidence_count']} supporting postings · {c['reason']}")


def demand_tab(data):
    d = data['intelligence']['market']['demand']
    r = (data.get('enrichment') or {}).get('recency') or {}
    metrics([('Search window', f"{d['search_window_days']} days"), ('Posted within 7 days', number(r.get('within_7_days'))), ('Confidence', d['confidence']['level'])])
    st.subheader('Top employers')
    rows = [{'Employer': x['company'], 'Postings': x['posting_count'], 'Share (%)': x['percentage']} for x in d['top_employers']]
    chart(rows, 'Employer', 'Postings')
    if rows: st.table(rows)
    st.subheader('Search coverage')
    history = [{'Window': f"{x['max_days_old']} days", 'Relevant postings': x.get('unique_jobs_retrieved', 0), 'Provider matches': x.get('total_matching_jobs'), 'Status': x.get('status')} for x in data['research'].get('search_history', [])]
    chart(history, 'Window', 'Relevant postings')
    if history: st.table(history)
    st.caption('Search attempts are separate samples; do not add their counts.')


def compensation(data):
    s = data['intelligence']['market']['salary']
    currency = s['currency']
    metrics([('Disclosed', number(s['disclosed_count'])), ('Comparable', number(s.get('comparable_count'))), ('Disclosure rate', percent(s['disclosure_rate']))])
    st.subheader('Strict annual benchmark')
    metrics([(label, money(s.get(key), currency)) for label,key in [('25th percentile','percentile_25'),('Median','median_salary'),('75th percentile','percentile_75')]])
    st.caption(f"{s['confidence']['level']} confidence · {s['confidence']['reason']}")
    if s.get('median_salary') is None: st.warning('Insufficient comparable salary evidence.')
    p = s.get('provisional')
    if p:
        with st.container(border=True):
            st.subheader('Provisional salary evidence')
            st.warning('Annual pay period unverified. Not an offer recommendation.')
            metrics([(label, money(p.get(key), p['currency'])) for label,key in [('25th percentile','percentile_25'),('Median','median_salary'),('75th percentile','percentile_75')]])
            st.caption(f"{p['count']} observations · {p['confidence']['level']} confidence · {p['assumption']}")
    with st.expander('Salary evidence quality and methodology'):
        st.table([{'Category': label, 'Postings': s.get(key, 0)} for label,key in [('Predicted','predicted_count'),('Missing','missing_salary_count'),('Unknown prediction status','unknown_prediction_count'),('Unknown period','unknown_period_count'),('Currency mismatch','currency_mismatch_count'),('Conversion failure','conversion_failure_count')]])
        st.write(s['methodology'])


def skills_tab(data):
    s = data['intelligence'].get('skills')
    if not s:
        st.info('Skill analysis unavailable.')
        return
    metrics([('Postings analyzed', number(s['analyzed_postings'])), ('Coverage', percent(s['extraction_coverage'])), ('Confidence', s['confidence'])])
    rows = skill_rows(s)
    chart(rows, 'Skill', 'Postings')
    if rows: st.table(rows)
    st.caption('Frequency is measured across analyzed postings; observed skills are not mandatory requirements.')
    if s.get('errors'): st.warning('Unsupported skill evidence was excluded.')


def recommendations(data):
    h = (data.get('enrichment') or {}).get('hiring_recommendations') or {}
    if h:
        left,right = st.columns(2)
        with left:
            st.caption('Suggested title')
            st.subheader(h['suggested_title'])
            st.caption(f"{h['title_confidence']['level']} confidence")
        with right:
            b = h['salary_band']
            st.caption('Salary band')
            st.subheader('Unavailable' if b['status']=='unavailable' or b['lower'] is None or b['upper'] is None else f"{money(b['lower'], b['currency'])} – {money(b['upper'], b['currency'])}")
            st.caption(b['guidance'])
        st.subheader('Skills to review for the JD')
        for s in h.get('jd_skills', []): st.write(f"{s['finding']} · {s['confidence']['level']} confidence")
    a = data.get('recommendation_analysis') or {}
    st.subheader('Recommended actions')
    for r in a.get('recommendations', []):
        with st.container(border=True):
            st.caption(f"{r['category']} · {r['priority']} priority · {r['confidence']} confidence")
            st.write(r['action'])
            st.caption(r['rationale'])
            with st.expander('Supporting evidence'):
                for ev in r['evidence']:
                    st.text(ev['evidence_id'])
                    st.code(ev['observation'], language='json')
    if a.get('rejected_count'): st.warning(f"{a['rejected_count']} recommendations rejected by validation.")
    with st.expander('Recommendation audit'):
        st.json({k:a.get(k) for k in ['generation_method','fallback_reason','rejection_reasons','caveats']})


def evidence(data):
    r = data['research']; h = data['hiring_requirements']
    metrics([('API requests', number(r.get('api_requests'))), ('Broadening rounds', r['broadening_count']), ('Clarification rounds', h['clarification_count'])])
    for label, value in [('Hiring requirements',h),('Search execution history',r.get('search_history',[])),('Evidence registry',data.get('evidence_registry',{})),('Posting references',data.get('posting_references',[])),('Run notes',data.get('run_notes',[])),('Execution errors',data.get('errors',[])),('Skill validation errors',(data['intelligence'].get('skills') or {}).get('errors',[]))]:
        with st.expander(label): st.json(value)
    with st.expander('Research limitations', expanded=True):
        for item in data.get('limitations',[]): st.write('• '+item)


def render_report():
    brief = TalentMarketBrief.model_validate(st.session_state.result['talent_market_brief'])
    data = brief.model_dump(mode='json')
    h = data['hiring_requirements']; r = data['research']; market = data['intelligence']['market']; d = market['demand']
    st.title(h['role'])
    st.caption(f"{h['location']} · {r['search_window_days']}-day search · {r['source']}")
    if brief.status != 'complete': st.warning(f"{brief.status.replace('_',' ').title()} report · Review evidence limitations.")
    metrics([('Provider matches',number(d['total_matching_jobs'])),('Relevant postings',number(d['sample_size'])),('Unique employers',number(d['unique_employers'])),('Salary disclosure',percent(market['salary']['disclosure_rate']))])
    st.caption('Provider matches are unfiltered advertisements. Candidate supply is not measured.')
    a,b = st.columns(2)
    a.download_button('Export JSON', brief.model_dump_json(indent=2), 'report.json', 'application/json', width='stretch', on_click='ignore')
    markdown = render_markdown(brief)
    b.download_button('Export Markdown', markdown, 'report.md', 'text/markdown', width='stretch', on_click='ignore')
    tabs = st.tabs(['Overview','Demand','Compensation','Skills','Recommendations','Evidence'])
    for tab, renderer in zip(tabs,[overview,demand_tab,compensation,skills_tab,recommendations,evidence]):
        with tab: renderer(data)
    with st.expander('Full report'):
        st.markdown(markdown, unsafe_allow_html=False)
        st.caption(f'Report ID: {brief.report_id}')


def failure():
    st.error('Research could not be completed.')
    st.caption(st.session_state.execution_error or (st.session_state.result or {}).get('status','execution_failed'))
    st.info('Check the hiring request, API configuration and network connection.')
    st.button('Try again', on_click=reset_session, type='primary')


def main():
    initialize_session()
    sidebar()
    apply_theme()
    {'idle':request_form,'clarification':clarification,'complete':render_report,'failed':failure}[st.session_state.phase]()


if __name__ == '__main__':
    main()

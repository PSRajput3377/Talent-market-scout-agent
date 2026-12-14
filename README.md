# Talent Market Scout Agent

An evidence-aware hiring research assistant built with Python, LangGraph, LangChain, Gemini, the Adzuna Jobs API and Streamlit. It converts a hiring request into a structured Talent Market Brief (JSON and Markdown), asks for clarification when needed, and explicitly communicates evidence limitations.

## Quick start

Tested on Python 3.13.5 (macOS). From the repository root:

```bash
python3.13 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
cp .env.example .env
```

On Windows PowerShell, activate with `.venv\Scripts\Activate.ps1` and copy with `Copy-Item .env.example .env`.

Edit `.env` locally:

```dotenv
GOOGLE_API_KEY=your_google_api_key
GEMINI_MODEL=gemini-3.1-flash-lite
ADZUNA_APP_ID=your_adzuna_app_id
ADZUNA_APP_KEY=your_adzuna_app_key
ADZUNA_COUNTRY=in
```

Obtain credentials from [Google AI Studio](https://aistudio.google.com/apikey) and [Adzuna Developer](https://developer.adzuna.com/). Model access, quotas and API permissions depend on the account. Never commit `.env`. Set the model explicitly: an empty `GEMINI_MODEL` variable does not trigger the application's missing-variable default. The country setting is a default; search planning resolves the requested market.

### Web dashboard (recommended)

```bash
python -m streamlit run streamlit_app.py --server.address localhost
```

Open http://localhost:8501. Enter a hiring request, answer any clarification questions and resume the same research thread. The dashboard defaults to dark mode and offers a light-mode toggle, six report tabs, interactive charts and JSON/Markdown downloads. Theme changes preserve the current report. Start a new research session to discard the current graph and thread. The web interface keeps reports in session state for download.

### Command-line interface

```bash
python -m app.main
```

Example requests:

- `Data Analyst, Bangalore`
- `Engineer, Texas` — answer the clarification question with `Software Engineer`.

Reports are written to `outputs/<report_id>/report.json` and `report.md`. The CLI prints their paths. `brief_ready` means a report was generated, not that every evidence dimension is sufficient.

## Architecture

```mermaid
flowchart TD
    S([Start]) --> V[Validate request]
    V -->|Ambiguous| C[Clarify: interrupt]
    C -->|Command resume, same thread| V
    V -->|Unresolved or failure| E([End])
    V -->|Clear| F[Finalize request]
    F --> P[Plan search]
    P -->|Valid| T[Execute search tool]
    P -->|Failure| R[Finalize evidence]
    T -->|Success or partial| Q[Evaluate evidence]
    T -->|Failure| R
    Q -->|Insufficient, rounds remaining| B[Broaden search]
    B --> T
    Q -->|Enough or limit reached| R
    R -->|No usable result| E
    R -->|Usable result| M[Analyze market]
    M -->|Success| K[Analyze skills]
    M -->|Failure| I[Finalize intelligence]
    K --> I
    I -->|Usable intelligence| G[Generate market brief]
    I -->|Failure| E
    G --> E
```

The graph is a `StateGraph` with typed `AgentState`, conditional routing and an in-memory checkpointer. Clarification uses `interrupt` and `Command(resume=...)` with the original thread ID; at most three clarification rounds are allowed. Checkpoints are process-local, not durable across restarts. The CLI exports the validated brief after graph completion.

| Layer | Responsibility |
|---|---|
| `app/graph/` | State, nodes, conditional routing and checkpointing |
| `app/prompts/` | Request parsing, search planning, semantic relevance, skill extraction and recommendation instructions |
| `app/tools/job_search.py` | Model-bound LangChain jobs tool |
| `app/services/` | API client, relevance, analytics, evidence grounding and exports |
| `app/schemas/` | Pydantic contracts for inputs, evidence and reports |
| `streamlit_app.py` | Web dashboard, session state, clarification and downloads |
| `.streamlit/config.toml` | Default dark theme and server settings |
| `tests/` | Unit, reliability, compiled-graph and frontend integration tests |

## Research and analysis

Gemini parses requests and proposes search plans and equivalent titles. The jobs tool is bound to the model; its proposed arguments are checked against the approved plan before execution. Invalid tool calls use a disclosed deterministic fallback. Adzuna results are normalized, deduplicated and screened using deterministic title normalization followed by bounded Gemini semantic review of ambiguous candidates. Semantic promotions require occupational and core-requirement compatibility, exact source evidence and no reported location or employment conflict. Existing deterministic matches are preserved. Each attempt reviews at most 30 candidates in three batches of ten; failed or unsupported decisions do not promote postings. Decision provenance is retained in search audit metadata. The default search retrieves up to 60 postings per attempt (three pages of 20), targeting 30 relevant postings. The date window can expand from 30 to 60 to 90 days. The best individual result is retained; attempts are not merged.

Demand and compensation statistics are computed deterministically for numerical reproducibility. Gemini extracts explicit skills from available descriptions in batches of ten; exact supporting phrases and posting IDs are validated, aliases normalized, and each skill counted at most once per posting. The analyzer supports more than 200 supplied postings (tested with 251); the default live search does not retrieve that many. Failed batches are recorded without discarding successful batches.

Recommendations use structured model output and an evidence registry. The system checks references and category compatibility, rejects unsupported numerical prose, reconstructs controlled recommendation wording, caps confidence to supporting evidence and falls back to deterministic recommendations if necessary. Reports retain rejection reasons and limitations.

### Confidence and salary methodology

Confidence levels are engineering heuristics, not statistical confidence intervals. Demand is High for at least 50 postings with successful search, Medium for at least 20, otherwise Low. Salary confidence uses comparable observations: High requires at least 30 and 50% coverage with successful search; Medium requires at least 10 and 20% coverage. Overall skill confidence considers sample size, extraction coverage, errors and search status; individual skills require at least 15 supporting postings and 20% frequency for High (with High overall confidence), or five and 10% for Medium (with at least Medium overall confidence). Otherwise confidence is Low.

Salary uses one midpoint or available bound per posting. Predicted and unknown-prediction salaries are excluded. Supported explicit periods are converted to annual equivalents (monthly ×12, weekly ×52, daily ×260, hourly ×2080); currency must match the market benchmark. Quartiles use inclusive interpolation. Missing Adzuna periods may be shown separately as a Low-confidence provisional annual assumption, never mixed into the strict benchmark. Country currency may be inferred.

The outlook is directional, not a prediction of hiring difficulty. Competitive is the provisional default. Elevated advertised demand can trigger Hard to fill under heuristic thresholds (at least 50 sampled postings, 1,000 normalized 30-day advertisements, 20 employers, 80% employer coverage and High demand confidence). Favourable is not emitted without candidate supply evidence, which this source does not provide.

## Verification

```bash
python -m pytest -q
python -m compileall -q app tests streamlit_app.py
python -m pip check
```

On 14 December 2026, all 270 tests passed on the development machine (257 backend and 13 frontend tests). Frontend AppTest coverage includes theme state, session isolation, same-thread resume, chart serialization, failure handling and download controls. Manual browser checks covered both themes, all six tabs, nonempty charts, empty evidence states and both downloads. AppTest mocks graph execution; it does not verify browser pixels or downloaded bytes. Tests cover normalization, relevance, salary periods, grounding, 251-posting batching, API retries/timeouts, partial evidence, compiled graph execution, same-thread clarification, bounded loops and thread isolation. Integration tests mock external responses; no API credentials are required for those tests.

Two live acceptance runs with the earlier title-filtering implementation on 13 December 2026 completed with `brief_ready`:

| Request | Clarifications | Relevant postings | Employers | Broadening | Report status |
|---|---:|---:|---:|---:|---|
| Data Analyst, Bangalore | 0 | 33 | 28 | 1 | complete |
| Engineer, Texas → Software Engineer | 1 | 21 | 11 | 2 | insufficient_evidence |

Both used model-bound search calls and exported JSON and Markdown. Both had 100% extraction coverage of available sampled descriptions but no strictly comparable salaries. The Texas run retained its 30-day result after broader windows produced no larger relevant sample; one recommendation was rejected by grounding validation.

### Hybrid relevance benchmark

On 14 December 2026, the final classifier was evaluated with live Gemini responses on the same 120 previously retrieved advertisements, without additional Adzuna requests.

| Request | Original title filter | Final hybrid filter |
|---|---:|---:|
| Python Developer, Hyderabad | 3/60 | 11/60 |
| Java Developer, Mumbai | 9/60 | 31/60 |
| Combined | 12/120 | 42/120 |

Six semantic batches completed without batch failures; five unsupported relevance decisions were rejected. Twenty-six eligible candidates were not reviewed because of the batch budget. Retention increased 3.5 times on this fixed sample; this is not a measured accuracy or precision improvement. The benchmark is a classifier replay, not a new end-to-end research run.

## Sample reports and architecture rationale

- [Clear request sample](samples/clear_request/report.md) ([JSON](samples/clear_request/report.json))
- [Ambiguous request sample](samples/ambiguous_request/report.md) ([JSON](samples/ambiguous_request/report.json))
- [Architecture and engineering decisions](ARCHITECTURE.md)

Public samples redact selected posting-level identifiers and metadata; original posting-level verification requires the private exports.

## Limitations and next steps

- Advertisements measure employer activity, not candidate supply, applicant volume or time-to-hire. Provider counts are not verified unique or relevant vacancies.
- Samples are non-random; hybrid screening can exclude valid roles or retain imperfect matches. Deterministic matches bypass semantic review; unknown location or employment compatibility is allowed. Near-duplicate advertisements may remain. Location, seniority and work mode are not independently verified. Equivalent titles are used for screening, not separate API queries.
- Date-only broadening can return the same sample. Deeper pagination, alternative queries and deduplicated merging are future improvements.
- Provider descriptions may be abbreviated; skill extraction and normalization are imperfect. Mixed seniority and inferred currency limit salary comparability.
- The web app runs research synchronously; its CSS-based theme toggle may not restyle every native widget. Browser session loss can discard the active report.
- In-memory checkpoints are not durable. Production deployment would need persistent state, observability, calibrated confidence and approved data access.
- Dependency versions are pinned from the tested environment; the expanded frontend dependencies were verified in a fresh environment before the relevance changes; the final 270-test suite passed in the development environment.

## Data source and responsible use

Source: [Adzuna job advertisements](https://www.adzuna.com/). Review the [API terms](https://developer.adzuna.com/docs/terms_of_service) before publishing provider-derived data or deploying commercially. Generated reports may contain provider identifiers, employer names and source URLs; do not publish raw exports without confirming applicable permissions. No API keys or raw job descriptions should be committed.

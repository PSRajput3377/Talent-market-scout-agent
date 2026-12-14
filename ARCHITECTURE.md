# Talent Market Scout Agent
**Architecture & Engineering Decisions**  
Prashant Kumar Singh | Joveo AI Enablement Engineer Fellowship Assessment

### 1. Architecture and state design

I designed an explicit LangGraph StateGraph rather than an autonomous conversational loop. Typed AgentState carries hiring requirements, clarification history, search plans, evidence, analysis, errors and the final brief. Conditional edges control clarification, bounded search broadening and failure handling.

Gemini interprets requests, plans searches, proposes model-bound Adzuna tool calls, evaluates ambiguous job relevance, extracts skills and generates recommendations. Tool arguments are validated against the approved plan. Deterministic demand and compensation calculations improve numerical reproducibility. Pydantic contracts and an evidence registry connect structured findings to supporting postings.

Hybrid relevance screening combines normalized title matching with bounded semantic review of up to 30 candidates per attempt. Promotions require occupational compatibility, core requirements and exact supporting phrases, with no reported location or employment conflict. Deterministic matches are preserved; audit metadata records classification provenance.

### 2. Human-in-the-loop

Ambiguous requests route to a clarification node using LangGraph interrupt. InMemorySaver preserves graph state, and Command(resume=answers) continues with the original thread ID. Previous answers are retained and revalidated. Clarification is limited to three rounds. For example, “Engineer, Texas” prompts for specialization before continuing with “Software Engineer.”

### 3. Failure modes and limitations

Transient API failures trigger bounded retries; partial searches preserve usable evidence. Insufficient evidence triggers at most two date-window expansions. Failed semantic or skill batches are recorded without discarding successful evidence. Recommendation validation rejects unsupported references and numerical claims, with deterministic fallback.

Conservative screening can miss valid jobs, and exact evidence does not guarantee correct interpretation. Location and employment compatibility are not independently verified. Search attempts are not merged, and near-duplicates may remain. Missing salary periods are excluded from strict benchmarks and shown separately as provisional estimates. Advertisements do not measure candidate supply, so outlooks remain directional.

### 4. Verification and next steps

The final development suite passed 270 tests, including graph execution, clarification resumption, API recovery, relevance validation, frontend behavior and analysis of 251 supplied postings. Earlier live end-to-end runs analyzed 33 Bangalore Data Analyst and 21 Texas Software Engineer postings. A subsequent fixed-sample replay with live Gemini increased retained postings from 12 to 42 of 120, without additional Adzuna requests. This measures retention, not accuracy.

Future improvements include persistent checkpoints, diversified search queries, deeper retrieval, cross-attempt deduplication and independently sourced candidate-supply evidence.

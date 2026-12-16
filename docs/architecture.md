# Talent Market Scout – Detailed System Architecture

This document explains the architecture of the reviewed Talent Market Scout source. It describes the implementation that exists in the repository, including known gaps. It does not describe planned Gemini or parallel-analysis work as if it were already active.

## 1. Purpose

Talent Market Scout accepts a job role and location, retrieves related job postings, derives indicators from the collected postings, and produces a structured hiring-market brief. The workflow can pause to ask the user for clarification or approval of a proposed search plan.

## 2. System architecture

![Talent Market Scout system architecture](system-architecture.png)

```mermaid
flowchart LR
    U[User] --> FE[React + Vite UI]
    FE -->|HTTP JSON /api/v1| API[FastAPI]
    API -->|invoke / resume| G[LangGraph StateGraph]
    G -->|search_jobs.invoke| T[LangChain Adzuna Tool]
    T -->|DEMO_MODE=true| FIX[Labelled local fixtures]
    T -->|DEMO_MODE=false| ADZ[Adzuna Jobs API]
    G --> A[Deterministic Python analysis]
    A --> P[Pydantic ResearchReport]
    API --> DB[(SQLite sessions and reports)]
    G -. checkpoint state .-> MS[(MemorySaver - in memory)]
    P --> API
    API --> FE
    LLM[Gemini adapter in llm.py] -. not invoked by active graph .-> G
    FE -->|unknown place coordinates| GEO[Open-Meteo geocoding]
```

## 3. Main components

### 3.1 Frontend – `frontend/src/main.jsx`

The frontend is a React single-page application built with Vite. Its main phases are:

- **Landing:** collects role and location, with optional search preferences.
- **Working:** shows the animated loading/workflow presentation.
- **Clarify:** shows clarification questions returned by the backend.
- **Plan:** shows the proposed plan and allows approval or editing.
- **Results:** displays the report and export controls.

The `api()` helper sends JSON requests to the backend and uses a 120-second timeout. The frontend's working sequence is animated locally; it is not a stream of real backend graph events.

The frontend's `start()` handler currently overrides `approve_plan` to `true` and `target_postings` to `40`, so the plan-approval screen is enabled for UI-submitted searches.

### 3.2 Globe – `frontend/src/market-globe.jsx`

The globe uses Cobe and displays an animated sphere and the selected location marker. The frontend uses a set of known city coordinates and can use Open-Meteo geocoding for locations that are not in the local lookup. This globe is a visual location indicator; it is not the source of the job-search results.

### 3.3 API – `backend/app/main.py`

FastAPI exposes health, research, resume, history, report, export, and legacy compatibility routes. It:

- Validates requests through Pydantic models.
- Creates a research ID and a separate LangGraph thread ID.
- Invokes the graph with the thread ID.
- Converts graph interrupts into `needs_clarification` or `needs_approval` responses.
- Resumes a paused graph with `Command(resume=payload)` and the stored thread ID.
- Validates completed report data, generates Markdown, and saves report/session records.

The research and resume routes invoke the graph synchronously. There is no SSE progress endpoint in the current implementation.

### 3.4 Workflow – `backend/app/graph.py`

The graph is built with `StateGraph(ResearchState)`. Its nodes validate intake, assess clarity, pause for clarification when needed, create a search plan, optionally pause for approval, retrieve postings, check result quality, broaden search when needed, analyse the postings, and generate the final report.

The graph includes two `interrupt()` points: one for clarification and one for optional search-plan approval.

### 3.5 State and schemas – `backend/app/models.py`

Pydantic models define the request, clarification payload, plan, job posting, evidence, report sections, report, and API session response. `ResearchState` is a `TypedDict` used as the LangGraph shared state schema.

The declared state keys include IDs, request data, clarification questions and answers, plan/approval flags, search queries, postings, evidence items, retry counters, research quality, warnings, assumptions, batch summaries, final report, report ID, progress, and resume payload.

**State-schema issue:** current graph nodes use/return `is_clear` and `status`, but those keys are not declared in the current `ResearchState` TypedDict. Align the type with the graph's actual state keys and test routing and resume behaviour against the installed LangGraph version.

### 3.6 Job retrieval – `backend/app/tools.py`

`search_jobs` is decorated with LangChain's `@tool`.

- With `DEMO_MODE=true`, it returns local fixture postings labelled as demo data.
- With `DEMO_MODE=false`, it calls Adzuna using backend `ADZUNA_APP_ID` and `ADZUNA_APP_KEY` credentials.
- It infers country codes from known country/city aliases and tries provider-friendly location variants.
- It clamps a single tool call's result limit to 200.

The active graph invokes the tool directly with `search_jobs.invoke(...)`. It does not use Gemini to select or call the tool.

### 3.7 Optional LLM adapter – `backend/app/llm.py`

`build_model()` can construct a Gemini chat model when the provider configuration and `GOOGLE_API_KEY` are supplied. It binds `search_jobs` and configures structured output with `ResearchReport`.

However, the reviewed `main.py` and `graph.py` do not import or call `build_model()`. The adapter is present but not connected to the active runtime. Current clarity checks, plan creation, retrieval orchestration, skill matching, salary calculations, hiring-outlook rules, and report synthesis are Python-driven.

### 3.8 Persistence – `backend/app/database.py`

SQLite stores:

- Research session ID, thread ID, status, request data, pending-interrupt metadata, progress, report ID, and timestamps.
- Report JSON and generated Markdown content.

The graph is compiled with LangGraph `MemorySaver()`. Checkpoint state is held in memory for the backend process. It is separate from the SQLite data, so a backend restart can leave session metadata present while the paused graph checkpoint has been lost.

## 4. Request and response sequence

1. The browser sends a `ResearchRequest` to `POST /api/v1/research`.
2. FastAPI validates the request, creates the research ID and graph thread ID, and invokes the graph.
3. The graph validates the request and evaluates its clarity.
4. If clarification is needed, the graph pauses; FastAPI returns a `needs_clarification` response.
5. The frontend displays the question. The user submits answers to the resume endpoint.
6. FastAPI retrieves the original thread ID and invokes `Command(resume=payload)` against the same graph thread.
7. The graph creates a search plan and may pause for plan approval.
8. Once approved, the graph retrieves job postings, deduplicates them, and checks whether enough results are available.
9. If needed, the graph broadens the search up to two times.
10. Python analysis produces a Pydantic report; the backend generates Markdown and stores both report formats in SQLite.
11. The frontend retrieves the report by its report ID and renders the results screen.

## 5. Retrieval, analysis, and report logic

### 5.1 Queries and deduplication

The graph executes up to the first 12 planned queries in a retrieval pass. The initial plan currently creates three queries based on the role and optional seniority/work-mode text. Broadened queries are appended during retries.

Postings are deduplicated by URL. If a URL is missing, a lowercased combination of job title, company, and location is used. The graph truncates the final unique posting list to 200.

### 5.2 Quality threshold and retries

The current sufficiency condition is:

```python
len(postings) >= min(target_postings, 20) or retry_count >= max_retries
```

`max_retries` is initialized to 2. The first broadened query adds a hiring-focused phrase; the second adds a remote-jobs phrase. After two retries the graph continues with the available postings.

### 5.3 Skills, salary, and hiring outlook

- Skills are matched with regular expressions against job titles, descriptions, and available skills text, using a fixed alias list.
- Salary calculations use disclosed salary values. The helper supports annualising hourly values using 2,080 hours and monthly values using 12 months. The current Adzuna adapter labels disclosed salary values as annual, so live Adzuna values are not being period-detected from source metadata.
- Global searches can combine different local currencies; the report warns that these are not converted into one currency.
- Hiring outlook is heuristic: fewer than 10 postings maps to `Hard to fill`; otherwise, if the most frequent detected skill appears in at least 60% of postings, the label is `Competitive`; other result sets are labelled `Favourable`.

These are indicators calculated from the collected posting sample, not a predictive labour-market model.

### 5.4 Batches

The analysis function divides postings into sequential chunks of up to 200. Since the retrieval node already caps the final list at 200, the current implementation processes at most one non-empty batch per run. It does not use LangGraph `Send` parallel fan-out and does not analyse more than 200 postings.

### 5.5 Report format

`ResearchReport` is validated through Pydantic. It contains request metadata, summary, demand, compensation, skills, insights, recommendations, hiring outlook, run notes, postings, evidence records, and limitations.

`backend/app/reporting.py` generates the full Markdown report. FastAPI stores both the structured JSON and Markdown output in SQLite. The frontend's Markdown tab currently previews `report.summary`; the full Markdown is available through the backend export endpoint.

## 6. Deployment view

- **Vercel:** serves the Vite frontend. `VITE_API_BASE` points to the backend's `/api/v1` URL.
- **Render:** runs the FastAPI backend. `FRONTEND_ORIGIN` configures allowed browser origins.
- **Backend secrets:** Adzuna credentials and any future Gemini key belong only in the backend environment, never in Vercel's browser-exposed variables.

The checked-in Render blueprint sets `DEMO_MODE=false` and `LLM_PROVIDER=none`. The local `.env.example` has Gemini-related placeholders, but they do not activate Gemini until `build_model()` is integrated into the graph.

## 7. Security and trust boundaries

- Provider credentials must remain server-side and must not be committed.
- Demo fixtures must be labelled and must not be presented as live hiring data.
- Job descriptions are external, untrusted content. Any future LLM integration should treat them as evidence, not instructions.
- `backend/app/security.py` exists, but the reviewed FastAPI entrypoint does not import it. Do not claim those helpers protect active routes until they are integrated and tested.

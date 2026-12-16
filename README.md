# Talent Market Scout

Talent Market Scout is a human-in-the-loop application for researching the hiring market for a job role and location. A user submits a hiring request, the backend checks whether the role is specific enough, prepares a search plan, retrieves job postings from Adzuna (or clearly labelled local fixtures in demo mode), analyses the collected postings, and returns a structured talent-market brief.

The project combines a **React/Vite frontend** with a **FastAPI backend** and a **LangGraph StateGraph**. It includes a clarification pause, a search-plan approval pause, job-posting deduplication, a bounded search-retry loop, Pydantic report validation, JSON/Markdown export, and SQLite persistence for sessions and reports.

> **Implementation note:** The repository contains a Gemini adapter, but the active LangGraph workflow does not currently invoke it. The graph calls the Adzuna `search_jobs` LangChain tool directly, and the current analysis/report calculations are deterministic Python logic. This is documented as a known limitation rather than presented as completed LLM functionality.

## Contents

- [Features](#features)
- [System architecture](#system-architecture)
- [How it works](#how-it-works)
- [LangGraph workflow](#langgraph-workflow)
- [Technology stack](#technology-stack)
- [Project structure](#project-structure)
- [Run locally](#run-locally)
- [Environment configuration](#environment-configuration)
- [API reference](#api-reference)
- [Example requests](#example-requests)
- [Testing and verification](#testing-and-verification)
- [Deployment](#deployment)
- [Samples and documentation](#samples-and-documentation)
- [Limitations and next steps](#limitations-and-next-steps)
- [Security and submission checklist](#security-and-submission-checklist)

## Features

- Typed LangGraph `StateGraph` with named workflow nodes and conditional routing.
- Human-in-the-loop clarification using `interrupt()` and a same-thread resume endpoint.
- Optional search-plan approval/editing pause before job retrieval.
- Adzuna job search exposed as a LangChain `@tool`; the graph currently invokes the tool directly.
- Demo mode with labelled local job fixtures for repeatable testing without Adzuna credentials.
- Posting deduplication using the job URL, with a title/company/location fallback.
- Up to two search-broadening retries when the result pool is below the configured quality threshold.
- Deterministic analysis of posting counts, employers, salary disclosures, annualised pay, skill mentions, seniority, and work mode.
- Pydantic-validated market report with backend JSON and Markdown exports.
- React/Vite UI with landing, working, clarification, plan-approval, and results phases.
- Animated Cobe globe with a location marker; known cities use a coordinate lookup and other locations can be geocoded through Open-Meteo.
- SQLite storage for research sessions and completed report data.

## System architecture

![Talent Market Scout system architecture](docs/system-architecture.png)

At a high level, the browser sends JSON requests to the FastAPI backend through `/api/v1`. FastAPI validates the request and invokes the compiled LangGraph workflow. The graph calls the jobs tool, deduplicates the returned postings, checks the result count, performs the current rule-based analysis, and creates a Pydantic report. FastAPI stores the session and report data in SQLite and returns the relevant status or report identifier to the frontend.

The graph checkpoint is stored separately by LangGraph `MemorySaver` in process memory. SQLite stores the application session and report records; it does **not** persist the LangGraph checkpoint itself.

For component boundaries and decisions, see [System Architecture](docs/ARCHITECTURE.md).

## How it works

1. **Submit a request.** The user enters a role and location, with optional seniority, work mode, currency, and additional context.
2. **Validate the request.** FastAPI validates the request using `ResearchRequest`. Role and location are required fields.
3. **Assess clarity.** The current rule checks whether the role contains at least two words. A one-word role, such as `Engineer`, triggers a clarification pause. The current HTTP request model rejects a blank location before the graph runs; it does not normally reach the graph's missing-location clarification branch.
4. **Clarify when needed.** LangGraph pauses using `interrupt()`. The frontend displays the question. The user submits an answer to the resume endpoint, and FastAPI resumes the existing thread using `Command(resume=...)` and the stored `thread_id`.
5. **Create the research plan.** The plan includes title variants, a location, a 90-day date-range label, a target count, search-query variants, Adzuna as the source, and analysis dimensions.
6. **Approve the plan when enabled.** When `approve_plan` is true, the graph pauses so the user can approve or edit the proposed plan. The current frontend sets `approve_plan: true` when starting a search.
7. **Search and deduplicate.** The graph invokes `search_jobs` for the planned queries. `DEMO_MODE=true` uses labelled fixtures; `DEMO_MODE=false` calls Adzuna. Returned postings are deduplicated by URL, or by title/company/location when a URL is missing.
8. **Check search quality.** The graph checks whether it has enough unique postings. The current threshold is `min(target_postings, 20)`. If the threshold is not reached, the graph broadens the query and retries up to two times.
9. **Analyse the collected postings.** Python functions calculate posting distributions, employer counts, salary summaries where salary is disclosed, and keyword-based skill frequencies. Postings are grouped into sequential chunks of up to 200; the current retrieval path caps the final posting list at 200.
10. **Generate and save the report.** Pydantic validates the `ResearchReport`. The backend creates Markdown using `backend/app/reporting.py` and stores the report JSON and Markdown alongside the session metadata in SQLite.

The current process is deterministic rather than Gemini-driven. The UI's loading animation is a visual progress sequence; the backend does not currently stream live node progress to the browser.

See [How It Works](docs/HOW_IT_WORKS.md) and [System Flow](docs/SYSTEM_FLOW.md) for more detail.

## LangGraph workflow

![Talent Market Scout LangGraph workflow](docs/system-flow.png)

The main nodes are:

| Node | Responsibility |
|---|---|
| `intake_request` | Validates the request and initializes retry counters, warnings, assumptions, and progress. |
| `assess_clarity` | Checks whether the role is specific enough under the current rule. |
| `clarify_request` | Pauses for missing context and merges the user's answer into the request. |
| `create_research_plan` | Creates title variants, search queries, date range, and analysis dimensions. |
| `approve_research_plan` | Optionally pauses for plan approval or edits. |
| `research_with_tools` | Invokes the Adzuna jobs tool, collects postings, captures warnings, and deduplicates results. |
| `check_research_quality` | Checks the collected posting count against the current threshold or retry limit. |
| `broaden_search` | Adds a broader query and increments the retry count. |
| `analyse_in_batches` | Validates postings, processes sequential chunks of up to 200, and creates evidence records. |
| `generate_structured_report` | Calculates report metrics and creates the Pydantic `ResearchReport`. |

The graph uses conditional routing for clarification/continue and broaden/analyse decisions. Search broadening is limited to two retries. Batch processing is sequential; it does not currently use LangGraph's `Send` API for parallel fan-out.

## Technology stack

| Area | Technology | Purpose |
|---|---|---|
| Frontend | React, Vite, JavaScript, CSS | Search form, workflow screens, and results UI |
| Globe | Cobe, Open-Meteo geocoding fallback | Animated globe and location marker |
| Backend | Python, FastAPI | REST API and application orchestration |
| Workflow | LangGraph `StateGraph` | Research nodes, routing, pauses, and resume |
| Jobs integration | LangChain Core `@tool`, Adzuna API | Job-posting retrieval |
| Validation | Pydantic | Request, plan, posting, and report schemas |
| Persistence | SQLite | Research session and report storage |
| Checkpointing | LangGraph `MemorySaver` | In-memory paused graph state |
| Optional LLM adapter | Gemini (`langchain-google-genai`) | Adapter is present but not invoked by the current graph |
| Deployment | Render and Vercel | Backend and frontend hosting |

## Project structure

```text
.
├── README.md
├── ARCHITECTURE.md
├── render.yaml
├── backend/
│   ├── .env.example
│   ├── requirements.txt
│   ├── app/
│   │   ├── main.py          # FastAPI routes, graph invocation and resume handling
│   │   ├── graph.py         # LangGraph nodes, edges, routing and compilation
│   │   ├── models.py        # Pydantic models and ResearchState TypedDict
│   │   ├── tools.py         # Adzuna search_jobs LangChain tool and demo mode
│   │   ├── llm.py           # Optional Gemini adapter (not wired into the active graph)
│   │   ├── data.py          # Local demo job fixtures
│   │   ├── reporting.py     # Full Markdown report generation
│   │   ├── database.py      # SQLite sessions and reports
│   │   └── security.py      # Security helpers; verify integration before relying on them
│   └── tests/
├── frontend/
│   ├── src/
│   │   ├── main.jsx         # React application and API-connected screens
│   │   ├── market-globe.jsx # Cobe globe and location marker
│   │   └── styles.css       # Visual system and responsive layout
│   ├── package.json
│   ├── vite.config.js
│   └── vercel.json
├── samples/
│   ├── clear_request.json
│   ├── clear_request.md
│   ├── ambiguous_request.json
│   └── ambiguous_request.md
└── docs/
    ├── ARCHITECTURE.md
    ├── HOW_IT_WORKS.md
    ├── SYSTEM_FLOW.md
    ├── API_AND_DATA.md
    ├── LIMITATIONS_AND_NEXT_STEPS.md
    ├── implementation-notes.md
    ├── contract-mapping.md
    ├── build-status.md
    ├── demo-script.md
    ├── system-architecture.png
    └── system-flow.png
```

## Run locally

### Requirements

- Python 3.11 or a compatible version supported by the backend dependencies.
- Node.js 18 or later.
- npm.

### Backend (Windows PowerShell)

Run these commands from the repository root:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r backend/requirements.txt
Copy-Item backend\.env.example backend\.env
python -m uvicorn backend.app.main:app --reload --port 8000
```

If PowerShell blocks environment activation, use the Python executable directly from `.venv` or adjust the local execution policy for your development environment.

### Frontend

Open a second terminal:

```powershell
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173`. The Vite development proxy forwards `/api` requests to `http://localhost:8000`.

## Environment configuration

Copy `backend/.env.example` to `backend/.env` and add credentials locally. Do not commit `backend/.env` or real API keys.

### Demo mode

```env
DEMO_MODE=true
```

Demo mode uses local fixtures from `backend/app/data.py`. These are labelled demo data and must not be presented as current labour-market data.

### Live Adzuna search

```env
DEMO_MODE=false
ADZUNA_APP_ID=your_app_id
ADZUNA_APP_KEY=your_app_key
ADZUNA_COUNTRY=in
ADZUNA_GLOBAL_COUNTRIES=us,gb,ca,au,in,sg
```

The search tool maps common locations to Adzuna country codes, tries location variants for supported cities, and uses `ADZUNA_COUNTRY` as a fallback when a country cannot be inferred. `ADZUNA_APP_ID` and `ADZUNA_APP_KEY` must remain on the backend.

### Gemini configuration status

The repository includes these optional settings:

```env
LLM_PROVIDER=gemini
GOOGLE_API_KEY=your_google_api_key
LLM_MODEL=gemini-2.0-flash
```

`backend/app/llm.py` can construct a Gemini model, bind the `search_jobs` tool, and request structured output. However, the active `main.py` and `graph.py` do not call `build_model()` in the reviewed version. The deployed Render blueprint sets `LLM_PROVIDER=none`. A valid Gemini key by itself therefore does not make the current research workflow use Gemini.

The application database path is configured by `DATABASE_URL` in the environment template, but the current `database.py` uses a module-relative SQLite file path. Review this before assuming the `DATABASE_URL` variable changes the database location.

## API reference

Start the backend and open the interactive Swagger page at `http://127.0.0.1:8000/docs`.

| Method | Endpoint | Purpose |
|---|---|---|
| `GET` | `/health` | Service health and provider-mode labels |
| `POST` | `/api/v1/research` | Validate a request and start a graph run |
| `POST` | `/api/v1/research/{research_id}/resume` | Resume a clarification or plan-approval pause |
| `GET` | `/api/v1/research/{research_id}` | Retrieve a stored session |
| `GET` | `/api/v1/research` | List recent research sessions |
| `GET` | `/api/v1/reports/{report_id}` | Retrieve the structured report JSON |
| `GET` | `/api/v1/reports/{report_id}/export?format=json` | Export JSON |
| `GET` | `/api/v1/reports/{report_id}/export?format=markdown` | Export the full Markdown report |
| `POST` | `/api/scout` | Legacy compatibility route |

The start and resume endpoints run the graph synchronously in the request. There is no Server-Sent Events progress endpoint in the current backend.

## Example requests

### Clear request

```json
{
  "role": "Data Analyst",
  "location": "Bangalore, India",
  "details": "Focus on analytics, dashboards and business intelligence roles.",
  "seniority": "Senior",
  "work_mode": "Hybrid",
  "currency": "INR",
  "target_postings": 10,
  "approve_plan": false
}
```

This request should skip clarification because the role contains two words. Setting `approve_plan` to `false` skips the approval pause when calling the API directly. The current frontend overrides this field to `true` when submitting from the UI.

### Ambiguous request

```json
{
  "role": "Engineer",
  "location": "Texas",
  "target_postings": 10,
  "approve_plan": true
}
```

Under the current clarity rule, the one-word role triggers a clarification question. `location` is required by the Pydantic request model, so an empty location is rejected at request validation rather than normally reaching the graph's location-clarification branch.

### Resume after clarification

The response includes a `research_id` and a `pending_questions` list. Submit the answers to:

```text
POST /api/v1/research/{research_id}/resume
```

Example body:

```json
{
  "answers": {
    "role": "Software Engineer"
  }
}
```

### Resume after plan approval

Use the same resume endpoint with an approval decision. An edited plan can be sent in the `plan` field.

```json
{
  "approved": true
}
```

### Retrieve and export a report

```text
GET /api/v1/reports/{report_id}
GET /api/v1/reports/{report_id}/export?format=json
GET /api/v1/reports/{report_id}/export?format=markdown
```

## Testing and verification

Run backend tests from the repository root:

```powershell
python -m pytest -q
python -m compileall -q backend\app
```

Build the frontend:

```powershell
cd frontend
npm install
npm run build
```

Manually verify the end-to-end browser flow:

```text
Landing → Search → Clarification (when needed) → Plan approval → Working → Results → New search
```

Use browser DevTools Network to inspect requests to `/api/v1/research`, `/api/v1/research/{research_id}/resume`, and `/api/v1/reports/{report_id}`. The animated loading sequence is frontend UI behaviour; it is not a stream of backend graph events.

## Deployment

The repository includes `render.yaml` for the FastAPI backend and `frontend/vercel.json` for the React/Vite frontend.

### Backend – Render

1. Push the repository to GitHub.
2. Create a Render Blueprint and select the repository so Render can detect `render.yaml`.
3. Set the private environment variables in Render, including `ADZUNA_APP_ID`, `ADZUNA_APP_KEY`, and `FRONTEND_ORIGIN`.
4. Deploy the service.
5. Verify `https://YOUR-BACKEND.onrender.com/health` and `https://YOUR-BACKEND.onrender.com/docs`.

The current blueprint uses `DEMO_MODE=false`, sets `ADZUNA_COUNTRY=in`, and sets `LLM_PROVIDER=none`.

### Frontend – Vercel

1. Import the same GitHub repository into Vercel.
2. Set the project root directory to `frontend`.
3. Set the frontend environment variable:

```env
VITE_API_BASE=https://YOUR-BACKEND.onrender.com/api/v1
```

4. Deploy the frontend.
5. Set the exact Vercel origin in Render's `FRONTEND_ORIGIN` variable and redeploy the backend.
6. Test a complete search from the deployed frontend.

Never put `ADZUNA_APP_ID`, `ADZUNA_APP_KEY`, or `GOOGLE_API_KEY` in Vercel. Provider secrets belong on the backend only.

Known project URLs at the time this README was prepared:

- Frontend: <https://frontend-eight-brown-40.vercel.app/>
- Backend health: <https://talent-market-scout-xdt4.onrender.com/health>
- Backend Swagger: <https://talent-market-scout-xdt4.onrender.com/docs>

Update these links if the deployments change.

## Samples and documentation

The current `samples/` directory contains a clear and an ambiguous **request journey** in JSON and Markdown. These are useful examples of the inputs and expected interaction, but they are not complete generated market-report artefacts. Also, the current clarity rule asks for a more specific role when `role` is one word; for `Engineer` + `Texas`, it does not ask for the location because `Texas` is already present. Update the ambiguous sample question list to match that behaviour. For the assessment requirement, run both examples and add each actual final report JSON and full Markdown output, plus the clarification answers for the ambiguous run. Clearly label any fixture-based output as demo data.

Documentation:

- [Architecture overview](ARCHITECTURE.md)
- [Detailed system architecture](docs/ARCHITECTURE.md)
- [How it works](docs/HOW_IT_WORKS.md)
- [System flow and decisions](docs/SYSTEM_FLOW.md)
- [API and data models](docs/API_AND_DATA.md)
- [Implementation notes](docs/implementation-notes.md)
- [Frontend/backend contract mapping](docs/contract-mapping.md)
- [Assessment build status](docs/build-status.md)
- [Limitations and next steps](docs/LIMITATIONS_AND_NEXT_STEPS.md)
- [Demo walkthrough](docs/demo-script.md)

## Limitations and next steps

- **Gemini is not connected to the active graph.** The adapter exists, but active research planning, tool orchestration, and report calculations use deterministic Python logic.
- **Tool calling is not model-directed.** `search_jobs` is a LangChain `@tool`, but the graph calls `search_jobs.invoke()` directly rather than asking Gemini to choose and call tools.
- **Paused checkpoints are in memory.** `MemorySaver` does not survive a backend restart, even though SQLite session metadata remains.
- **Typed state needs alignment.** The graph returns/uses `is_clear` and `status`, but these keys are not declared in the current `ResearchState` `TypedDict`. Verify and align the schema with the running LangGraph version.
- **Batching is sequential and capped.** The graph groups postings into batches of up to 200, but retrieval truncates the result set at 200 and the code does not use LangGraph `Send` parallel fan-out.
- **Search retries are not LLM retries.** Up to two retries broaden the job search when there are too few postings. There is no active malformed-LLM-output retry or fallback-model mechanism.
- **Markdown preview is limited.** The backend generates a full Markdown export, but the frontend Markdown tab currently displays only `report.summary`.
- **Progress is not streamed.** The frontend animates loading stages, while the backend returns after each synchronous graph invocation or pause; no SSE stage stream is implemented.
- **Hiring outlook and skill extraction are heuristic.** Skills are detected using a fixed alias list and keyword matching. Hiring outlook is selected using posting-count and skill-frequency thresholds.
- **Salary data can be incomplete.** The analysis uses salary values disclosed in postings. Hourly values are annualised using 2,080 hours and monthly values using 12 months. Global searches can combine different currencies; the output warns that such values are not currency-converted.
- **Security helpers need integration review.** `backend/app/security.py` exists, but do not assume its protections are active in the request path without confirming where it is called and testing it.

See [Limitations and Next Steps](docs/LIMITATIONS_AND_NEXT_STEPS.md) for a prioritised improvement plan.

## Security and submission checklist

Before making the repository public:

- Keep real credentials in local `.env` files or the backend hosting provider's secret environment settings.
- Commit only placeholder values in `backend/.env.example`.
- Never expose Adzuna or Gemini secret keys in frontend/Vercel variables.
- Do not commit the confidential Joveo assessment PDF.
- Check the current repository and Git history for accidentally committed secrets.
- Verify that the GitHub repository, write-up, and demo links are publicly accessible to the intended reviewers.
- Confirm sample reports are real outputs from the code and are labelled clearly when generated from demo fixtures.

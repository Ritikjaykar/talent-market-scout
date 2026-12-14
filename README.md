# Talent Market Scout

Talent Market Scout is a human-in-the-loop LangGraph application for researching talent markets from job postings. A user enters a role and location, the agent clarifies missing scope when necessary, prepares a search plan, retrieves postings from Adzuna, analyses demand, pay and skills, and returns an evidence-backed market brief.

The project includes a React/Vite frontend and a FastAPI/LangGraph backend. The frontend is connected to the backend through the `/api/v1` API and includes the animated Cobe globe, location pinning, loading workflow, clarification pause, plan approval pause, responsive layouts, and result export controls.

## Features

- Typed LangGraph `StateGraph` with explicit routing.
- Human-in-the-loop clarification using a resumable session.
- Optional research-plan approval before fetching jobs.
- Adzuna jobs API exposed through a LangChain `@tool`.
- Duplicate removal and up to two search broadening retries.
- Structured Pydantic market reports with JSON and Markdown export.
- Parallel-ready batch analysis for large posting sets.
- React/Vite interface with responsive landing, search, pause, loading, and results screens.
- Animated globe with right-to-left rotation, orbiting blue status dot, and location marker.
- Demo mode with local fixtures for repeatable testing without API credentials.

## Project structure

```text
backend/
  app/
    graph.py       LangGraph workflow and routing
    main.py        FastAPI routes
    models.py      Typed request, plan, posting and report models
    tools.py       Adzuna jobs API tool
    data.py        Demo job fixtures
    reporting.py   Markdown report export
  tests/           Backend tests
frontend/
  src/
    main.jsx       React application and API-connected screens
    market-globe.jsx  Animated Cobe globe and marker logic
    styles.css     Visual system and responsive layout
samples/           Clear and ambiguous sample runs
docs/              Architecture, implementation notes and demo script
```

## Requirements

- Python 3.11+
- Node.js 18+
- npm
- Optional Adzuna credentials for live job data
- Optional Google Gemini credentials for provider-backed LLM behaviour

## Run locally

From the repository root, create and activate the Python environment:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r backend/requirements.txt
Copy-Item backend\.env.example backend\.env
```

Start the backend in PowerShell 1:

```powershell
python -m uvicorn backend.app.main:app --reload --port 8000
```

Install and start the React frontend in PowerShell 2:

```powershell
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173`. The Vite development proxy forwards `/api` requests to `http://localhost:8000`.

## Configuration

Copy `.env.example` to `backend/.env`. Never commit `backend/.env` or any API key.

For deterministic local demo data:

```text
DEMO_MODE=true
```

Demo postings are clearly labelled as fixtures and are not current market data.

For live Adzuna research:

```text
DEMO_MODE=false
ADZUNA_APP_ID=your_id
ADZUNA_APP_KEY=your_key
ADZUNA_COUNTRY=us
ADZUNA_GLOBAL_COUNTRIES=us,gb,ca,au,in,sg
```

The API key remains server-side. The country is inferred from locations such as `Bangalore, India`, `Tokyo, Japan`, and `Austin, Texas`; `ADZUNA_COUNTRY` is used as the fallback.

Gemini is optional:

```text
LLM_PROVIDER=gemini
GOOGLE_API_KEY=your_key
LLM_MODEL=gemini-2.0-flash
```

## Swagger API testing

With the backend running, open `http://127.0.0.1:8000/docs`.

Recommended flow:

1. Use `GET /health` and confirm `ok: true`.
2. Use `POST /api/v1/research` with a role, location, target count, and optional seniority/work mode.
3. If the response is `needs_clarification`, use `POST /api/v1/research/{research_id}/resume` with the returned question IDs.
4. If the response is `needs_approval`, resume with `approved: true` and the returned `pending_plan`.
5. Use `GET /api/v1/reports/{report_id}` for JSON.
6. Use `GET /api/v1/reports/{report_id}/export?format=markdown` for Markdown.

Example clear request:

```json
{
  "role": "Data Analyst",
  "location": "Bangalore",
  "details": "Focus on analytics, dashboards and business intelligence roles.",
  "seniority": "Senior",
  "work_mode": "Hybrid",
  "currency": "INR",
  "target_postings": 10,
  "approve_plan": false
}
```

With live Adzuna data, a completed report contains postings and evidence whose source is labelled `Adzuna (IN)` or the relevant country code. If the provider is unreachable, the API returns a safe `partial` report with warnings instead of claiming live results.

## Verification

Run backend tests from the repository root:

```powershell
python -m pytest -q
```

The tests cover health, location handling, clear research, ambiguous clarification and resume, plan approval, report persistence, history, and Markdown export.

Compile-check the backend:

```powershell
python -m compileall -q backend\app
```

Build the React frontend:

```powershell
cd frontend
npm run build
```

The browser flow to verify manually is:

```text
Landing → Search → Clarification (when needed) → Plan approval (when enabled) → Loading → Results → New search
```

For frontend/backend connectivity, use browser DevTools Network and confirm requests to:

```text
POST /api/v1/research
POST /api/v1/research/{research_id}/resume
GET  /api/v1/reports/{report_id}
```

## Deploy with Render and Vercel

The repository includes `render.yaml` for the FastAPI backend and `frontend/vercel.json` for the React/Vite frontend.

### Deploy the backend to Render

1. Push the repository to GitHub.
2. In Render, create a new Blueprint and select this repository.
3. Render will detect `render.yaml` and create the API service.
4. Add the private environment variables in the Render dashboard:

```text
ADZUNA_APP_ID
ADZUNA_APP_KEY
FRONTEND_ORIGIN=https://your-frontend.vercel.app
```

5. Deploy and verify:

```text
https://your-backend.onrender.com/health
https://your-backend.onrender.com/docs
```

The health response must contain `"ok": true`.

### Deploy the frontend to Vercel

1. Create a new Vercel project from the same GitHub repository.
2. Set the project root directory to `frontend`.
3. Add this environment variable in Vercel:

```text
VITE_API_BASE=https://your-backend.onrender.com/api/v1
```

4. Deploy the project.
5. Add the final Vercel URL to Render's `FRONTEND_ORIGIN` variable and redeploy the backend.

Then verify the complete flow from the Vercel URL: landing page, search, clarification or plan approval, results, JSON/Markdown export, and `New search`.

Never put `ADZUNA_APP_ID`, `ADZUNA_APP_KEY`, or `GOOGLE_API_KEY` in Vercel. They belong only in Render's backend environment.

## Samples and documentation

- `samples/clear_request.json` and `samples/clear_request.md`
- `samples/ambiguous_request.json` and `samples/ambiguous_request.md`
- `ARCHITECTURE.md`
- `docs/architecture.md`
- `docs/implementation-notes.md`
- `docs/demo-script.md`
- `frontend/README.md`

## Limitations and trade-offs

- Demo mode is illustrative and must not be presented as current labour-market data.
- Live salary quality depends on what each job posting discloses.
- Provider availability, rate limits, and country coverage can affect results.
- The local checkpointer is in memory, so a paused graph run does not survive a backend restart.
- The frontend is a Vite React application; production deployment requires setting `VITE_API_BASE` to the deployed API URL or configuring an equivalent reverse proxy.

## Submission safety

Before publishing, verify that the public repository contains no API keys, `.env` files, or confidential assessment documents. Keep only `.env.example` with placeholder values.

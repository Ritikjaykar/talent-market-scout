# Talent Market Scout

Talent Market Scout is a human-in-the-loop LangGraph agent for the Joveo assessment. It accepts a role and location, asks for missing scope, creates a search plan, retrieves job postings, removes duplicates, retries a thin search up to twice, and produces an evidence-backed talent market brief.

The brief answers the assessment questions:

- How many relevant jobs are open and how recent are they?
- Which employers are hiring?
- What salary median and middle-50% band are visible?
- Which skills appear most often, with spelling variants merged?
- Is the market Favourable, Competitive, or Hard to fill?

## Run locally

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r backend/requirements.txt
Copy-Item backend\.env.example backend\.env
python -m uvicorn backend.app.main:app --reload --port 8000
```

In a second VS Code terminal:

```powershell
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173`.

## Demo mode

`DEMO_MODE=true` is the default. It uses clearly labelled local job fixtures so the complete graph works without credentials. These are not current market facts.

For live research set `DEMO_MODE=false` and add free Adzuna credentials to `backend/.env`:

```text
ADZUNA_APP_ID=your_id
ADZUNA_APP_KEY=your_key
ADZUNA_COUNTRY=us
ADZUNA_GLOBAL_COUNTRIES=us,gb,ca,au,in,sg
```

Gemini is supported as an optional LLM provider. Set `LLM_PROVIDER=gemini`, add `GOOGLE_API_KEY`, and choose a model such as `gemini-2.0-flash`. When no LLM key is configured, deterministic analysis keeps local demo mode usable.

The API key stays server-side and must never be committed. The country is inferred from the location entered in the UI, for example `Bangalore, India`, `Tokyo, Japan`, or `Austin, Texas`. If the location has no recognized country, `ADZUNA_COUNTRY` is used as the fallback. Use `Global` to query the configured list of countries.

## Assessment architecture

- `backend/app/models.py`: typed request, posting, salary, skill, outlook, and report schemas.
- `backend/app/graph.py`: explicit `StateGraph`, clarification interrupt, plan approval interrupt, retry routing, batch analysis, and structured report generation.
- `backend/app/tools.py`: LangChain `@tool` for Adzuna job retrieval.
- `backend/app/data.py`: local demo postings.
- `backend/app/reporting.py`: readable Markdown export.
- `frontend/src/main.jsx`: role/location intake, human-in-the-loop screens, and talent brief UI.
- `frontend/src/market-globe.jsx`: animated Cobe globe and location marker.

## Tests

```powershell
python -m unittest discover -s backend/tests -p "test_*.py" -v
```

Run the frontend build from its own folder:

```powershell
cd frontend
npm run build
```

The tests cover the clear path, ambiguous clarification and same-thread resume, plan approval, health, persistence, and Markdown export.

## Honest limitations

- Demo mode is illustrative, not live labour-market data.
- Live salary quality depends on what the jobs API discloses.
- The local checkpointer is in memory, so a paused graph run does not survive a backend restart.
- The optional LLM adapter is present for a provider-backed walkthrough; deterministic analysis keeps local setup reliable when no LLM key is configured.

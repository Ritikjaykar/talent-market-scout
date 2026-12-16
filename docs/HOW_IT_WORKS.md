# How Talent Market Scout Works

This document follows the current implementation in `backend/app/` and `frontend/src/`.

## 1. User input and frontend

The React/Vite frontend asks for a job role and location, with optional context such as seniority, work mode, and currency. It sends JSON requests to the backend using the API helper in `frontend/src/main.jsx`.

The main UI phases are:

- **Landing:** collect the role and location.
- **Working:** show the current loading/progress presentation.
- **Clarify:** display a question returned by the backend.
- **Plan:** display the proposed search plan and collect approval or edits.
- **Results:** display the structured report.

The current frontend sets `approve_plan: true` and `target_postings: 40` when it starts a request. The frontend loading presentation is animated locally; it is not fed by a backend event stream.

## 2. Location globe

`MarketGlobe` uses Cobe to render the rotating globe and pin. The frontend has a lookup for common locations and uses Open-Meteo geocoding when it needs coordinates for a location not in that lookup. The globe is a visual representation of the user-entered location; it does not determine the Adzuna search results.

## 3. API intake

`POST /api/v1/research` accepts a `ResearchRequest`. Pydantic validates required role/location fields and optional preferences. FastAPI creates a research ID and a thread ID, then invokes the graph with that thread ID.

## 4. Clarity check and clarification pause

`assess_clarity` currently checks whether the role contains at least two words. A one-word role triggers a clarification question. The request model requires a non-empty location of at least two characters, so a blank location is rejected before this graph clarity check through the HTTP API.

If clarification is required:

1. `clarify_request` calls `interrupt()` with the pending questions.
2. FastAPI returns `needs_clarification` and the question data.
3. The frontend renders the clarification screen.
4. The user submits answers to `/api/v1/research/{research_id}/resume`.
5. FastAPI loads the session's thread ID and calls `graph.invoke(Command(resume=payload), config=...)`.
6. The graph continues from its saved checkpoint.

## 5. Search plan and approval

`create_research_plan` creates:

- Role title variants: original, senior, and junior variants.
- The requested location.
- A `last 90 days` date-range label.
- The target posting count.
- Search queries using the role and optional seniority/work-mode text.
- Adzuna as the stated data source.
- Demand, compensation, and skills as analysis dimensions.

When plan approval is enabled, `approve_research_plan` pauses with `interrupt()`. The UI can submit approval or an edited plan to the same resume endpoint.

## 6. Job retrieval

`search_jobs` is a LangChain `@tool` in `backend/app/tools.py`.

- With `DEMO_MODE=true`, it returns local fixtures labelled as demo data.
- With `DEMO_MODE=false`, it sends requests to the Adzuna Jobs API using backend credentials.
- It maps known city/country aliases to Adzuna country codes and tries provider-friendly location variants.
- Each call is bounded to at most 200 returned records.

The graph currently calls `search_jobs.invoke(...)` directly. It does not invoke Gemini to decide when or how to call this tool.

## 7. Deduplication and retry logic

The graph searches the first 12 plan queries. It removes duplicate postings using the URL; when there is no URL, it uses a combination of title, company, and location.

The quality check uses:

```python
len(postings) >= min(target_postings, 20) or retry_count >= max_retries
```

The maximum retry count is 2. If the threshold is not reached, the graph adds a broader query and searches again. The current graph truncates the final unique posting list to 200.

## 8. Analysis and report generation

The current analysis uses deterministic Python logic:

- Counts the collected postings and top employers.
- Counts recent postings based on the posted date.
- Detects skills using a fixed alias list and keyword matching against titles/descriptions.
- Annualises hourly values using 2,080 hours and monthly values using 12 months; it uses available salary values and excludes undisclosed salaries.
- Assigns a heuristic hiring-outlook label based on posting volume and skill frequency.
- Creates per-posting evidence records from the retrieved posting details.

The final data is validated through the Pydantic `ResearchReport` model. `backend/app/reporting.py` converts the report to Markdown. The API stores the report JSON and Markdown in SQLite.

## 9. Gemini status

`backend/app/llm.py` defines `build_model()`. It can create a Gemini chat model, bind `search_jobs`, and request structured output. The reviewed `main.py` and `graph.py` do not call `build_model()`. The active workflow is therefore not Gemini-powered in this source version.

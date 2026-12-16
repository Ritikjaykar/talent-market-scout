# API and Data Reference

## API routes

The reviewed FastAPI application exposes these routes:

| Method | Route | Purpose |
|---|---|---|
| `GET` | `/health` | Returns health and configured demo/LLM/search labels. The LLM label does not prove Gemini is invoked. |
| `POST` | `/api/v1/research` | Validates a `ResearchRequest`, creates research/thread IDs, invokes the graph, and returns a pause status or report ID. |
| `POST` | `/api/v1/research/{research_id}/resume` | Accepts clarification answers or plan approval/edits and resumes the stored graph thread. |
| `GET` | `/api/v1/research/{research_id}` | Returns the stored session record. |
| `GET` | `/api/v1/research` | Lists recent sessions. |
| `GET` | `/api/v1/reports/{report_id}` | Returns structured report JSON. |
| `GET` | `/api/v1/reports/{report_id}/export?format=json` | Returns JSON. |
| `GET` | `/api/v1/reports/{report_id}/export?format=markdown` | Returns the generated full Markdown report. |
| `POST` | `/api/scout` | Legacy compatibility route. |

The start/resume endpoints invoke the graph synchronously. There is no SSE endpoint in the reviewed implementation.

## Request model

`ResearchRequest` fields:

| Field | Meaning |
|---|---|
| `role` | Required role string; 2–160 characters. |
| `location` | Required location string; 2–160 characters. |
| `details` | Optional additional context; maximum 600 characters. |
| `seniority` | Optional seniority context; maximum 80 characters. |
| `work_mode` | Optional work-mode context; maximum 40 characters. |
| `currency` | Display currency; defaults to `USD`. |
| `target_postings` | Desired posting count; 10–200. |
| `approve_plan` | Whether the graph should pause for plan approval. |

## Resume model

`ClarificationResumeRequest` accepts one of:

- `answers`: dictionary of clarification answers.
- `approved`: boolean plan decision.
- `plan`: edited research plan dictionary.

At least one of these must be supplied.

Example clarification body:

```json
{"answers": {"role": "Software Engineer"}}
```

Example approval body:

```json
{"approved": true}
```

## Graph state

`ResearchState` is a `TypedDict` with `total=False`. Declared keys include:

- IDs: `thread_id`, `research_id`.
- Request and interaction: `request`, `clarification_questions`, `clarification_answers`.
- Plan: `research_plan`, `plan_approval_required`, `plan_approved`, `search_queries`.
- Retrieval/evidence: `postings`, `evidence_items`.
- Quality/retry: `retry_count`, `max_retries`, `research_quality`.
- Diagnostics: `warnings`, `assumptions`, `progress`.
- Analysis/output: `batch_analyses`, `final_report`, `report_id`, `_resume_payload`.

**Schema alignment issue:** Graph node functions also return/use `is_clear` and `status`, but these keys are not declared in the current `ResearchState` TypedDict. Align the schema with the node outputs and verify the behaviour against the deployed LangGraph version.

## Report structure

`ResearchReport` and its nested Pydantic models represent:

- Report/research IDs and generation timestamp.
- Request summary and overall summary.
- Demand and posting counts, recent posting count, top employers, retry count.
- Compensation currency, disclosed posting count, disclosure rate, median, middle-50% values, and notes.
- Skills with posting counts, shares, confidence labels, and evidence IDs.
- Insights and recommendations.
- Hiring outlook label and reason.
- Run notes: questions, answers, assumptions, warnings, retries, and batch count.
- Posting records, source/evidence records, and limitations.

## Analysis details

- Posting recency counts postings within the last 30 days when a parseable posting date is available.
- Skills are found by regex keyword matching against title, description, and available skills text, using a fixed alias list.
- Hourly salary values are annualised using 2,080 hours; monthly salary values are multiplied by 12; other values are treated as annual.
- Global mode can combine local currencies and explicitly warns that the values are not converted to one currency.
- Hiring outlook is heuristic: fewer than 10 postings maps to `Hard to fill`; otherwise a highly concentrated top skill can map to `Competitive`; remaining results map to `Favourable`.

## Persistence

`backend/app/database.py` uses SQLite tables for `research_sessions` and `reports`. The session table stores the research ID, thread ID, request, status, pending-interrupt metadata, progress, and report ID. The reports table stores report JSON and generated Markdown.

LangGraph `MemorySaver` checkpoint data is separate and in memory. It is not stored in the SQLite tables.

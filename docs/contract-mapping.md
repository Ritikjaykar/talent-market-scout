# Frontend / Backend Contract Mapping

The frontend calls the FastAPI backend through the `api()` helper in `frontend/src/main.jsx`. `VITE_API_BASE` can point to the deployed API prefix; in local development the Vite proxy forwards `/api` to `http://localhost:8000`.

| Backend route/model | Frontend behaviour |
|---|---|
| `POST /api/v1/research` → `ResearchSessionResponse` | Starts a run. The UI reads `status`, `pending_questions`, `pending_plan`, and `report_id` to select the next phase. |
| `POST /api/v1/research/{research_id}/resume` | Submits clarification answers or plan approval/edit payload to the same research session. |
| `GET /api/v1/reports/{report_id}` | Fetches the Pydantic report used by the results view. |
| `GET /api/v1/reports/{report_id}/export?format=json` | Backend JSON export. |
| `GET /api/v1/reports/{report_id}/export?format=markdown` | Backend full Markdown export. |
| `GET /api/v1/research` | Lists stored sessions; not necessarily shown in the current primary UI. |
| `GET /health` | Health check. |

## Important UI details

- The current `start()` function overrides `approve_plan` to `true` and `target_postings` to `40`.
- The current frontend displays a clarification panel when the API returns `needs_clarification`.
- The plan screen is shown when the API returns `needs_approval`.
- The current Markdown tab uses `report.summary`; it does not display the full Markdown export endpoint.
- The working animation is local UI behaviour; the backend does not stream graph node events.

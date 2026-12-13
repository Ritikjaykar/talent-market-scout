# Backend contract mapping

This mapping records the existing FastAPI contract before the frontend refresh. The backend remains unchanged.

| Backend route/model | Frontend use |
|---|---|
| `POST /api/v1/research` → `ResearchSessionResponse` | Start a run; branch to `needs_clarification`, `needs_approval`, or search progress using `status`, `pending_questions`, `pending_plan`, and `report_id`. |
| `POST /api/v1/research/{research_id}/resume` → `ResearchSessionResponse` | Resume clarification with `{answers}` or approve/edit the plan with `{approved, plan}`. |
| `GET /api/v1/reports/{report_id}` → `ResearchReport` | Render the real results screen. |
| `GET /api/v1/reports/{report_id}/export?format=json\|markdown` | Export buttons. |
| `GET /api/v1/research` | Existing history endpoint; not required by the current shell. |
| `ResearchRequest` | `role`, `location`, optional `details`, `seniority`, `work_mode`, `currency`, `target_postings`, `approve_plan`. |
| `ResearchPlan` | `title_variants`, `location`, `date_range`, `target_postings`, `queries`, `source`, `analysis_dimensions`. |
| `ResearchReport.demand` | Posting count, recent count, top employers, retry count. |
| `ResearchReport.compensation` | Currency, annualized values, disclosure count/rate, median, middle 50% range. |
| `ResearchReport.skills` and `insights` | Skills bars, confidence labels, evidence-backed signals. |
| `ResearchReport.postings` | Open-position cards and filters; each row links to `url`. |
| `ResearchReport.run_notes` | Questions, answers, assumptions, warnings, batches, and retries. |

The existing backend returns a single response after each graph invocation rather than an SSE stream. The frontend therefore animates the visible workflow while preserving the actual pause/resume and report payloads.

# Implementation Status (Reviewed Source Snapshot)

This page records what is present in the reviewed repository source. Re-run the checks on the exact commit being submitted.

## Implemented in the reviewed source

- FastAPI backend with `/api/v1` research, resume, session, report, export, and health routes.
- LangGraph `StateGraph` with `ResearchState` TypedDict.
- Clarification pause with `interrupt()` and `Command(resume=...)` resume path using the stored thread ID.
- Optional search-plan approval pause.
- Conditional clarity and search-quality routing.
- Up to two search-broadening retries.
- Adzuna `search_jobs` LangChain `@tool` and labelled local demo fixtures.
- Posting deduplication and final result cap of 200 postings.
- Deterministic skill/salary/demand/hiring-outlook calculations.
- Pydantic `ResearchReport` and backend JSON/Markdown exports.
- SQLite session/report persistence and in-memory `MemorySaver` checkpoints.
- React/Vite frontend with clarification, plan, working, and results phases.
- Render and Vercel deployment configuration.

## Present but not active in the graph

- Gemini model adapter in `backend/app/llm.py`; `build_model()` is not called by the active graph or FastAPI entrypoint in the reviewed source.

## Not implemented in the reviewed source

- Model-directed jobs-tool calling through Gemini.
- LangGraph `Send` parallel analysis.
- Analysis of more than 200 postings per run.
- Malformed-LLM-output retry or fallback model flow.
- LangGraph Store long-term memory.
- Durable persistence of LangGraph checkpoints across backend restarts.
- SSE/live graph-progress streaming.

## Verify before submission

- Align undeclared `is_clear` and `status` graph keys with `ResearchState`.
- Run tests and frontend build on the final commit.
- Verify both sample request flows and commit complete final report outputs if required by the assessment.
- Confirm no secret or confidential assessment PDF is committed.

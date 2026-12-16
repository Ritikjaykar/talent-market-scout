# Talent Market Scout – Architecture Overview

This document is a short entry point for the project architecture. The detailed explanation lives in [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md).

## At a glance

- **Frontend:** React + Vite, with a Cobe globe and location marker.
- **Backend:** FastAPI REST API.
- **Workflow:** LangGraph `StateGraph` using the `ResearchState` `TypedDict`.
- **Job data:** Adzuna in live mode; labelled local fixtures in demo mode.
- **Tool interface:** LangChain `@tool`; the current graph invokes the tool directly.
- **Validation and output:** Pydantic request, plan, posting and report models; JSON and Markdown backend exports.
- **Persistence:** SQLite stores application sessions and reports.
- **Checkpointing:** LangGraph `MemorySaver` stores paused graph state in memory.
- **LLM status:** A Gemini adapter exists in `backend/app/llm.py`, but the active graph does not call it in the reviewed implementation.

## High-level architecture

![Talent Market Scout system architecture](docs/system-architecture.png)

```mermaid
flowchart LR
    U[User] --> FE[React + Vite UI]
    FE -->|HTTP JSON /api/v1| API[FastAPI]
    API -->|invoke / resume| G[LangGraph StateGraph]
    G -->|search_jobs.invoke| T[LangChain Adzuna Tool]
    T -->|DEMO_MODE=true| FIX[Labelled demo fixtures]
    T -->|DEMO_MODE=false| ADZ[Adzuna Jobs API]
    G --> A[Deterministic Python analysis]
    A --> P[Pydantic ResearchReport]
    API --> DB[(SQLite sessions and reports)]
    G -. checkpoint state .-> MS[(MemorySaver - in memory)]
    P --> API
    API --> FE
    LLM[Optional Gemini adapter] -. not called by active graph .-> G
```

## Main request lifecycle

1. The browser sends `POST /api/v1/research`.
2. FastAPI validates the request and creates a research ID and graph thread ID.
3. LangGraph validates the request, checks clarity, and may pause for clarification.
4. The graph builds a search plan and may pause for plan approval.
5. The graph invokes `search_jobs`, deduplicates postings, and checks whether the result pool is large enough.
6. If needed, it broadens the query and retries up to two times.
7. Python analysis calculates report metrics and Pydantic validates the report.
8. FastAPI stores session/report data in SQLite and returns a report ID.
9. The frontend fetches the report and renders the results.

## Runtime boundaries

The frontend collects inputs and renders the workflow/results. It does not call Adzuna or hold provider secrets. FastAPI validates the request, invokes/resumes LangGraph, translates interrupts into user-facing status responses, and persists sessions/reports. LangGraph owns the node order and conditional routes. The jobs tool retrieves postings. Python analysis and reporting functions create the current report.

## Important design and implementation notes

- The graph has two interrupt points: clarification and optional plan approval.
- The API resumes using the saved `thread_id` and `Command(resume=payload)`.
- SQLite persists session/report records, but `MemorySaver` checkpoints remain in process memory.
- `search_jobs` is a LangChain tool, but the active graph directly calls it using `.invoke()`; Gemini does not choose the tool.
- Retrieval truncates the final unique posting list at 200. The analysis function forms sequential chunks of up to 200; it does not use LangGraph `Send` parallelism.
- The report is generated using Pydantic models and deterministic Python calculations.
- The graph's `ResearchState` currently does not declare the `is_clear` and `status` keys that node functions use/return. Align and test this state contract against the deployed LangGraph version.

# System Flow and LangGraph Decisions

## End-to-end flow

![Talent Market Scout system flow](system-flow.png)

```mermaid
flowchart TD
    A([Start]) --> B[Intake and validate request]
    B --> C[Assess role clarity]
    C -->|Role unclear| D[interrupt: clarification]
    D --> E[User submits answer]
    E --> F[Resume same thread]
    C -->|Role clear| G[Create research plan]
    F --> G
    G --> H{Plan approval enabled?}
    H -->|Yes| I[interrupt: plan approval]
    I --> J[User approves or edits]
    J --> K[Resume same thread]
    H -->|No| L[Search jobs]
    K --> L
    L --> M[Deduplicate postings]
    M --> N{Enough postings or retry limit?}
    N -->|No| O[Broaden query; increment retry]
    O --> L
    N -->|Yes| P[Analyse in sequential batch(es)]
    P --> Q[Build Pydantic report]
    Q --> R[Create Markdown export]
    R --> S[Save session and report in SQLite]
    S --> T([Return report to frontend])
```

## Node responsibilities

| Node | Responsibility |
|---|---|
| `intake_request` | Validates `ResearchRequest` and initializes retry limits, warnings, assumptions, and progress. |
| `assess_clarity` | Current rule: a role with fewer than two words is unclear. |
| `clarify_request` | Uses `interrupt()` if no clarification answer is present; merges the answer into the request after resume. |
| `create_research_plan` | Creates title variants, search-query variants, date range, and analysis dimensions. |
| `approve_research_plan` | Uses `interrupt()` when approval is requested and not yet supplied. |
| `research_with_tools` | Invokes `search_jobs`, catches tool errors as warnings, deduplicates postings, and caps the list at 200. |
| `check_research_quality` | Checks posting count against `min(target_postings, 20)` or whether two retries have been used. |
| `broaden_search` | Adds a broader search query and increments `retry_count`. |
| `analyse_in_batches` | Creates sequential chunks of up to 200 postings and evidence records. |
| `generate_structured_report` | Calculates report metrics and returns the Pydantic report data. |

## Routing decision 1: clarify or continue

The current clarity test is rule-based, not an LLM judgment. If `role.split()` contains fewer than two words, the graph pauses and asks the user to make the role more specific. A one-word city is accepted as a valid location. The API request schema itself requires a role and location of at least two characters, so a blank location is rejected at request validation in the normal HTTP path.

## Routing decision 2: approve or skip

The `approve_plan` request field controls the approval pause. If it is true and the plan is not already approved, the graph interrupts and sends the plan to the UI. The current frontend forces this field to true on submission. API callers can set it to false to skip approval.

## Routing decision 3: enough postings or broaden search

The current quality check is:

```python
len(postings) >= min(target_postings, 20) or retry_count >= max_retries
```

`max_retries` is initialized to 2. When too few postings are found, the graph adds a broader query and fetches again. After the retry limit, it continues with the available postings. Because the final list is truncated to 200, the current implementation does not analyse more than 200 postings in a run.

## Interrupt and resume sequence

1. A graph node calls `interrupt(payload)`.
2. LangGraph returns an interrupt payload to the API.
3. FastAPI maps it to `needs_clarification` or `needs_approval`.
4. The frontend displays the relevant form.
5. The frontend posts the answer to `/api/v1/research/{research_id}/resume`.
6. FastAPI retrieves the original `thread_id` from SQLite and calls `graph.invoke(Command(resume=payload), config={"configurable": {"thread_id": ...}})`.
7. `MemorySaver` provides the in-memory checkpoint from which the graph resumes.

**Persistence caveat:** The thread ID is stored in SQLite, but the checkpoint is held in `MemorySaver`. If the backend process restarts, the session row may remain while its paused checkpoint has been lost.

## Frontend navigation

```text
Landing
  └─ Start research
      └─ Working
          ├─ needs_clarification → Clarify → Resume → Working
          ├─ needs_approval → Plan → Resume → Working
          └─ report_id → Results → New search
```

The frontend's working animation is not a real-time stream of backend node events. Each API request returns after the synchronous graph invocation completes or pauses.

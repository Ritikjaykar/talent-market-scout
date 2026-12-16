# Implementation Notes

These notes describe the reviewed implementation and its trade-offs.

- The product domain is talent-market research based on job postings, rather than competitor/product research.
- The job source is Adzuna in live mode; local fixtures are available in demo mode and must be labelled as illustrative.
- Search planning and clarity checks use deterministic Python rules in the current graph.
- The `search_jobs` function is a LangChain `@tool`, but the active graph calls it directly with `.invoke()`.
- `backend/app/llm.py` contains a Gemini adapter with tool binding and structured-output configuration, but the graph does not currently call it.
- The graph uses `MemorySaver` for pause checkpoints; SQLite is used for session metadata and report content, not for the LangGraph checkpoint state.
- Salary values are annualised based on the available salary period; undisclosed values are excluded. Global results may include multiple local currencies and are not converted.
- Skill matching uses a fixed alias list and regular-expression keyword matching.
- Hiring outlook is selected by simple thresholds and should be treated as a heuristic, not a predictive labour-market model.

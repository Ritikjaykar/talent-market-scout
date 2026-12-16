# Current Limitations and Next Steps

This page describes limitations visible in the reviewed code, not planned features. It is intended to make the implementation easier to explain honestly.

## Current limitations

### 1. Gemini adapter is not connected to the active graph

`backend/app/llm.py` defines `build_model()`. It can create a Gemini chat model, bind `search_jobs`, and request a structured `ResearchReport`. The reviewed FastAPI entrypoint and graph do not call `build_model()`. The active request planning, clarity checks, retrieval orchestration, skills extraction, and report calculations therefore use Python code/rules rather than Gemini inference.

**Next step:** invoke the model from an explicit graph node, pass a bounded tool set, handle tool-call results, validate output, and keep deterministic validation/calculation in Python.

### 2. Job tool is not model-directed

`search_jobs` is decorated with LangChain `@tool`, but `research_with_tools` invokes it directly with `.invoke()`. Gemini does not decide whether or how to call the tool in the current workflow.

**Next step:** connect the model's `bind_tools()` call to the graph and implement a controlled tool-call loop with limits and clear error handling.

### 3. Paused checkpoint state is in memory

`MemorySaver` holds graph state in the backend process. SQLite stores the session ID and thread ID, but not the LangGraph checkpoint. Restarting the backend can make an interrupted session impossible to resume even though the SQLite session row still exists.

**Next step:** add a durable checkpointer for deployment or explicitly mark interrupted sessions as expired after restart.

### 4. Typed graph state needs alignment

Graph node functions use/return `is_clear` and `status`, but these keys are not declared in `ResearchState`.

**Next step:** declare the keys in `ResearchState` or remove their use, then test real LangGraph pause/resume and route behaviour.

### 5. Batch analysis is sequential and capped

The analysis function slices the posting list into chunks of 200, but retrieval already truncates the final unique posting list at 200. It does not use LangGraph `Send` for parallel analysis. A normal run therefore cannot analyse more than 200 postings.

**Next step:** increase retrieval limits only if needed, add bounded parallel fan-out with `Send`, combine outputs, and test evidence/duplicate handling.

### 6. Search retries are not model-output retries

The graph can broaden the job search up to two times when too few postings are found. This does not implement retries for malformed LLM output or a fallback model.

**Next step:** once an LLM is wired in, validate structured output, retry transient/format errors with a strict limit, and optionally configure a fallback provider.

### 7. Markdown preview and export are different

The backend generates and stores a full Markdown brief through `backend/app/reporting.py`. The frontend's Markdown tab currently previews `report.summary`, not the complete exported Markdown file.

**Next step:** make the Markdown tab fetch the export endpoint or render the complete Markdown report.

### 8. Loading stages are not streamed

The frontend shows an animated loading sequence, but the backend does not expose SSE or another live event stream for graph progress.

**Next step:** add polling or SSE if real-time backend progress is needed. Do not describe the current animation as live graph telemetry.

### 9. Sample files are request journeys, not full report artefacts

The current `samples/` directory contains clear and ambiguous requests in JSON and Markdown. The files describe the request and expected interaction; they are not complete final report JSON and Markdown exports.

**Next step:** run both cases, save the actual output JSON and full Markdown, and include the clarification question/answer transcript for the ambiguous case. Label fixture-based results as demo data.

### 10. Clarity checks are basic

The current role clarity rule checks word count, not semantic meaning. A two-word but ambiguous role may pass. The HTTP request model requires a non-empty location, so blank location input is rejected at validation rather than reaching the clarification branch.

**Next step:** improve request validation and use a model or richer rules to ask focused questions only when they materially affect the search.

### 11. Security helper integration should be verified

`backend/app/security.py` exists, but the reviewed API path does not import it. Do not claim its protections are active until connected to request handling and tested.

**Next step:** decide which protections are needed, wire them to the relevant routes, and add tests.

## Suggested priority order

1. Align `ResearchState` with node-returned fields and test against the deployed LangGraph package.
2. Wire Gemini into an active node and implement model-directed jobs-tool calling.
3. Verify same-thread resume in the deployed environment and handle lost in-memory checkpoints gracefully.
4. Generate complete sample report JSON and Markdown artefacts.
5. Make the frontend Markdown preview display the full export.
6. Add real progress polling/SSE only if needed.
7. Consider parallel `Send` analysis and durable checkpoints when usage justifies them.

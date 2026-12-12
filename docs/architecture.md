# Architecture notes

`ResearchState` is the typed LangGraph state. The graph uses `interrupt()` for missing role/location scope and optional plan approval. `MemorySaver` resumes the same thread with `Command(resume=...)`.

`search_jobs` is a LangChain tool. It calls Adzuna in live mode and returns labelled fixtures in demo mode. The analysis stage deduplicates postings, normalizes annualized salary, merges skill spelling variants, analyzes batches of 200 or fewer, and emits Pydantic output.


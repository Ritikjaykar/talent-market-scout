# Talent Market Scout architecture

The graph follows the assessment flow: intake -> clarification interrupt -> search plan -> optional approval interrupt -> Adzuna tool retrieval -> deduplication and up to two broaden retries -> batches of at most 200 postings -> Pydantic market brief.

State is defined in `backend/app/models.py`. It carries the request, questions, plan, postings, retry count, evidence, batch summaries, warnings, and final report.

The React UI exposes both pauses and renders demand, compensation, skills, hiring outlook, recommendations, run notes, and sources.


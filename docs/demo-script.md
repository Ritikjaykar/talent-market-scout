# Demo Walkthrough (2–3 minutes)

Keep the walkthrough focused. Show the deployed application first, then the graph and its key nodes. Do not claim Gemini is active in the current workflow.

## Suggested sequence

1. **Landing page:** show the role/location form and the globe.
2. **Clear request:** enter `Data Analyst` and `Bangalore, India`; explain that the role has enough detail to pass the current clarity rule.
3. **Plan approval:** show the proposed plan and approve it. The current frontend enables this pause by default.
4. **Results:** briefly show posting count, employer summary, compensation where disclosed, skill frequencies, hiring outlook, and the report export controls.
5. **Clarification path:** run a one-word role such as `Engineer` with a non-empty location and show the clarification pause. Answer the question and show the same research session resuming.
6. **Code:** show `ResearchState` in `backend/app/models.py`, pause/resume handling in `backend/app/main.py`, and the nodes/conditional edges in `backend/app/graph.py`.
7. **Honest limitation:** explain that the Gemini adapter is present but not yet invoked by the active graph; current analysis is deterministic Python logic.

## Do not claim

- That Gemini is powering current report generation.
- That the model chooses the Adzuna tool.
- That batches are parallel or exceed 200 postings.
- That the frontend loading animation is a live backend progress stream.
- That the current samples contain completed report outputs; they currently document request journeys.

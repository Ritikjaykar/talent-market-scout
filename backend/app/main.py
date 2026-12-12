import json
import os
import uuid
from pathlib import Path

from fastapi import BackgroundTasks, FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import PlainTextResponse
from dotenv import load_dotenv

from .database import get_report, get_session, init_db, list_sessions, save_report, save_session
from .graph import Command, graph
from .models import ClarificationResumeRequest, ClarificationQuestion, ResearchPlan, ResearchReport, ResearchRequest, ResearchSessionResponse
from .reporting import to_markdown

load_dotenv(Path(__file__).resolve().parents[1] / ".env")

app = FastAPI(title="Talent Market Scout API", version="2.0.0")
allowed_origins = [origin.strip() for origin in os.getenv("FRONTEND_ORIGIN", "http://localhost:5173").split(",") if origin.strip()]
allowed_origins += ["http://localhost:5173", "http://localhost:5174", "http://localhost:3000", "http://127.0.0.1:5173", "http://127.0.0.1:5174"]
app.add_middleware(CORSMiddleware, allow_origins=sorted(set(allowed_origins)), allow_methods=["*"], allow_headers=["*"])
init_db()


def response_for(result, research_id, thread_id):
    if result.get("__interrupt__"):
        item = result["__interrupt__"][0]; payload = item.value if hasattr(item, "value") else item.get("value", {})
        pending_type = payload.get("type")
        if pending_type == "clarification":
            return ResearchSessionResponse(research_id=research_id, thread_id=thread_id, status="needs_clarification", message="A little more context will make the research useful.", pending_questions=[ClarificationQuestion(**question) for question in payload.get("questions", [])], progress={"stage": "clarify_request", "message": "Waiting for clarification."})
        return ResearchSessionResponse(research_id=research_id, thread_id=thread_id, status="needs_approval", message="Review the proposed research plan before searching.", pending_plan=ResearchPlan.model_validate(payload["plan"]), progress={"stage": "approve_research_plan", "message": "Waiting for plan approval."})
    report = ResearchReport.model_validate(result["final_report"])
    save_report(report.report_id, research_id, report.model_dump(), to_markdown(report))
    return ResearchSessionResponse(research_id=research_id, thread_id=thread_id, status=result.get("status", "completed"), message="Research complete." if result.get("status", "completed") == "completed" else "Research finished with no usable postings.", progress=result.get("progress", {}), report_id=report.report_id)


def run_graph(request, research_id, thread_id):
    config = {"configurable": {"thread_id": thread_id}}
    return graph.invoke({"research_id": research_id, "thread_id": thread_id, "request": request.model_dump()}, config=config)


@app.get("/health")
def health(): return {"ok": True, "service": "talent-market-scout", "demo_mode": os.getenv("DEMO_MODE", "true").lower() == "true", "llm_provider": os.getenv("LLM_PROVIDER", "none"), "search_provider": os.getenv("SEARCH_PROVIDER", "adzuna")}


@app.post("/api/v1/research", response_model=ResearchSessionResponse)
def start_research(request: ResearchRequest, background_tasks: BackgroundTasks):
    research_id, thread_id = str(uuid.uuid4()), str(uuid.uuid4())
    try:
        result = run_graph(request, research_id, thread_id)
        session = response_for(result, research_id, thread_id)
        pending = {"type": session.status, "questions": [q.model_dump() for q in session.pending_questions]} if session.status == "needs_clarification" else {"type": session.status, "plan": session.pending_plan.model_dump()} if session.pending_plan else None
        save_session(research_id, thread_id, session.status, request.model_dump(), session.progress, pending, session.report_id)
        return session
    except Exception as exc:
        save_session(research_id, thread_id, "failed", request.model_dump(), error=type(exc).__name__)
        raise HTTPException(status_code=500, detail="Research run failed safely. Check server logs for the run ID.")


@app.post("/api/v1/research/{research_id}/resume", response_model=ResearchSessionResponse)
def resume_research(research_id: str, request: ClarificationResumeRequest):
    session = get_session(research_id)
    if not session: raise HTTPException(status_code=404, detail="Research session not found")
    if session["status"] not in {"needs_clarification", "needs_approval"}: raise HTTPException(status_code=409, detail="Research session is not waiting for input")
    payload = request.answers if request.answers else {"approved": request.approved, "plan": request.plan}
    try:
        result = graph.invoke(Command(resume=payload), config={"configurable": {"thread_id": session["thread_id"]}})
        response = response_for(result, research_id, session["thread_id"])
        save_session(research_id, session["thread_id"], response.status, session["request_json"], response.progress, None, response.report_id)
        return response
    except Exception as exc: raise HTTPException(status_code=500, detail="Resume failed safely.") from exc


@app.get("/api/v1/research/{research_id}")
def research_session(research_id: str):
    session = get_session(research_id)
    if not session: raise HTTPException(status_code=404, detail="Research session not found")
    return session


@app.get("/api/v1/research")
def research_history(limit: int = Query(default=20, ge=1, le=100)): return {"items": list_sessions(limit)}


@app.get("/api/v1/reports/{report_id}")
def report(report_id: str):
    item = get_report(report_id)
    if not item: raise HTTPException(status_code=404, detail="Report not found")
    return item["report_json"]


@app.get("/api/v1/reports/{report_id}/export")
def export_report(report_id: str, format: str = Query(pattern="^(json|markdown)$")):
    item = get_report(report_id)
    if not item: raise HTTPException(status_code=404, detail="Report not found")
    if format == "markdown": return PlainTextResponse(item["markdown_content"], media_type="text/markdown")
    return item["report_json"]


@app.post("/api/scout")
def legacy_start(request: dict): return start_research(ResearchRequest(role=request.get("role", "Software Engineer"), location=request.get("location", "Global"), details=request.get("details")))

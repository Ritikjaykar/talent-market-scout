from datetime import datetime, timezone
from typing import Literal, NotRequired, TypedDict
from uuid import uuid4

from pydantic import BaseModel, Field, model_validator


class ResearchRequest(BaseModel):
    role: str = Field(min_length=2, max_length=160)
    location: str = Field(min_length=2, max_length=160)
    details: str | None = Field(default=None, max_length=600)
    seniority: list[str] = Field(default_factory=list)
    work_mode: list[str] = Field(default_factory=list)
    currency: str = Field(default="USD", max_length=8)
    target_postings: int = Field(default=40, ge=10, le=200)
    approve_plan: bool = False


class ClarificationQuestion(BaseModel):
    id: str
    question: str


class ClarificationResumeRequest(BaseModel):
    answers: dict[str, str] = Field(default_factory=dict)
    approved: bool | None = None
    plan: dict | None = None

    @model_validator(mode="after")
    def has_payload(self):
        if not self.answers and self.approved is None and self.plan is None:
            raise ValueError("Provide answers, approved, or an edited plan")
        return self


class ResearchPlan(BaseModel):
    title_variants: list[str]
    location: str
    date_range: str
    target_postings: int
    queries: list[str] = Field(max_length=12)
    source: str
    analysis_dimensions: list[str]



class JobPosting(BaseModel):
    id: str = Field(default_factory=lambda: f"job_{uuid4().hex[:10]}")
    title: str
    company: str
    location: str
    url: str
    description: str = ""
    posted_at: str | None = None
    source: str = "unknown"
    salary_min: float | None = None
    salary_max: float | None = None
    salary_currency: str | None = None
    salary_period: str | None = None
    skills: list[str] = Field(default_factory=list)

    seniority_level: str = "Not specified"
    work_mode: str = "Not specified"



class EvidenceItem(BaseModel):
    id: str = Field(default_factory=lambda: f"ev_{uuid4().hex[:10]}")
    source_url: str
    source_title: str
    source: str
    claim: str
    retrieved_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    confidence: Literal["High", "Medium", "Low"] = "Medium"


class SkillStat(BaseModel):
    skill: str
    postings_count: int
    share_of_postings: float
    confidence: Literal["High", "Medium", "Low"]
    evidence_ids: list[str] = Field(default_factory=list)


class SalarySummary(BaseModel):
    currency: str
    annualized: bool = True
    disclosed_postings: int
    disclosure_rate: float
    median: float | None = None
    middle_50_min: float | None = None
    middle_50_max: float | None = None
    note: str = ""


class DemandSummary(BaseModel):
    relevant_postings: int
    recent_postings: int
    top_employers: list[dict]
    search_retries: int


class Insight(BaseModel):
    statement: str
    confidence: Literal["High", "Medium", "Low"]
    postings_behind_it: int
    evidence_ids: list[str] = Field(default_factory=list)
    caveat: str | None = None


class Recommendation(BaseModel):
    suggested_title: str
    salary_band: str
    skills_to_lead_with: list[str]
    rationale: str
    confidence: Literal["High", "Medium", "Low"]


class HiringOutlook(BaseModel):
    label: Literal["Favourable", "Competitive", "Hard to fill"]
    reason: str


class RunNotes(BaseModel):
    questions_asked: list[str] = Field(default_factory=list)
    answers_given: dict[str, str] = Field(default_factory=dict)
    postings_analysed: int = 0
    batches: int = 0
    retries: int = 0
    assumptions: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)


class ResearchReport(BaseModel):
    report_id: str = Field(default_factory=lambda: f"rep_{uuid4().hex[:10]}")
    research_id: str
    generated_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    request_summary: ResearchRequest
    summary: str
    demand: DemandSummary
    compensation: SalarySummary
    skills: list[SkillStat]
    seniority_distribution: list[dict] = Field(default_factory=list)
    work_mode_distribution: list[dict] = Field(default_factory=list)
    insights: list[Insight]
    recommendations: Recommendation
    hiring_outlook: HiringOutlook
    run_notes: RunNotes
    postings: list[JobPosting]
    sources: list[EvidenceItem]
    limitations: list[str] = Field(default_factory=list)


class ResearchSessionResponse(BaseModel):
    research_id: str
    thread_id: str
    status: Literal["queued", "running", "needs_clarification", "needs_approval", "completed", "partial", "failed"]
    message: str
    progress: dict = Field(default_factory=dict)
    pending_questions: list[ClarificationQuestion] = Field(default_factory=list)
    pending_plan: ResearchPlan | None = None
    report_id: str | None = None
    error: str | None = None


class ResearchState(TypedDict, total=False):
    thread_id: str
    research_id: str
    request: dict
    clarification_questions: list[dict]
    clarification_answers: dict[str, str]
    research_plan: dict
    plan_approval_required: bool
    plan_approved: bool
    search_queries: list[str]
    postings: list[dict]
    evidence_items: list[dict]
    retry_count: int
    max_retries: int
    research_quality: str
    warnings: list[str]
    assumptions: list[str]
    batch_analyses: list[dict]
    final_report: dict
    report_id: str
    progress: dict
    _resume_payload: NotRequired[dict | str]

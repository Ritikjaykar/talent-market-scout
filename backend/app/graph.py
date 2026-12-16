import os
import re
from collections import Counter
from datetime import datetime, timezone
from statistics import median

try:
    from langgraph.checkpoint.memory import MemorySaver
    from langgraph.graph import END, START, StateGraph
    from langgraph.types import Command, interrupt
except ModuleNotFoundError:
    START, END = "__start__", "__end__"
    class Command:
        def __init__(self, resume): self.resume = resume
    class MemorySaver: pass
    class _Pause(Exception):
        def __init__(self, value): self.value = value
    def interrupt(value): raise _Pause(value)
    class StateGraph:
        def __init__(self, _schema): self.nodes, self.edges, self.routes = {}, {}, {}
        def add_node(self, name, fn): self.nodes[name] = fn
        def add_edge(self, source, target): self.edges[source] = target
        def add_conditional_edges(self, source, router, mapping): self.routes[source] = (router, mapping)
        def compile(self, checkpointer=None): return _CompatGraph(self)
    class _CompatGraph:
        def __init__(self, builder): self.builder, self.saved = builder, {}
        def invoke(self, payload, config=None):
            thread = (config or {}).get("configurable", {}).get("thread_id", "default")
            if isinstance(payload, Command): state, node = self.saved[thread]; state["_resume_payload"] = payload.resume
            else: state, node = dict(payload), self.builder.edges[START]
            try:
                while node != END:
                    state.update(self.builder.nodes[node](state))
                    if node in self.builder.routes:
                        router, mapping = self.builder.routes[node]; node = mapping[router(state)]
                    else: node = self.builder.edges.get(node, END)
                self.saved.pop(thread, None); return state
            except _Pause as pause:
                self.saved[thread] = (state, node); return {"__interrupt__": [{"value": pause.value}]}

from .models import (DemandSummary, EvidenceItem, HiringOutlook, Insight, JobPosting, Recommendation, ResearchPlan, ResearchReport, ResearchRequest, ResearchState, RunNotes, SalarySummary, SkillStat)
from .tools import search_jobs

SKILL_ALIASES = {"postgresql": "Postgres", "postgres": "Postgres", "python": "Python", "sql": "SQL", "tableau": "Tableau", "power bi": "Power BI", "excel": "Excel", "javascript": "JavaScript", "react": "React", "aws": "AWS", "a/b testing": "A/B testing", "stakeholder management": "Stakeholder management"}


def resume_or_interrupt(state, payload):
    answer = state.pop("_resume_payload", None)
    return answer if answer is not None else interrupt(payload)


def intake_request(state: ResearchState):
    request = ResearchRequest.model_validate(state["request"])
    return {"request": request.model_dump(), "retry_count": 0, "max_retries": 2, "warnings": [], "assumptions": [], "progress": {"stage": "intake_request", "message": "Hiring request validated."}}


def assess_clarity(state):
    request = ResearchRequest.model_validate(state["request"])
    questions = []
    if len(request.role.split()) < 2:
        questions.append({"id": "role", "question": "What kind of role is this, for example software engineer, data analyst, or civil engineer?"})
    # A single-word city such as "Bangalore" is a complete location.
    # Only an actually missing location should trigger this question.
    if not request.location.strip():
        questions.append({"id": "location", "question": "Which city, region, or country should we search?"})
    return {"is_clear": not questions, "clarification_questions": questions[:3], "progress": {"stage": "assess_clarity", "message": "Checking whether the hiring scope is specific enough."}}


def route_clarity(state): return "plan" if state.get("is_clear") else "clarify"


def clarify_request(state):
    answers = state.get("clarification_answers") or resume_or_interrupt(state, {"type": "clarification", "questions": state.get("clarification_questions", [])})
    request = {**state["request"], "role": answers.get("role") or state["request"].get("role"), "location": answers.get("location") or state["request"].get("location"), "seniority": answers.get("seniority") or state["request"].get("seniority")}
    return {"request": ResearchRequest.model_validate(request).model_dump(), "clarification_answers": answers, "assumptions": ["Scope was completed from user clarification."], "progress": {"stage": "clarify_request", "message": "Clarification received; continuing with the same session."}}



def create_research_plan(state):
    request = ResearchRequest.model_validate(state["request"])
    role = request.role

    seniority_queries = [
        f"{level} {role}" for level in request.seniority
    ]
    work_mode_queries = [
        f"{mode} {role}" for mode in request.work_mode
    ]

    queries = list(dict.fromkeys([
        role,
        *seniority_queries,
        *work_mode_queries,
    ]))[:12]

    plan = ResearchPlan(
        title_variants=[role, *seniority_queries],
        location=request.location,
        date_range="last 90 days",
        target_postings=request.target_postings,
        queries=queries,
        source="Adzuna jobs API",
        analysis_dimensions=[
            "demand and volume",
            "compensation",
            "skills",
            "seniority",
            "work mode",
        ],
    )

    return {
        "research_plan": plan.model_dump(),
        "search_queries": plan.queries,
        "plan_approval_required": request.approve_plan,
        "progress": {
            "stage": "create_research_plan",
            "message": "Prepared title variants, location, date range, and analysis dimensions.",
        },
    }



def approve_research_plan(state):
    if state.get("plan_approved"): return state
    decision = resume_or_interrupt(state, {"type": "plan_approval", "plan": state["research_plan"]})
    if isinstance(decision, dict) and decision.get("approved") is False: raise ValueError("Research plan was not approved")
    return {"research_plan": (decision.get("plan") if isinstance(decision, dict) else None) or state["research_plan"], "plan_approved": True, "progress": {"stage": "approve_research_plan", "message": "Research plan approved."}}



def research_with_tools(state):
    results = list(state.get("postings", []))
    warnings = list(state.get("warnings", []))
    request = ResearchRequest.model_validate(state["request"])

    for query in state.get("search_queries", [])[:12]:
        try:
            results.extend(
                search_jobs.invoke({
                    "query": query,
                    "location": request.location,
                    "max_results": request.target_postings,
                })
            )
        except Exception as exc:
            warnings.append(
                f"Jobs API warning for '{query}': "
                f"{type(exc).__name__}: {str(exc)[:120]}"
            )

    # Remove duplicate postings.
    unique = []
    seen = set()

    for item in results:
        key = (
            item.get("url")
            or f"{item.get('title', '').lower()}|"
               f"{item.get('company', '').lower()}|"
               f"{item.get('location', '').lower()}"
        )

        if key not in seen:
            seen.add(key)
            unique.append(item)

    # Classify postings before applying filters.
    classified = []

    for item in unique:
        posting = JobPosting.model_validate(item)
        posting.seniority_level = classify_seniority(posting)
        posting.work_mode = classify_work_mode(posting)
        classified.append(posting)

    # Apply selected filters.
    selected_seniority = {
        value.casefold() for value in request.seniority
    }
    selected_work_modes = {
        value.casefold() for value in request.work_mode
    }

    filtered = [
        posting for posting in classified
        if (
            not selected_seniority
            or posting.seniority_level.casefold() in selected_seniority
        )
        and (
            not selected_work_modes
            or posting.work_mode.casefold() in selected_work_modes
        )
    ]

    filtered = filtered[:200]

    return {
        "postings": [posting.model_dump() for posting in filtered],
        "warnings": warnings,
        "progress": {
            "stage": "research_with_tools",
            "message": (
                f"Collected {len(unique)} unique postings; "
                f"{len(filtered)} matched the selected filters."
            ),
        },
    }



def check_research_quality(state):
    target = state.get("request", {}).get("target_postings", 40)
    enough = len(state.get("postings", [])) >= min(target, 20) or state.get("retry_count", 0) >= state.get("max_retries", 2)
    return {"research_quality": "sufficient" if enough else "insufficient", "progress": {"stage": "check_research_quality", "message": f"Evidence check found {len(state.get('postings', []))} unique postings."}}


def route_quality(state): return "analyse" if state.get("research_quality") == "sufficient" else "broaden"


def broaden_search(state):
    retry = state.get("retry_count", 0) + 1
    return {"retry_count": retry, "search_queries": state.get("search_queries", []) + [f"{state['request']['role']} jobs {state['request']['location']} hiring"] if retry == 1 else state.get("search_queries", []) + [f"{state['request']['role']} remote jobs {state['request']['location']}"] , "progress": {"stage": "broaden_search", "message": f"Broadening the job search (retry {retry} of 2)."}}


SENIORITY_LEVELS = [
    "Internship",
    "Entry-level",
    "Junior",
    "Mid-level",
    "Senior",
    "Lead",
    "Manager",
    "Not specified",
]

WORK_MODES = [
    "Remote",
    "Hybrid",
    "On-site",
    "Not specified",
]


def classify_seniority(posting):
    title = posting.title.lower()
    description = posting.description.lower()
    text = f"{title} {description}"

    # Prefer explicit job-title evidence.
    if re.search(r"\b(intern|internship|trainee|apprentice)\b", title):
        return "Internship"

    if re.search(r"\b(director|vice president|vp|head of engineering)\b", title):
        return "Manager"

    if re.search(r"\b(engineering manager|product manager|team manager)\b", title):
        return "Manager"

    if re.search(r"\b(tech lead|team lead|technical lead|lead engineer)\b", title):
        return "Lead"

    if re.search(r"\b(principal|staff engineer)\b", title):
        return "Lead"

    if re.search(r"\b(senior|sr\.?)\b", title):
        return "Senior"

    if re.search(r"\b(mid[- ]level|intermediate)\b", title):
        return "Mid-level"

    if re.search(r"\b(junior|jr\.?|associate|entry[- ]level|graduate)\b", title):
        return "Junior" if "junior" in title or "jr." in title else "Entry-level"

    # Use description evidence only when the title is inconclusive.
    if re.search(r"\b(5\+|6\+|7\+|8\+)\s+years?\b", text):
        return "Senior"

    if re.search(r"\b(1-3|2-3|2-4)\s+years?\b", description):
        return "Junior"

    return "Not specified"


def classify_work_mode(posting):
    text = f"{posting.title} {posting.location} {posting.description}".lower()

    if re.search(
        r"\b(hybrid|part[- ]time office|split between home and office)\b",
        text,
    ):
        return "Hybrid"

    if re.search(
        r"\b(remote|work from home|work remotely|fully distributed)\b",
        text,
    ):
        return "Remote"

    if re.search(
        r"\b(on[- ]site|onsite|in[- ]office|office[- ]based)\b",
        text,
    ):
        return "On-site"

    return "Not specified"


def build_distribution(postings, field_name, categories):
    counts = Counter(getattr(posting, field_name) for posting in postings)
    total = len(postings)

    return [
        {
            "category": category,
            "postings_count": counts.get(category, 0),
            "share_of_postings": round(
                counts.get(category, 0) / max(total, 1), 3
            ),
        }
        for category in categories
        if counts.get(category, 0) > 0
    ]

def _annual_value(item):
    values = [v for v in (item.salary_min, item.salary_max) if v is not None]
    if not values: return None
    value = sum(values) / len(values)
    period = (item.salary_period or "annual").lower()
    return value * 2080 if "hour" in period else value * 12 if "month" in period else value


def _skill_stats(postings, evidence):
    counts = Counter()
    for posting in postings:
        seen = set()
        text = f"{posting.title} {posting.description} {' '.join(posting.skills)}".lower()
        for alias, canonical in SKILL_ALIASES.items():
            if re.search(rf"(?<!\w){re.escape(alias)}(?!\w)", text) and canonical not in seen:
                counts[canonical] += 1; seen.add(canonical)
    total = max(len(postings), 1)
    return [SkillStat(skill=name, postings_count=count, share_of_postings=round(count / total, 2), confidence="High" if count >= total * .5 else "Medium" if count >= total * .2 else "Low", evidence_ids=[x.id for x in evidence[:count]]) for name, count in counts.most_common(10)]


def analyse_in_batches(state):
    postings = [JobPosting.model_validate(item) for item in state.get("postings", [])]
    batches = [postings[i:i + 200] for i in range(0, len(postings), 200)] or [[]]
    evidence = [EvidenceItem(source_url=p.url, source_title=f"{p.title} at {p.company}", source=p.source, claim=f"Job posting for {p.title} at {p.company} in {p.location}.", confidence="Low" if p.source == "demo fixture" else "Medium") for p in postings]
    return {"batch_analyses": [{"postings": len(batch), "skills": len(_skill_stats(batch, evidence))} for batch in batches], "evidence_items": [e.model_dump() for e in evidence], "progress": {"stage": "analyse_in_batches", "message": f"Analysed {len(postings)} postings in {len(batches)} batch(es)."}}



def generate_structured_report(state):
    request = ResearchRequest.model_validate(state["request"])
    postings = [
        JobPosting.model_validate(x)
        for x in state.get("postings", [])
    ]
    evidence = [
        EvidenceItem.model_validate(x)
        for x in state.get("evidence_items", [])
    ]

    # Classify every collected job posting.
    for posting in postings:
        posting.seniority_level = classify_seniority(posting)
        posting.work_mode = classify_work_mode(posting)

    # Calculate market distributions.
    seniority_distribution = build_distribution(
        postings, "seniority_level", SENIORITY_LEVELS
    )

    work_mode_distribution = build_distribution(
        postings, "work_mode", WORK_MODES
    )
    values = [v for p in postings if (v := _annual_value(p)) is not None]

    values.sort(); disclosed = len(values); total = len(postings); currency = request.currency.upper()
    is_global = request.location.strip().lower() in {"global", "worldwide", "all countries", "remote worldwide"}
    compensation = SalarySummary(currency="MIXED" if is_global else currency, disclosed_postings=disclosed, disclosure_rate=round(disclosed / max(total, 1), 2), median=round(median(values), 2) if values else None, middle_50_min=round(values[len(values)//4], 2) if values else None, middle_50_max=round(values[(len(values)*3)//4], 2) if values else None, note="Salary figures are annualized from the posting period; undisclosed postings are excluded." + (" Global mode combines local currencies; do not treat the aggregate as a converted salary band." if is_global else ""))
    skills = _skill_stats(postings, evidence); recent = sum(1 for p in postings if p.posted_at and (datetime.now(timezone.utc).date() - datetime.fromisoformat(p.posted_at[:10]).date()).days <= 30)
    employers = Counter(p.company for p in postings); top_employers = [{"company": k, "postings": v} for k, v in employers.most_common(5)]
    if total < 10: label, reason = "Hard to fill", "The search returned a thin pool of relevant postings, so the available talent signal is scarce."
    elif len(skills) and skills[0].postings_count >= total * .6: label, reason = "Competitive", "Many postings repeat a focused skill profile, so employers are likely competing for similar candidates."
    else: label, reason = "Favourable", "The search returned a usable pool without one unusually concentrated requirement; standard sourcing may be effective."
    top_skills = [s.skill for s in skills[:5]]; salary_band = f"{currency} {compensation.middle_50_min:,.0f}-{compensation.middle_50_max:,.0f}" if compensation.middle_50_min else "Validate a salary band; pay was not disclosed consistently."
    confidence = "Low" if total < 10 else "Medium" if total < 30 else "High"
    summary = f"The search found {total} relevant {request.role} postings around {request.location}. {disclosed} postings disclosed compensation, and the most repeated skills were {', '.join(top_skills[:3]) or 'not reliably detectable'}." if total else f"No job postings were returned for {request.role} around {request.location}. This is a data-collection problem, not evidence that the market is hard to fill."
    limitations = ["Demo fixture mode is illustrative and must not be treated as current market data.", "Job sources may have duplicate, stale, or incomplete salary information."]
    if is_global:
        limitations.append("Global mode queries the configured Adzuna countries; salary values can use different local currencies and should be compared with care.")
    if not total: limitations.insert(0, "No live postings were returned. Check the jobs API credentials, country coverage, provider response, and network access before using this brief.")
    report = ResearchReport(research_id=state["research_id"], request_summary=request, summary=summary, demand=DemandSummary(relevant_postings=total, recent_postings=recent, top_employers=top_employers, search_retries=state.get("retry_count", 0)), compensation=compensation, skills=skills,seniority_distribution=seniority_distribution,work_mode_distribution=work_mode_distribution, insights=[Insight(statement=f"{total} postings were found across {len(employers)} employers.", confidence=confidence, postings_behind_it=total, evidence_ids=[e.id for e in evidence]), Insight(statement=f"{compensation.disclosure_rate:.0%} of postings disclosed salary.", confidence="Medium" if disclosed else "Low", postings_behind_it=disclosed, evidence_ids=[e.id for e in evidence[:disclosed]], caveat="Salary disclosure varies by source and location.")], recommendations=Recommendation(suggested_title=request.role, salary_band=salary_band, skills_to_lead_with=top_skills, rationale="Use the most frequently repeated skills in the job description and validate the salary band with local recruiting feedback.", confidence=confidence), hiring_outlook=HiringOutlook(label=label, reason=reason if total else "No hiring outlook can be inferred until the jobs API returns postings."), run_notes=RunNotes(questions_asked=[q.get("question", "") for q in state.get("clarification_questions", [])], answers_given=state.get("clarification_answers", {}), postings_analysed=total, batches=len(state.get("batch_analyses", [])), retries=state.get("retry_count", 0), assumptions=state.get("assumptions", []), warnings=state.get("warnings", [])), postings=postings, sources=evidence, limitations=limitations)
    return {"final_report": report.model_dump(), "report_id": report.report_id, "status": "partial" if not total else "completed", "progress": {"stage": "generate_structured_report", "message": "Validated the structured talent market brief."}}


builder = StateGraph(ResearchState)
for name, fn in [("intake_request", intake_request), ("assess_clarity", assess_clarity), ("clarify_request", clarify_request), ("create_research_plan", create_research_plan), ("approve_research_plan", approve_research_plan), ("research_with_tools", research_with_tools), ("check_research_quality", check_research_quality), ("broaden_search", broaden_search), ("analyse_in_batches", analyse_in_batches), ("generate_structured_report", generate_structured_report)]: builder.add_node(name, fn)
builder.add_edge(START, "intake_request"); builder.add_edge("intake_request", "assess_clarity")
builder.add_conditional_edges("assess_clarity", route_clarity, {"clarify": "clarify_request", "plan": "create_research_plan"}); builder.add_edge("clarify_request", "create_research_plan")
builder.add_conditional_edges("create_research_plan", lambda s: "approve" if s.get("plan_approval_required") and not s.get("plan_approved") else "research", {"approve": "approve_research_plan", "research": "research_with_tools"}); builder.add_edge("approve_research_plan", "research_with_tools")
builder.add_edge("research_with_tools", "check_research_quality"); builder.add_conditional_edges("check_research_quality", route_quality, {"broaden": "broaden_search", "analyse": "analyse_in_batches"}); builder.add_edge("broaden_search", "research_with_tools")
builder.add_edge("analyse_in_batches", "generate_structured_report"); builder.add_edge("generate_structured_report", END)
graph = builder.compile(checkpointer=MemorySaver())

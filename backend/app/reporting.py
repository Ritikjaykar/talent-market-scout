
from .models import ResearchReport


def to_markdown(report: ResearchReport) -> str:
    lines = [
        f"# Talent Market Scout brief: {report.request_summary.role}",
        "",
        f"Location: {report.request_summary.location}",
        f"Generated: {report.generated_at}",
        "",
        "## Summary",
        report.summary,
        "",
        "## Demand and volume",
        f"- Relevant postings: {report.demand.relevant_postings}",
        f"- Recent postings: {report.demand.recent_postings}",
        f"- Search retries: {report.demand.search_retries}",
        "",
        "### Top employers",
    ]

    lines += [
        f"- {item['company']}: {item['postings']} posting(s)"
        for item in report.demand.top_employers
    ]

    lines += [
        "",
        "## Compensation",
        (
            f"- Median annualized pay: {report.compensation.currency} "
            f"{report.compensation.median:,.0f}"
            if report.compensation.median is not None
            else "- Median annualized pay: not available"
        ),
        (
            f"- Middle 50%: {report.compensation.middle_50_min:,.0f} - "
            f"{report.compensation.middle_50_max:,.0f}"
            if report.compensation.middle_50_min is not None
            else "- Middle 50%: not available"
        ),
        f"- Salary disclosure rate: {report.compensation.disclosure_rate:.0%}",
        "",
        "## Skills",
    ]

    lines += [
        f"- {item.skill}: {item.postings_count} postings "
        f"({item.share_of_postings:.0%}) [{item.confidence} confidence]"
        for item in report.skills
    ]

    lines += ["", "## Seniority distribution"]

    lines += [
        f"- {item['category']}: {item['postings_count']} postings "
        f"({item['share_of_postings']:.1%})"
        for item in report.seniority_distribution
    ]

    lines += ["", "## Workplace distribution"]

    lines += [
        f"- {item['category']}: {item['postings_count']} postings "
        f"({item['share_of_postings']:.1%})"
        for item in report.work_mode_distribution
    ]

    lines += ["", "## Insights"] + [
        f"- **{item.confidence}** ({item.postings_behind_it} postings): "
        f"{item.statement}"
        for item in report.insights
    ]

    lines += [
        "",
        "## Recommendations",
        f"- Suggested title: {report.recommendations.suggested_title}",
        f"- Salary band: {report.recommendations.salary_band}",
        f"- Lead with: {', '.join(report.recommendations.skills_to_lead_with) or 'validate skills with hiring manager'}",
        report.recommendations.rationale,
        "",
        "## Hiring outlook",
        f"- **{report.hiring_outlook.label}**: {report.hiring_outlook.reason}",
        "",
        "## Run notes",
        f"- Postings analysed: {report.run_notes.postings_analysed}",
        f"- Batches: {report.run_notes.batches}",
        f"- Questions asked: {len(report.run_notes.questions_asked)}",
        f"- Assumptions: {', '.join(report.run_notes.assumptions) or 'None recorded'}",
        "",
        "## Limitations",
    ]

    lines += [f"- {item}" for item in report.limitations]

    lines += ["", "## Sources"] + [
        f"- [{item.source_title}]({item.source_url}) — {item.source}"
        for item in report.sources
    ]

    return "\n".join(lines)

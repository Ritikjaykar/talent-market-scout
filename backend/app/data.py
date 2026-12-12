from datetime import datetime, timedelta, timezone

from .models import JobPosting


def demo_postings(role: str, location: str, count: int = 24) -> list[JobPosting]:
    """Clearly labelled local records so the whole assessment flow runs without paid APIs."""
    roles = [role, f"Senior {role}", f"{role} - Product Analytics"]
    companies = ["Northstar Labs", "Orbit Systems", "Juniper Health", "Cedar Cloud", "Luma Commerce", "Brightside"]
    skills = ["Python", "SQL", "PostgreSQL", "Tableau", "Excel", "stakeholder management", "A/B testing"]
    now = datetime.now(timezone.utc)
    postings = []
    for index in range(count):
        company = companies[index % len(companies)]
        title = roles[index % len(roles)]
        salary = 82000 + (index % 6) * 6500
        postings.append(JobPosting(title=title, company=company, location=location, url=f"https://demo.jobs.example/{index + 1}", description=f"{title} role at {company}. Work with data, product partners and customers to turn questions into measurable decisions. Required: {', '.join(skills[:4 + index % 3])}.", posted_at=(now - timedelta(days=index % 28)).date().isoformat(), source="demo fixture", salary_min=salary, salary_max=salary + 12000, salary_currency="USD", salary_period="annual", skills=skills[:4 + index % 3]))
    return postings

import os
from typing import Any

import httpx
from langchain_core.tools import tool

from .data import demo_postings
from .models import JobPosting

COUNTRY_ALIASES = {
    "india": "in", "bangalore": "in", "bengaluru": "in", "mumbai": "in", "delhi": "in", "delhi ncr": "in", "gurugram": "in", "gurgaon": "in", "noida": "in", "hyderabad": "in", "pune": "in", "chennai": "in", "kolkata": "in", "ahmedabad": "in", "chandigarh": "in",
    "united states": "us", "usa": "us", "austin": "us", "texas": "us", "new york": "us", "california": "us", "seattle": "us", "chicago": "us", "boston": "us", "san francisco": "us",
    "united kingdom": "gb", "uk": "gb", "england": "gb", "london": "gb", "manchester": "gb", "birmingham": "gb",
    "canada": "ca", "toronto": "ca", "vancouver": "ca", "montreal": "ca", "australia": "au", "sydney": "au", "melbourne": "au",
    "germany": "de", "berlin": "de", "frankfurt": "de", "france": "fr", "paris": "fr", "singapore": "sg", "japan": "jp", "tokyo": "jp",
    "brazil": "br", "mexico": "mx", "spain": "es", "madrid": "es", "italy": "it", "netherlands": "nl", "amsterdam": "nl", "new zealand": "nz", "south africa": "za",
    "ireland": "ie", "switzerland": "ch", "sweden": "se", "norway": "no", "denmark": "dk", "poland": "pl", "austria": "at", "belgium": "be",
}

LOCATION_ALIASES = {
    "gurugram": "Gurgaon",
    "gurgaon": "Gurgaon",
    "bangalore": "Bangalore",
    "bengaluru": "Bangalore",
    "delhi-ncr": "Delhi NCR",
    "delhi ncr": "Delhi NCR",
}


def location_variants(location: str) -> list[str]:
    """Return provider-friendly forms while preserving the user's location."""
    raw = " ".join((location or "").replace(",", ", ").split())
    if not raw:
        return []
    city = raw.split(",", 1)[0].strip()
    canonical = LOCATION_ALIASES.get(city.lower(), city)
    variants = [canonical]
    if canonical.lower() != city.lower():
        variants.append(city)
    if "," in raw:
        variants.append(raw)
    return list(dict.fromkeys(item for item in variants if item))


def country_for_location(location: str) -> str:
    """Prefer the user's explicit location over a stale global .env country."""
    text = (location or "").lower()
    for alias, code in sorted(COUNTRY_ALIASES.items(), key=lambda item: len(item[0]), reverse=True):
        if alias in text:
            return code
    last_part = text.split(",")[-1].strip()
    if len(last_part) == 2 and last_part.isalpha():
        return last_part
    return os.getenv("ADZUNA_COUNTRY", "us").strip().lower()


def countries_for_location(location: str) -> list[str]:
    if (location or "").strip().lower() in {"global", "worldwide", "all countries", "remote worldwide"}:
        configured = os.getenv("ADZUNA_GLOBAL_COUNTRIES", "us,gb,ca,au,in,sg")
        return [item.strip().lower() for item in configured.split(",") if item.strip()]
    return [country_for_location(location)]


@tool
def search_jobs(query: str, location: str, max_results: int = 40) -> list[dict[str, Any]]:
    """Fetch job postings from Adzuna, or labelled local fixtures in demo mode."""
    max_results = min(max(1, max_results), 200)
    if os.getenv("DEMO_MODE", "true").lower() == "true":
        return [item.model_dump() for item in demo_postings(query, location, max_results)]
    app_id, app_key = os.getenv("ADZUNA_APP_ID"), os.getenv("ADZUNA_APP_KEY")
    if not app_id or not app_key:
        raise RuntimeError("ADZUNA_APP_ID and ADZUNA_APP_KEY are required when DEMO_MODE=false")
    records = []
    errors = []
    countries = countries_for_location(location)
    country_currencies = {"us": "USD", "gb": "GBP", "ca": "CAD", "au": "AUD", "in": "INR", "sg": "SGD", "de": "EUR", "fr": "EUR"}
    per_country = max(1, max_results // len(countries))
    for country in countries:
        country = COUNTRY_ALIASES.get(country, country)
        if len(country) != 2 or not country.isalpha():
            errors.append(f"Invalid country code: {country}")
            continue
        where_values = [""] if len(countries) > 1 else location_variants(location)
        for where in where_values:
            try:
                response = httpx.get(f"https://api.adzuna.com/v1/api/jobs/{country}/search/1", params={"app_id": app_id, "app_key": app_key, "what": query, "where": where, "results_per_page": per_country, "content-type": "application/json", "max_days_old": 90}, timeout=float(os.getenv("HTTP_TIMEOUT_SECONDS", "8")))
                response.raise_for_status()
                items = response.json().get("results", [])
                for item in items:
                    salary_min, salary_max = item.get("salary_min"), item.get("salary_max")
                    records.append(JobPosting(title=item.get("title", "Untitled role"), company=(item.get("company") or {}).get("display_name", "Unknown employer"), location=(item.get("location") or {}).get("display_name", location), url=item.get("redirect_url", ""), description=item.get("description", ""), posted_at=item.get("created"), source=f"Adzuna ({country.upper()})", salary_min=salary_min, salary_max=salary_max, salary_currency=country_currencies.get(country, os.getenv("ADZUNA_CURRENCY", "USD")), salary_period="annual" if salary_min or salary_max else None).model_dump())
                if items:
                    break
            except httpx.HTTPError as exc:
                errors.append(f"{country.upper()} ({where or 'all locations'}): {type(exc).__name__}")
    if not records and errors:
        raise RuntimeError("; ".join(errors))
    return records

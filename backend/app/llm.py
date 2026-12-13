"""Optional LangChain model adapter for Gemini or OpenAI walkthroughs."""
import os

from .models import ResearchReport
from .tools import search_jobs


def build_model():
    """Return a tool-enabled structured model, or None for deterministic fallback mode."""
    provider = os.getenv("LLM_PROVIDER", "none").strip().lower()
    model_name = os.getenv("LLM_MODEL", "").strip()

    if provider in {"gemini", "google", "google-genai"} and os.getenv("GOOGLE_API_KEY"):
        from langchain_google_genai import ChatGoogleGenerativeAI

        model = ChatGoogleGenerativeAI(
            model=model_name or "gemini-2.0-flash",
            google_api_key=os.getenv("GOOGLE_API_KEY"),
            temperature=0,
        )
        return model.bind_tools([search_jobs]).with_structured_output(ResearchReport, method="function_calling")

    if provider == "openai" and os.getenv("OPENAI_API_KEY"):
        from langchain_openai import ChatOpenAI

        model = ChatOpenAI(model=model_name or "gpt-4o-mini", temperature=0)
        return model.bind_tools([search_jobs]).with_structured_output(ResearchReport)

    return None

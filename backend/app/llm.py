"""Optional LangChain model adapter for the assessment walkthrough."""
import os

from .models import ResearchReport
from .tools import search_jobs


def build_model():
    """Bind the jobs tool and request Pydantic output when an LLM key is configured."""
    if not os.getenv("OPENAI_API_KEY"):
        return None
    from langchain_openai import ChatOpenAI
    return ChatOpenAI(model=os.getenv("LLM_MODEL", "gpt-4o-mini"), temperature=0).bind_tools([search_jobs]).with_structured_output(ResearchReport)

"""
LCEL debugging chain.

Pipeline:
    DEBUG_PROMPT | llm.with_structured_output(DebugAnalysisResult)

The chain is built once (build_chain()) and reused across calls.
run_analysis() is the single public entry point for the UI layer.
"""

from langchain.chat_models import init_chat_model
from langchain_core.runnables import Runnable
from langchain_openai import ChatOpenAI

from app.config import (
    BASE_URL,
    MODEL_NAME,
    MODEL_PROVIDER,
    OPENROUTER_API_KEY,
    OPENROUTER_APP_TITLE,
    OPENROUTER_BASE_URL,
    OPENROUTER_SITE_URL,
)
from app.agent.prompts import DEBUG_PROMPT
from app.agent.schemas import DebugAnalysisResult


class LLMAnalysisError(Exception):
    """Raised when the LLM call fails or returns an invalid response."""


def _build_llm():
    """
    Construct the chat model.

    Priority:
      1. OpenRouter — if OPENROUTER_API_KEY is set, always use it regardless
         of MODEL_PROVIDER.  OpenRouter is OpenAI-compatible and requires its
         own base_url + custom HTTP headers for the usage dashboard.
      2. LM Studio / custom OpenAI-compatible endpoint — MODEL_PROVIDER=openai
         with BASE_URL pointing at the local server.
      3. Any other LangChain provider — via init_chat_model() with
         MODEL_PROVIDER and the matching *_API_KEY in the environment.
    """
    # ── 1. OpenRouter ──────────────────────────────────────────────────────
    if OPENROUTER_API_KEY:
        return ChatOpenAI(
            model=MODEL_NAME,
            api_key=OPENROUTER_API_KEY,          # type: ignore[arg-type]
            base_url=OPENROUTER_BASE_URL,
            default_headers={
                # Shown in the OpenRouter usage dashboard
                "HTTP-Referer": OPENROUTER_SITE_URL,
                "X-Title": OPENROUTER_APP_TITLE,
            },
        )

    # ── 2. LM Studio / other OpenAI-compatible endpoint ───────────────────
    kwargs: dict = {
        "model": MODEL_NAME,
        "model_provider": MODEL_PROVIDER,
    }
    if BASE_URL and MODEL_PROVIDER == "openai":
        kwargs["base_url"] = BASE_URL

    # ── 3. Any provider supported by init_chat_model() ────────────────────
    return init_chat_model(**kwargs)


def build_chain() -> Runnable:
    """
    Build and return the LCEL debugging chain.

    Chain:  DEBUG_PROMPT | llm.with_structured_output(DebugAnalysisResult)

    Returns:
        A LangChain Runnable that accepts {"language": str, "source_code": str}
        and returns a validated DebugAnalysisResult instance.
    """
    llm = _build_llm()
    structured_llm = llm.with_structured_output(DebugAnalysisResult)
    return DEBUG_PROMPT | structured_llm


# Module-level chain instance (lazy-initialized on first call)
_chain: Runnable | None = None


def run_analysis(source_code: str, language: str) -> DebugAnalysisResult:
    """
    Run the debugging chain on the provided source code.

    Args:
        source_code: Raw source code string to analyze.
        language: Detected language label (e.g. "Python", "JavaScript").

    Returns:
        A validated DebugAnalysisResult Pydantic model.

    Raises:
        LLMAnalysisError: On connection failure, timeout, or schema validation error.
    """
    global _chain
    if _chain is None:
        _chain = build_chain()

    try:
        result = _chain.invoke({"language": language, "source_code": source_code})
    except Exception as exc:
        raise LLMAnalysisError(
            f"LLM analysis failed: {type(exc).__name__}: {exc}"
        ) from exc

    if not isinstance(result, DebugAnalysisResult):
        raise LLMAnalysisError(
            f"Unexpected response type from LLM: {type(result).__name__}"
        )

    return result

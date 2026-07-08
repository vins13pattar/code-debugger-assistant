"""
Central configuration for the Code Debugger Assistant.
All values are loaded from environment variables via .env file.
"""

import os
from dotenv import load_dotenv

load_dotenv()

# ─── LLM Provider ────────────────────────────────────────────────────────────
MODEL_PROVIDER: str = os.getenv("MODEL_PROVIDER", "openai")
MODEL_NAME: str = os.getenv("MODEL_NAME", "local-model")
BASE_URL: str | None = os.getenv("BASE_URL") or None  # None = use provider default

# OpenRouter: a dedicated key + fixed base URL.
# When OPENROUTER_API_KEY is set, the chain switches to OpenRouter automatically.
OPENROUTER_API_KEY: str | None = os.getenv("OPENROUTER_API_KEY") or None
OPENROUTER_BASE_URL: str = "https://openrouter.ai/api/v1"
# Optional: shown in OpenRouter usage dashboard
OPENROUTER_APP_TITLE: str = os.getenv("OPENROUTER_APP_TITLE", "Code Debugger Assistant")
OPENROUTER_SITE_URL: str = os.getenv("OPENROUTER_SITE_URL", "http://localhost")

# ─── Language Detection Map ───────────────────────────────────────────────────
EXTENSION_TO_LANGUAGE: dict[str, str] = {
    ".py": "Python",
    ".js": "JavaScript",
    ".ts": "TypeScript",
    ".jsx": "JavaScript (JSX)",
    ".tsx": "TypeScript (TSX)",
    ".java": "Java",
    ".go": "Go",
    ".cpp": "C++",
    ".cc": "C++",
    ".cxx": "C++",
    ".c": "C",
    ".h": "C/C++ Header",
    ".cs": "C#",
    ".rb": "Ruby",
    ".rs": "Rust",
    ".php": "PHP",
    ".swift": "Swift",
    ".kt": "Kotlin",
    ".html": "HTML",
    ".htm": "HTML",
    ".css": "CSS",
    ".scss": "SCSS",
    ".json": "JSON",
    ".yaml": "YAML",
    ".yml": "YAML",
    ".sh": "Shell",
    ".bash": "Bash",
    ".sql": "SQL",
    ".md": "Markdown",
}

# ─── File Handling ────────────────────────────────────────────────────────────
BACKUP_SUFFIX: str = ".bak"
CORRECTED_SUFFIX: str = "_corrected"
MAX_FILE_SIZE_BYTES: int = 500_000  # 500 KB hard cap

# ─── UI ───────────────────────────────────────────────────────────────────────
APP_TITLE: str = "Code Debugger Assistant"
APP_VERSION: str = "0.1.0"

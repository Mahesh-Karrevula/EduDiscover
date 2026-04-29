import os
from pathlib import Path

from dotenv import load_dotenv


load_dotenv()

BASE_DIR = Path(__file__).resolve().parents[1]


class Config:
    DEBUG = os.getenv("FLASK_ENV", "development") == "development"
    PORT = int(os.getenv("PORT", "5000"))
    FRONTEND_ORIGIN = os.getenv("FRONTEND_ORIGIN", "http://localhost:5173")
    FIRECRAWL_API_KEY = os.getenv("FIRECRAWL_API_KEY", "")
    FIRECRAWL_API_URL = os.getenv("FIRECRAWL_API_URL", "https://api.firecrawl.dev/v2/search")
    FIRECRAWL_TIMEOUT_MS = int(os.getenv("FIRECRAWL_TIMEOUT_MS", "20000"))
    FIRECRAWL_MAX_RESULTS = int(os.getenv("FIRECRAWL_MAX_RESULTS", "5"))
    GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
    GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
    GEMINI_API_BASE_URL = os.getenv(
        "GEMINI_API_BASE_URL",
        "https://generativelanguage.googleapis.com/v1beta/models",
    )
    GEMINI_TIMEOUT_MS = int(os.getenv("GEMINI_TIMEOUT_MS", "30000"))
    GEMINI_CONNECT_TIMEOUT_MS = int(os.getenv("GEMINI_CONNECT_TIMEOUT_MS", "10000"))
    GEMINI_MAX_RETRIES = int(os.getenv("GEMINI_MAX_RETRIES", "2"))
    GEMINI_RETRY_BACKOFF_MS = int(os.getenv("GEMINI_RETRY_BACKOFF_MS", "1200"))
    OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY", "")
    OPENROUTER_MODEL = os.getenv("OPENROUTER_MODEL", "openai/gpt-4o-mini")
    OPENROUTER_API_BASE_URL = os.getenv("OPENROUTER_API_BASE_URL", "https://openrouter.ai/api/v1")
    OPENROUTER_TIMEOUT_MS = int(os.getenv("OPENROUTER_TIMEOUT_MS", "40000"))
    OPENROUTER_APP_TITLE = os.getenv("OPENROUTER_APP_TITLE", "EduDiscover AI")
    OPENROUTER_HTTP_REFERER = os.getenv("OPENROUTER_HTTP_REFERER", FRONTEND_ORIGIN)
    MEMENTO_API_KEY = os.getenv("MEMENTO_API_KEY", "")
    MEMENTO_BASE_URL = os.getenv("MEMENTO_BASE_URL", "")
    MEMENTO_PROJECT = os.getenv("MEMENTO_PROJECT", "edudiscover-ai")
    SEARCH_HISTORY_LIMIT = int(os.getenv("SEARCH_HISTORY_LIMIT", "5"))
    SEARCH_HISTORY_FILE = os.getenv(
        "SEARCH_HISTORY_FILE",
        str(BASE_DIR / "data" / "search_history.json"),
    )

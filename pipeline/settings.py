"""Central settings for the Jacky Chan Macro IP multi-agent pipeline."""

from __future__ import annotations

import os
from pathlib import Path

try:
    from dotenv import load_dotenv
except ImportError:  # pragma: no cover - optional in minimal test envs
    def load_dotenv(*_args, **_kwargs) -> bool:
        return False

# Repository root (pipeline/settings.py -> repo root)
REPO_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(REPO_ROOT / ".env")

# Core directory paths
DATA_DIR = REPO_ROOT / "data"
HISTORY_DIR = DATA_DIR / "history"
PROMPTS_DIR = REPO_ROOT / "prompts"
CONTENT_DIR = REPO_ROOT / "content"
DRAFTS_DIR = REPO_ROOT / "drafts"
DRAFTS_PENDING_DIR = DRAFTS_DIR / "pending"
DRAFTS_PUBLISHED_DIR = DRAFTS_DIR / "published"
DRAFTS_REJECTED_DIR = DRAFTS_DIR / "rejected"

# Data files
MARKET_SNAPSHOT_PATH = DATA_DIR / "market_snapshot.json"
RISK_INDICATOR_PATH = DATA_DIR / "risk_indicator.json"
RISK_HISTORY_PATH = HISTORY_DIR / "risk_indicator_history.json"
DISCLAIMER_PATH = PROMPTS_DIR / "disclaimer.txt"

# Unified LLM provider configuration: "auto" (default) | "deepseek" | "openrouter" | "groq" | "openai_compat" | "vertex_express" | "gemini" | "github_models"
LLM_PROVIDER = os.getenv("LLM_PROVIDER", "auto").strip().lower()
DEEPSEEK_API_KEY = os.getenv("DEEPSEEK_API_KEY", "")
DEEPSEEK_BASE_URL = os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com")
DEEPSEEK_MODEL = os.getenv("DEEPSEEK_MODEL", "deepseek-chat")
OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY", "")
OPENROUTER_BASE_URL = os.getenv("OPENROUTER_BASE_URL", "https://openrouter.ai/api/v1")
OPENROUTER_MODEL = os.getenv("OPENROUTER_MODEL", "openrouter/free")
OPENROUTER_FALLBACKS = [
    m.strip()
    for m in os.getenv(
        "OPENROUTER_FALLBACKS",
        "openrouter/free",
    ).split(",")
    if m.strip()
]
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
GROQ_BASE_URL = os.getenv("GROQ_BASE_URL", "https://api.groq.com/openai/v1")
GROQ_MODEL = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")
GROQ_FALLBACKS = [
    m.strip()
    for m in os.getenv(
        "GROQ_FALLBACKS",
        "llama-3.3-70b-versatile,llama-3.1-8b-instant",
    ).split(",")
    if m.strip()
]
GITHUB_MODELS_BASE_URL = os.getenv("GITHUB_MODELS_BASE_URL", "https://models.github.ai/inference")
GITHUB_MODELS_MODEL = os.getenv("GITHUB_MODELS_MODEL", "openai/gpt-4.1-mini")
GITHUB_MODELS_FALLBACKS = [
    m.strip()
    for m in os.getenv(
        "GITHUB_MODELS_FALLBACKS",
        "openai/gpt-4.1-mini,openai/gpt-4o,openai/gpt-4o-mini",
    ).split(",")
    if m.strip()
]
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
LLM_BASE_URL = os.getenv("LLM_BASE_URL") or os.getenv("OPENAI_BASE_URL", "")
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "") or os.getenv("LLM_API_KEY", "")

WRITER_MODEL = os.getenv("GEMINI_WRITER_MODEL", "gemini-2.5-flash")
COMPLIANCE_MODEL = os.getenv("GEMINI_COMPLIANCE_MODEL", "gemini-2.5-flash")
STYLE_MODEL = os.getenv("GEMINI_STYLE_MODEL", "gemini-2.5-flash")

# Pipeline orchestration rules
MAX_RETRIES = int(os.getenv("MAX_RETRIES", "3"))
SITE_URL = (os.getenv("SITE_URL") or "https://jc-invest-talks-eight.vercel.app").rstrip("/")

# Telegram Bot notification settings (Draft Queue alerts)
TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "")
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID", "")

# GitHub PR & GitHub Models settings
GITHUB_TOKEN = os.getenv("GITHUB_TOKEN", "")
GITHUB_REPOSITORY = os.getenv("GITHUB_REPOSITORY", "")
GITHUB_DEFAULT_BRANCH = os.getenv("GITHUB_DEFAULT_BRANCH", "main")


def has_llm_credentials(provider: str | None = None) -> bool:
    """Return True if any valid LLM provider can be resolved with current credentials."""
    active = (provider or LLM_PROVIDER).strip().lower()
    if active == "deepseek":
        return bool(DEEPSEEK_API_KEY)
    if active == "openrouter":
        return bool(OPENROUTER_API_KEY or OPENAI_API_KEY.startswith("sk-or-"))
    if active == "groq":
        return bool(GROQ_API_KEY or OPENAI_API_KEY.startswith("gsk_"))
    if active == "github_models":
        return bool(GITHUB_TOKEN)
    if active in ("openai_compat", "openai"):
        return bool(OPENAI_API_KEY)
    if active in ("vertex_express", "gemini"):
        return bool(GEMINI_API_KEY)
    if active == "auto":
        return bool(
            DEEPSEEK_API_KEY
            or OPENROUTER_API_KEY
            or GROQ_API_KEY
            or OPENAI_API_KEY
            or GEMINI_API_KEY.startswith("AQ.")
            or GEMINI_API_KEY.startswith("AIza")
            or GITHUB_TOKEN
        )
    return False


def load_disclaimer() -> str:
    """Return the exact verbatim mandatory SFC disclaimer string."""
    return DISCLAIMER_PATH.read_text(encoding="utf-8").strip()


def load_prompt(filename: str) -> str:
    """Load a prompt template from prompts/."""
    return (PROMPTS_DIR / filename).read_text(encoding="utf-8").strip()

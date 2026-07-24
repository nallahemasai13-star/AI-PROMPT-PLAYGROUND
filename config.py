"""
config.py
---------
Central configuration for the AI Prompt Playground application.

Holds all constants, default values, and environment-driven settings so that
the rest of the codebase never hard-codes "magic strings". Keeping this in
one place makes the app easy to re-theme, re-point at a different model, or
extend with new prompt options without touching business logic elsewhere.
"""

import os

# --------------------------------------------------------------------------
# API configuration
# --------------------------------------------------------------------------
# The Groq (xAI) API is OpenAI-compatible and is reached via a Chat
# Completions style endpoint. The API key is NEVER hard-coded; it must be
# supplied via an environment variable or Streamlit secrets so it is safe to
# commit this repository publicly.
GROQ_API_BASE_URL = os.environ.get(
    "GROQ_API_BASE_URL",
    "https://api.groq.com/openai/v1"
)

GROQ_CHAT_ENDPOINT = f"{GROQ_API_BASE_URL}/chat/completions"

GROQ_API_KEY_ENV_VAR = "GROQ_API_KEY"

# Default / selectable models. Groq model names are configurable here so an
# operator can add new models as xAI releases them without code changes.
AVAILABLE_MODELS = [
"llama-3.3-70b-versatile",
"llama-3.1-8b-instant",
"meta-llama/llama-4-scout-17b-16e-instruct",
]
DEFAULT_MODEL = AVAILABLE_MODELS[0]

# Request tuning defaults
DEFAULT_TEMPERATURE = 0.7
DEFAULT_TOP_P = 1.0
REQUEST_TIMEOUT_SECONDS = 60
MAX_RETRIES = 2

# --------------------------------------------------------------------------
# App metadata
# --------------------------------------------------------------------------
APP_TITLE = "AI Prompt Playground"
APP_ICON = "🧠"
APP_SUBTITLE = "Design, test, and refine prompts with Groq"

# --------------------------------------------------------------------------
# Prompt engineering options
# --------------------------------------------------------------------------
PROMPT_TYPES = ["Zero-shot", "One-shot", "Few-shot"]

AUDIENCES = [
    "General Public",
    "Beginners",
    "Students",
    "Software Engineers",
    "Business Executives",
    "Researchers / Academics",
    "Marketers",
    "Children",
]

OUTPUT_FORMATS = [
    "Plain Text",
    "Markdown",
    "Bullet Points",
    "Numbered List",
    "Table",
    "JSON",
    "Code Block",
    "Step-by-Step Guide",
]

RESPONSE_LENGTHS = {
    "Concise": "Keep the response brief and to the point (roughly 1-3 short paragraphs or a short list).",
    "Balanced": "Provide a well-rounded response with enough detail to be useful, but avoid unnecessary padding.",
    "Detailed": "Provide an in-depth, comprehensive response covering nuances, edge cases, and examples.",
}
DEFAULT_RESPONSE_LENGTH = "Balanced"

DEFAULT_SYSTEM_PROMPT = (
    "You are a helpful, knowledgeable, and precise AI assistant. "
    "Answer clearly and adapt your tone to the audience and format requested."
)

# --------------------------------------------------------------------------
# History / storage
# --------------------------------------------------------------------------
MAX_HISTORY_SESSIONS = 100  # safety cap on how many past chats we retain
HISTORY_PREVIEW_CHARS = 40  # characters shown in the sidebar history list

# --------------------------------------------------------------------------
# UI
# --------------------------------------------------------------------------
TYPING_INDICATOR_TEXT = "Thinking"
SIDEBAR_WIDTH_PX = 280

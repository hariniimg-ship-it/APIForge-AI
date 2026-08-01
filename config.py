"""
config.py
---------
Central configuration for the APIForge AI Flask application.

Keeping all configuration in one place makes the app easier to reason about
and easier to deploy to different environments (local dev, Render, etc.)
without touching application code.
"""

import os
from dotenv import load_dotenv

# Load variables from a local .env file if one exists.
# On Render, environment variables are injected directly, so this is a no-op there.
load_dotenv()


class Config:
    """Base configuration shared by all environments."""

    # Flask
    SECRET_KEY = os.getenv("SECRET_KEY", "dev-secret-key-change-me")
    DEBUG = os.getenv("FLASK_ENV", "production") == "development"

    # OpenAI
   # Gemini
    GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
    GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-1.5-flash")

    # SQLite database (used only for optional prompt/history storage)
    BASE_DIR = os.path.abspath(os.path.dirname(__file__))
    DATABASE_PATH = os.path.join(BASE_DIR, "database", "history.db")

    # Generation limits
    MAX_DESCRIPTION_LENGTH = 2000
    REQUEST_TIMEOUT_SECONDS = 90


config = Config()

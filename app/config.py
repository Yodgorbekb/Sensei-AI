from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")


@dataclass(frozen=True)
class Settings:
    app_name: str = "Sensei AI"
    database_url: str = os.getenv("DATABASE_URL", f"sqlite:///{BASE_DIR / 'sensei_ai.db'}")
    gemini_api_key: str = os.getenv("GEMINI_API_KEY", "").strip()
    gemini_model: str = os.getenv("GEMINI_MODEL", "gemini-3.8-flash").strip()
    debug: bool = os.getenv("DEBUG", "false").lower() in {"1", "true", "yes"}


settings = Settings()

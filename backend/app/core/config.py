from functools import lru_cache
from pathlib import Path
import secrets
from typing import List
from pydantic_settings import BaseSettings, SettingsConfigDict


BASE_DIR = Path(__file__).resolve().parent.parent.parent


class Settings(BaseSettings):
    APP_NAME: str = "AgroSense AI - Fertilizer Optimization System"
    APP_ENV: str = "development"
    # Loaded from .env; ephemeral random fallback avoids hardcoded secrets in source code.
    SECRET_KEY: str = ""
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 1440
    DATABASE_URL: str = f"sqlite:///{(BASE_DIR / 'agrosense.db').as_posix()}"
    CORS_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173,http://localhost:8000"
    MODEL_PATH: str = str(BASE_DIR / "fert_model.pkl")
    CROP_MODEL_PATH: str = str(BASE_DIR / "crop_model.pkl")
    ESP32_API_KEY: str = ""
    GEMINI_API_KEY: str = ""
    OPENAI_API_KEY: str = ""

    model_config = SettingsConfigDict(
        env_file=str(BASE_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def cors_origins_list(self) -> List[str]:
        origins = [o.strip() for o in self.CORS_ORIGINS.split(",") if o.strip()]
        return origins or ["*"]


@lru_cache()
def get_settings() -> Settings:
    cfg = Settings()
    if not cfg.SECRET_KEY:
        cfg.SECRET_KEY = secrets.token_urlsafe(32)
    return cfg

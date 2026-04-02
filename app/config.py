from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    """Configuration centralisee via variables d'environnement."""

    # Application
    APP_NAME: str = "LLM Guard"
    ENVIRONMENT: str = "development"
    LOG_LEVEL: str = "INFO"

    # LLM Providers
    OPENAI_API_KEY: str = ""
    ANTHROPIC_API_KEY: str = ""
    DEFAULT_LLM_PROVIDER: str = "openai"
    DEFAULT_MODEL: str = "gpt-4o-mini"

    # Database
    DATABASE_URL: str = "sqlite+aiosqlite:///./llm_guard.db"
    REDIS_URL: str = "redis://localhost:6379/0"

    # Security
    SECRET_KEY: str = "change-me-in-production"
    API_KEY: str = ""

    # Module Settings
    INJECTION_BLOCK_THRESHOLD: float = 0.7
    HALLUCINATION_CHECK_FACTS: bool = True
    PII_SCORE_THRESHOLD: float = 0.4
    PII_DEFAULT_LANGUAGE: str = "fr"

    class Config:
        env_file = ".env"
        case_sensitive = True


@lru_cache()
def get_settings() -> Settings:
    return Settings()

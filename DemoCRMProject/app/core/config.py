"""Application configuration."""

import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    """Runtime settings loaded from environment variables with sensible defaults."""

    app_name: str = os.getenv("APP_NAME", "Contractor CRM API")
    app_version: str = os.getenv("APP_VERSION", "0.1.0")
    api_prefix: str = os.getenv("API_PREFIX", "/api/v1")
    database_url: str = os.getenv("DATABASE_URL", "sqlite:///./data/contractor_crm.db")
    seed_count: int = int(os.getenv("SEED_COUNT", "1000"))
    auto_seed: bool = os.getenv("AUTO_SEED", "true").lower() in {"1", "true", "yes"}


settings = Settings()

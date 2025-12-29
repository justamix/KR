"""Application configuration helpers."""
from __future__ import annotations

import os
from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Runtime settings with sane defaults for local development."""

    database_url: str = Field(
        default="sqlite:///./lms.db",
        description="SQLAlchemy connection string.",
    )
    stats_sample_size: int = Field(
        default=500,
        description="Maximum amount of operation logs to consider for result analysis.",
    )

    class Config:
        env_file = os.getenv("CQRS_ENV_FILE", ".env")
        env_prefix = "CQRS_"


@lru_cache()
def get_settings() -> Settings:
    return Settings()

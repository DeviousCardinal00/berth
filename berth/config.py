"""Application configuration."""

from __future__ import annotations

import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    """Runtime settings loaded from environment with sane defaults."""

    database_url: str = "sqlite:///./berth.db"
    default_timezone: str = "UTC"
    page_size_default: int = 50
    page_size_max: int = 200

    @classmethod
    def from_env(cls) -> Settings:
        return cls(
            database_url=os.environ.get("BERTH_DATABASE_URL", "sqlite:///./berth.db"),
            default_timezone=os.environ.get("BERTH_DEFAULT_TIMEZONE", "UTC"),
            page_size_default=int(os.environ.get("BERTH_PAGE_SIZE_DEFAULT", "50")),
            page_size_max=int(os.environ.get("BERTH_PAGE_SIZE_MAX", "200")),
        )


settings = Settings.from_env()

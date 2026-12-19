"""Configuration settings for the local agent."""

import sys
from pathlib import Path
from typing import Optional

from pydantic_settings import BaseSettings


def _resolve_knowledge_base_path(default: str) -> str:
    """Resolve the knowledge base path, accounting for PyInstaller bundling.

    When the sidecar is packaged as a PyInstaller onefile executable, data
    files (including knowledge-base JSON) are extracted to a temporary
    directory exposed via ``sys._MEIPASS``. Fall back to that location so
    the bundled executable can find its knowledge base at runtime.
    """
    if getattr(sys, "_MEIPASS", None):
        bundled = Path(sys._MEIPASS) / "knowledge-base"
        if bundled.exists():
            return str(bundled)
    return default


class Settings(BaseSettings):
    cloud_api_base_url: str = "http://localhost:3000"
    knowledge_base_path: str = _resolve_knowledge_base_path("./knowledge-base")
    allowlist_cache_ttl: int = 3600
    request_timeout: int = 30
    log_level: str = "INFO"

    class Config:
        env_prefix = "FIXMYTECH_"
        env_file = ".env"
        extra = "ignore"


settings = Settings()
"""Runtime configuration for the FastAPI backend."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from typing import Optional, Tuple

from backend.security import RateLimitConfig

try:
    from dotenv import load_dotenv
except ImportError:  # pragma: no cover - python-dotenv is a declared dependency
    def load_dotenv(*_args, **_kwargs) -> bool:  # type: ignore[misc]
        return False


@dataclass(frozen=True)
class Settings:
    """Environment-derived backend settings (no secrets are stored here)."""

    cors_origins: Tuple[str, ...]
    api_title: str = "Credit Risk Multi-Agent API"
    operator_token: Optional[str] = None
    rate_limits: RateLimitConfig = field(default_factory=RateLimitConfig)

    @classmethod
    def load(cls) -> "Settings":
        """Load `.env` if present and build immutable settings."""
        load_dotenv()
        raw_origins = os.getenv(
            "CORS_ORIGINS",
            "http://localhost:5173,http://127.0.0.1:5173",
        )
        origins = tuple(
            origin.strip()
            for origin in raw_origins.split(",")
            if origin.strip()
        )
        return cls(
            cors_origins=origins,
            operator_token=os.getenv("OPERATOR_TOKEN", "").strip() or None,
            rate_limits=RateLimitConfig.from_env(),
        )

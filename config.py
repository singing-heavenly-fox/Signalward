from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path

try:  # pragma: no cover - optional dependency
    from dotenv import load_dotenv

    load_dotenv()
except ImportError:  # pragma: no cover
    pass


@lru_cache(maxsize=1)
def get_settings() -> dict:
    """Load application settings from environment / .env file."""
    return {
        "APP_NAME": "Signalward",
        "YDC_API_KEY": os.getenv("YDC_API_KEY", ""),
        "MOCK_MODE": os.getenv("MOCK_MODE", "false").lower() == "true",
        "DB_PATH": os.getenv(
            "DB_PATH", str(Path(__file__).resolve().parent.parent / "signalward.db")
        ),
        "PORT": int(os.getenv("PORT", "8000")),
        "WEBHOOK_URL": os.getenv("WEBHOOK_URL", ""),
    }

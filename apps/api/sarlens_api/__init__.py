"""SARLens API foundation package (T01)."""

from __future__ import annotations

APP_NAME = "sarlens-api"
APP_VERSION = "0.1.0"


def get_service_status() -> dict[str, str]:
    """Return minimal service metadata for T01 foundation verification."""
    return {
        "service": APP_NAME,
        "version": APP_VERSION,
        "status": "foundation",
    }

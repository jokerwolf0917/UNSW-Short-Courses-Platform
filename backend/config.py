import os

from fastapi import HTTPException


def dev_auth_enabled() -> bool:
    """Only explicitly enabled, local development instances may bypass login."""
    return os.getenv("UNSW_ENABLE_DEV_AUTH") == "1"


def require_dev_mode() -> None:
    if not dev_auth_enabled():
        raise HTTPException(status_code=404, detail="Not found")


def cors_origins() -> list[str]:
    raw = os.getenv(
        "UNSW_CORS_ORIGINS",
        "http://localhost:5173,http://127.0.0.1:5173",
    )
    origins = [origin.strip() for origin in raw.split(",") if origin.strip()]
    if "*" in origins:
        raise ValueError("UNSW_CORS_ORIGINS must list explicit frontend origins")
    return origins

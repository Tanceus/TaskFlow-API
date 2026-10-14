from fastapi import Depends, HTTPException, Request, status

from app.config import Settings, get_settings
from app.services.rate_limiter import RateLimiter


def enforce_rate_limit(request: Request, settings: Settings = Depends(get_settings)) -> None:
    _enforce(
        request,
        settings,
        scope="api",
        limit=settings.rate_limit_requests,
        window_seconds=settings.rate_limit_window_seconds,
    )


def enforce_auth_rate_limit(request: Request, settings: Settings = Depends(get_settings)) -> None:
    _enforce(
        request,
        settings,
        scope="auth",
        limit=settings.auth_rate_limit_requests,
        window_seconds=settings.auth_rate_limit_window_seconds,
    )


def _enforce(request: Request, settings: Settings, scope: str, limit: int, window_seconds: int) -> None:
    if not settings.rate_limit_enabled:
        return
    host = request.client.host if request.client else "unknown"
    limiter: RateLimiter = request.app.state.rate_limiter
    allowed = limiter.allow(
        request.app.state.redis,
        f"taskflow:rl:{scope}:{host}",
        limit,
        window_seconds,
    )
    if not allowed:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Rate limit exceeded",
            headers={"Retry-After": str(window_seconds)},
        )

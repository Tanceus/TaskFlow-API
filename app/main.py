import logging
from contextlib import asynccontextmanager

import app.models  # noqa: F401
from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy.exc import OperationalError, TimeoutError as PoolTimeoutError

from app.config import assert_runtime_safety, get_settings
from app.database import Base, make_engine, make_session_factory, wait_for_database
from app.exceptions import AppError
from app.routers import auth, health, tasks
from app.services.cache import CacheService, connect_redis
from app.services.rate_limiter import RateLimiter
from app.utils.security import dummy_password_hash

logger = logging.getLogger(__name__)


def create_app() -> FastAPI:
    settings = get_settings()

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        logging.basicConfig(
            level=logging.INFO,
            format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
        )
        assert_runtime_safety(settings)
        dummy_password_hash()  # Compute once here so the first failed login is not slower.
        engine = make_engine(settings.database_url)
        wait_for_database(engine)
        Base.metadata.create_all(bind=engine)
        app.state.engine = engine
        app.state.session_factory = make_session_factory(engine)
        redis_client = None if settings.environment == "test" else connect_redis(settings.redis_url)
        app.state.redis = redis_client
        app.state.cache = CacheService(redis_client, ttl_seconds=settings.cache_ttl_seconds)
        app.state.rate_limiter = RateLimiter()
        logger.info("TaskFlow API started")
        yield
        engine.dispose()

    app = FastAPI(
        title=settings.app_name,
        version="1.0.0",
        summary="A small task management API.",
        lifespan=lifespan,
    )
    app.add_exception_handler(AppError, _app_error_handler)
    app.add_exception_handler(RequestValidationError, _validation_error_handler)
    app.add_exception_handler(OperationalError, _database_error_handler)
    app.add_exception_handler(PoolTimeoutError, _database_error_handler)
    app.add_exception_handler(Exception, _unhandled_error_handler)
    origins = [origin.strip() for origin in settings.cors_origins.split(",") if origin.strip()]
    if origins:
        app.add_middleware(
            CORSMiddleware,
            allow_origins=origins,
            allow_credentials=False,
            allow_methods=["GET", "POST", "PATCH", "DELETE", "OPTIONS"],
            allow_headers=["Authorization", "Content-Type"],
        )
    app.include_router(health.router)
    app.include_router(auth.router, prefix="/api/v1")
    app.include_router(tasks.router, prefix="/api/v1")
    return app


def _app_error_handler(request: Request, exc: AppError) -> JSONResponse:
    return JSONResponse(status_code=exc.status_code, content={"detail": exc.message})


def _database_error_handler(request: Request, exc: Exception) -> JSONResponse:
    # Log only the type. The full message can include the SQL and its values.
    logger.error("Database is unavailable (%s)", exc.__class__.__name__)
    return JSONResponse(status_code=503, content={"detail": "Database is unavailable"})


def _validation_error_handler(request: Request, exc: RequestValidationError) -> JSONResponse:
    errors = []
    for error in exc.errors():
        location = [str(part) for part in error.get("loc", []) if part not in {"body", "query", "path"}]
        errors.append(
            {
                "field": ".".join(location) if location else "request",
                "message": error.get("msg", "Invalid value"),
            }
        )
    return JSONResponse(status_code=422, content={"detail": "Validation error", "errors": errors})


def _unhandled_error_handler(request: Request, exc: Exception) -> JSONResponse:
    if isinstance(exc, HTTPException):
        return JSONResponse(
            status_code=exc.status_code,
            content={"detail": exc.detail},
            headers=exc.headers,
        )
    logger.exception("Unhandled application error")
    return JSONResponse(status_code=500, content={"detail": "Internal server error"})


app = create_app()

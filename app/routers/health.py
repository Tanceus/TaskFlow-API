from fastapi import APIRouter, Depends, Request
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.dependencies.database import get_db

router = APIRouter(tags=["Health"])


@router.get("/")
def root() -> dict[str, str]:
    return {"name": "TaskFlow API", "health": "/health", "docs": "/docs"}


@router.get("/health")
def health(request: Request, db: Session = Depends(get_db)) -> JSONResponse:
    database_status = "up"
    try:
        db.execute(text("SELECT 1"))
    except Exception:
        database_status = "down"

    redis_status = "down"
    client = getattr(request.app.state, "redis", None)
    if client is not None:
        try:
            if client.ping():
                redis_status = "up"
        except Exception:
            redis_status = "down"

    if database_status != "up":
        overall = "down"
        status_code = 503
    elif redis_status != "up":
        overall = "degraded"
        status_code = 200
    else:
        overall = "ok"
        status_code = 200

    return JSONResponse(
        status_code=status_code,
        content={"status": overall, "database": database_status, "redis": redis_status},
    )

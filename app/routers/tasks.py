from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Path, Query, Request, Response
from sqlalchemy.orm import Session

from app.dependencies.auth import get_current_user
from app.dependencies.database import get_db
from app.dependencies.rate_limit import enforce_rate_limit
from app.enums import TaskStatus
from app.models.user import User
from app.schemas.task import TaskCreate, TaskListResponse, TaskRead, TaskUpdate
from app.services import task_service
from app.services.cache import CacheService

# The id column is a 32-bit integer in PostgreSQL.
TaskId = Annotated[int, Path(le=2**31 - 1)]

router = APIRouter(
    prefix="/tasks",
    tags=["Tasks"],
    dependencies=[Depends(enforce_rate_limit)],
)


@router.post("", response_model=TaskRead, status_code=201)
def create_task(
    payload: TaskCreate,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> TaskRead:
    task = task_service.create_task(db, _cache(request), current_user.id, payload)
    return TaskRead.model_validate(task)


@router.get("", response_model=TaskListResponse)
def list_tasks(
    request: Request,
    task_status: TaskStatus | None = Query(default=None, alias="status"),
    page: int = Query(default=1, ge=1, le=1_000_000),
    page_size: int = Query(default=20, ge=1, le=100),
    sort_by: Literal["created_at", "updated_at", "title", "due_date", "priority"] = Query(default="created_at"),
    order: Literal["asc", "desc"] = Query(default="desc"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> TaskListResponse:
    return task_service.list_tasks(
        db,
        _cache(request),
        current_user.id,
        status=task_status,
        page=page,
        page_size=page_size,
        sort_by=sort_by,
        order=order,
    )


@router.get("/{task_id}", response_model=TaskRead)
def get_task(
    task_id: TaskId,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> TaskRead:
    return TaskRead.model_validate(task_service.get_task(db, current_user.id, task_id))


@router.patch("/{task_id}", response_model=TaskRead)
def update_task(
    task_id: TaskId,
    payload: TaskUpdate,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> TaskRead:
    task = task_service.update_task(db, _cache(request), current_user.id, task_id, payload)
    return TaskRead.model_validate(task)


@router.delete("/{task_id}", status_code=204)
def delete_task(
    task_id: TaskId,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Response:
    task_service.delete_task(db, _cache(request), current_user.id, task_id)
    return Response(status_code=204)


@router.post("/{task_id}/complete", response_model=TaskRead)
def complete_task(
    task_id: TaskId,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> TaskRead:
    task = task_service.complete_task(db, _cache(request), current_user.id, task_id)
    return TaskRead.model_validate(task)


def _cache(request: Request) -> CacheService:
    return request.app.state.cache

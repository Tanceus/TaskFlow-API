import logging

from pydantic import ValidationError
from sqlalchemy import case, func, select
from sqlalchemy.orm import Session

from app.enums import TaskPriority, TaskStatus
from app.exceptions import NotFoundError
from app.models.task import Task
from app.schemas.task import TaskCreate, TaskListResponse, TaskRead, TaskUpdate
from app.services.cache import CacheService, task_list_cache_key
from app.utils.time import utcnow

logger = logging.getLogger(__name__)


def create_task(db: Session, cache: CacheService, owner_id: int, data: TaskCreate) -> Task:
    now = utcnow()
    task = Task(
        title=data.title,
        description=data.description,
        status=data.status,
        priority=data.priority,
        due_date=data.due_date,
        owner_id=owner_id,
        created_at=now,
        updated_at=now,
        completed_at=now if data.status == TaskStatus.completed else None,
    )
    db.add(task)
    db.commit()
    db.refresh(task)
    cache.invalidate_user_tasks(owner_id)
    return task


def get_task(db: Session, owner_id: int, task_id: int) -> Task:
    task = db.get(Task, task_id)
    if task is None or task.owner_id != owner_id:
        raise NotFoundError("Task not found")
    return task


def list_tasks(
    db: Session,
    cache: CacheService,
    owner_id: int,
    *,
    status: TaskStatus | None,
    page: int,
    page_size: int,
    sort_by: str,
    order: str,
) -> TaskListResponse:
    status_value = status.value if status else None
    key = task_list_cache_key(owner_id, status_value, page, page_size, sort_by, order)
    cached = cache.get_json(key)
    if cached is not None:
        try:
            return TaskListResponse.model_validate(cached)
        except ValidationError:
            logger.warning("Ignoring cache entry with an unexpected shape for %s", key)

    filters = [Task.owner_id == owner_id]
    if status is not None:
        filters.append(Task.status == status)

    total = db.scalar(select(func.count(Task.id)).where(*filters)) or 0
    stmt = (
        select(Task)
        .where(*filters)
        .order_by(*_sort_expressions(sort_by, order))
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    items = list(db.scalars(stmt).all())
    pages = (total + page_size - 1) // page_size if total else 0
    response = TaskListResponse(
        items=[TaskRead.model_validate(item) for item in items],
        total=total,
        page=page,
        page_size=page_size,
        pages=pages,
    )
    cache.set_json(key, response.model_dump(mode="json"))
    return response


def update_task(
    db: Session,
    cache: CacheService,
    owner_id: int,
    task_id: int,
    data: TaskUpdate,
) -> Task:
    task = get_task(db, owner_id, task_id)
    changes = data.model_dump(exclude_unset=True)
    for field, value in changes.items():
        setattr(task, field, value)
    if "status" in changes:
        if task.status == TaskStatus.completed and task.completed_at is None:
            task.completed_at = utcnow()
        elif task.status != TaskStatus.completed:
            task.completed_at = None
    task.updated_at = utcnow()
    db.commit()
    db.refresh(task)
    cache.invalidate_user_tasks(owner_id)
    return task


def delete_task(db: Session, cache: CacheService, owner_id: int, task_id: int) -> None:
    task = get_task(db, owner_id, task_id)
    db.delete(task)
    db.commit()
    cache.invalidate_user_tasks(owner_id)


def complete_task(db: Session, cache: CacheService, owner_id: int, task_id: int) -> Task:
    task = get_task(db, owner_id, task_id)
    if task.status != TaskStatus.completed:
        now = utcnow()
        task.status = TaskStatus.completed
        task.completed_at = now
        task.updated_at = now
        db.commit()
        db.refresh(task)
        cache.invalidate_user_tasks(owner_id)
    return task


def _sort_expressions(sort_by: str, order: str):
    columns = {
        "created_at": Task.created_at,
        "updated_at": Task.updated_at,
        "title": Task.title,
        "due_date": Task.due_date,
        "priority": case(
            (Task.priority == TaskPriority.low, 1),
            (Task.priority == TaskPriority.medium, 2),
            (Task.priority == TaskPriority.high, 3),
            else_=2,
        ),
    }
    column = columns[sort_by]
    primary = column.desc() if order == "desc" else column.asc()
    secondary = Task.id.desc() if order == "desc" else Task.id.asc()
    return primary, secondary

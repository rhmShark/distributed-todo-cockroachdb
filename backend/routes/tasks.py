from datetime import datetime
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Header, HTTPException
from psycopg import errors
from pydantic import BaseModel, Field

from database import pool
from services.idempotency import check_idempotency, save_idempotency
from services.retry import run_with_retry

router = APIRouter(prefix="/tasks", tags=["tasks"])

COLS = (
    "id, project_id, assignee_id, title, status, priority, estimated_minutes, "
    "due_date, box_start, box_end, actual_minutes, version"
)


class TaskCreate(BaseModel):
    project_id: UUID
    assignee_id: UUID
    title: str = Field(min_length=1, max_length=255)
    priority: int = Field(default=2, ge=1, le=3)
    estimated_minutes: int = Field(gt=0)
    due_date: datetime


class TaskUpdate(BaseModel):
    version: int = Field(ge=1)
    title: str | None = Field(default=None, min_length=1, max_length=255)
    priority: int | None = Field(default=None, ge=1, le=3)
    estimated_minutes: int | None = Field(default=None, gt=0)
    due_date: datetime | None = None
    status: Literal["planned", "in_box", "completed"] | None = None


def _iso(value):
    return value.isoformat() if value else None


def _to_dict(r):
    return {
        "id": str(r[0]),
        "project_id": str(r[1]),
        "assignee_id": str(r[2]),
        "title": r[3],
        "status": r[4],
        "priority": r[5],
        "estimated_minutes": r[6],
        "due_date": _iso(r[7]),
        "box_start": _iso(r[8]),
        "box_end": _iso(r[9]),
        "actual_minutes": r[10],
        "version": r[11],
    }


@router.post("", status_code=201)
def create_task(
    body: TaskCreate, idempotency_key: str | None = Header(default=None)
):
    if idempotency_key and len(idempotency_key) > 100:
        raise HTTPException(status_code=422, detail="Idempotency-Key max length is 100")

    payload = body.model_dump(mode="json")

    def attempt():
        with pool.connection() as conn:
            with conn.transaction():
                with conn.cursor() as cur:
                    # key check, insert and key save all run in ONE transaction
                    if idempotency_key:
                        saved = check_idempotency(cur, idempotency_key, payload)
                        if saved is not None:
                            return saved
                    row = cur.execute(
                        "INSERT INTO tasks (project_id, assignee_id, title, priority, "
                        "estimated_minutes, due_date) VALUES (%s, %s, %s, %s, %s, %s) "
                        f"RETURNING {COLS}",
                        (
                            body.project_id,
                            body.assignee_id,
                            body.title,
                            body.priority,
                            body.estimated_minutes,
                            body.due_date,
                        ),
                    ).fetchone()
                    result = _to_dict(row)
                    if idempotency_key:
                        save_idempotency(cur, idempotency_key, payload, result)
                    return result

    try:
        return run_with_retry(attempt)
    except ValueError as e:
        raise HTTPException(status_code=409, detail=str(e))
    except errors.ForeignKeyViolation:
        raise HTTPException(status_code=404, detail="Project or assignee not found")
    except errors.CheckViolation:
        raise HTTPException(status_code=422, detail="Invalid task data (blank title?)")


@router.get("/{task_id}")
def get_task(task_id: UUID):
    with pool.connection() as conn:
        row = conn.execute(
            f"SELECT {COLS} FROM tasks WHERE id = %s", (task_id,)
        ).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Task not found")
    return _to_dict(row)


@router.patch("/{task_id}")
def update_task(task_id: UUID, body: TaskUpdate):
    changes = body.model_dump(exclude={"version"}, exclude_none=True)
    if not changes:
        raise HTTPException(status_code=422, detail="No fields to update")

    set_sql = ", ".join(f"{col} = %s" for col in changes)
    params = list(changes.values()) + [task_id, body.version]

    def attempt():
        with pool.connection() as conn:
            with conn.transaction():
                # optimistic concurrency: only update if the version still matches
                row = conn.execute(
                    f"UPDATE tasks SET {set_sql}, version = version + 1 "
                    f"WHERE id = %s AND version = %s RETURNING {COLS}",
                    params,
                ).fetchone()
                if row is not None:
                    return _to_dict(row)
                exists = conn.execute(
                    "SELECT 1 FROM tasks WHERE id = %s", (task_id,)
                ).fetchone()
                if exists is None:
                    raise HTTPException(status_code=404, detail="Task not found")
                raise HTTPException(
                    status_code=409, detail="Version mismatch: task was changed by someone else"
                )

    try:
        return run_with_retry(attempt)
    except errors.CheckViolation:
        raise HTTPException(status_code=422, detail="Invalid task data")
from datetime import datetime
from uuid import UUID

from fastapi import APIRouter, HTTPException
from psycopg import errors
from pydantic import BaseModel, Field

from database import pool

router = APIRouter(prefix="/projects", tags=["projects"])


class ProjectCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    deadline: datetime


def _iso(value):
    return value.isoformat() if value else None


@router.post("", status_code=201)
def create_project(body: ProjectCreate):
    try:
        with pool.connection() as conn:
            row = conn.execute(
                "INSERT INTO projects (name, deadline) VALUES (%s, %s) "
                "RETURNING id, name, deadline, created_at",
                (body.name, body.deadline),
            ).fetchone()
    except errors.CheckViolation:
        raise HTTPException(status_code=422, detail="Project name cannot be blank")
    return {
        "id": str(row[0]),
        "name": row[1],
        "deadline": _iso(row[2]),
        "created_at": _iso(row[3]),
    }


@router.get("/{project_id}/timeline")
def get_timeline(project_id: UUID):
    with pool.connection() as conn:
        project = conn.execute(
            "SELECT id, name FROM projects WHERE id = %s", (project_id,)
        ).fetchone()
        if project is None:
            raise HTTPException(status_code=404, detail="Project not found")
        rows = conn.execute(
            "SELECT id, title, status, assignee_id, box_start, box_end, due_date "
            "FROM tasks WHERE project_id = %s AND box_start IS NOT NULL "
            "ORDER BY box_start",
            (project_id,),
        ).fetchall()
    return {
        "project_id": str(project[0]),
        "name": project[1],
        "tasks": [
            {
                "id": str(r[0]),
                "title": r[1],
                "status": r[2],
                "assignee_id": str(r[3]),
                "box_start": _iso(r[4]),
                "box_end": _iso(r[5]),
                "due_date": _iso(r[6]),
            }
            for r in rows
        ],
    }
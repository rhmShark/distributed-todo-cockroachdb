from uuid import UUID

from fastapi import APIRouter, HTTPException
from psycopg import errors
from pydantic import BaseModel, Field

from database import pool

router = APIRouter(prefix="/users", tags=["users"])

COLS = "id, username, daily_capacity_minutes, total_focus_minutes, created_at"


class UserCreate(BaseModel):
    username: str = Field(min_length=1, max_length=50)
    daily_capacity_minutes: int = Field(default=240, gt=0)


def _to_dict(row):
    return {
        "id": str(row[0]),
        "username": row[1],
        "daily_capacity_minutes": row[2],
        "total_focus_minutes": row[3],
        "created_at": row[4].isoformat(),
    }


@router.post("", status_code=201)
def create_user(body: UserCreate):
    try:
        with pool.connection() as conn:
            row = conn.execute(
                f"INSERT INTO users (username, daily_capacity_minutes) "
                f"VALUES (%s, %s) RETURNING {COLS}",
                (body.username, body.daily_capacity_minutes),
            ).fetchone()
    except errors.UniqueViolation:
        raise HTTPException(status_code=409, detail="Username already exists")
    return _to_dict(row)


@router.get("/{user_id}")
def get_user(user_id: UUID):
    with pool.connection() as conn:
        row = conn.execute(
            f"SELECT {COLS} FROM users WHERE id = %s", (user_id,)
        ).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="User not found")
    return _to_dict(row)
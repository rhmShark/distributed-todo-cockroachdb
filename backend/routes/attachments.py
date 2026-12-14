
from uuid import UUID

from fastapi import APIRouter, HTTPException
from psycopg import errors
from pydantic import BaseModel, Field

from database import pool
from services.retry import run_with_retry


router = APIRouter(
    prefix="/tasks",
    tags=["attachments"]
)


class AttachmentCreate(BaseModel):

    file_name: str = Field(
        min_length=1,
        max_length=255
    )

    file_url_or_path: str = Field(
        min_length=1
    )

    finding_note: str | None = None

    actual_minutes: int = Field(
        ge=0
    )


@router.post("/{task_id}/attachments", status_code=201)
def create_attachment(
    task_id: UUID,
    body: AttachmentCreate
):

    def attempt():

        with pool.connection() as conn:
            with conn.transaction():

                # Check task exists
                task = conn.execute(
                    """
                    SELECT assignee_id
                    FROM tasks
                    WHERE id = %s
                    FOR UPDATE
                    """,
                    (task_id,),
                ).fetchone()

                if task is None:
                    raise HTTPException(
                        status_code=404,
                        detail="Task not found"
                    )

                # Insert attachment
                attachment = conn.execute(
                    """
                    INSERT INTO task_attachments
                    (
                        task_id,
                        file_name,
                        file_url_or_path,
                        finding_note
                    )
                    VALUES (%s, %s, %s, %s)
                    RETURNING
                        id,
                        task_id,
                        file_name,
                        file_url_or_path,
                        finding_note,
                        uploaded_at
                    """,
                    (
                        task_id,
                        body.file_name,
                        body.file_url_or_path,
                        body.finding_note,
                    ),
                ).fetchone()

                # Complete task
                conn.execute(
                    """
                    UPDATE tasks
                    SET status = 'completed',
                        actual_minutes = %s,
                        version = version + 1
                    WHERE id = %s
                    """,
                    (
                        body.actual_minutes,
                        task_id,
                    ),
                )

                # Update user's focus time
                conn.execute(
                    """
                    UPDATE users
                    SET total_focus_minutes =
                        total_focus_minutes + %s
                    WHERE id = %s
                    """,
                    (
                        body.actual_minutes,
                        task[0],
                    ),
                )

                return {
                    "id": str(attachment[0]),
                    "task_id": str(attachment[1]),
                    "file_name": attachment[2],
                    "file_url_or_path": attachment[3],
                    "finding_note": attachment[4],
                    "uploaded_at": attachment[5].isoformat(),
                    "task_status": "completed",
                    "actual_minutes": body.actual_minutes,
                }

    try:
        return run_with_retry(attempt)

    except errors.ForeignKeyViolation:
        raise HTTPException(
            status_code=404,
            detail="Task or assignee not found"
        )

    except errors.CheckViolation:
        raise HTTPException(
            status_code=422,
            detail="Invalid attachment or actual_minutes"
        )

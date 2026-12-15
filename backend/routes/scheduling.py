
from datetime import datetime, timezone
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, HTTPException, Query
from psycopg import errors

from database import pool
from services.retry import run_with_retry
from services.scheduler import schedule_tasks


router = APIRouter(tags=["scheduling"])


@router.post("/users/{user_id}/auto-schedule")
def auto_schedule(
    user_id: UUID,
    algo: Literal["edf", "sjf"] = Query(default="edf"),
):

    def attempt():

        with pool.connection() as conn:
            with conn.transaction():

                # Lock the user row to prevent concurrent scheduling
                user = conn.execute(
                    """
                    SELECT daily_capacity_minutes
                    FROM users
                    WHERE id = %s
                    FOR UPDATE
                    """,
                    (user_id,),
                ).fetchone()

                if user is None:
                    raise HTTPException(
                        status_code=404,
                        detail="User not found"
                    )

                capacity = user[0]

                # Find the last reserved time of existing tasks
                last_box = conn.execute(
                    """
                    SELECT MAX(box_end)
                    FROM tasks
                    WHERE assignee_id = %s
                    AND status = 'in_box'
                    """,
                    (user_id,),
                ).fetchone()

                now = datetime.now(timezone.utc)

                start_time = now

                if last_box[0] is not None:
                    start_time = max(now, last_box[0])

                # Get planned tasks
                rows = conn.execute(
                    """
                    SELECT id, estimated_minutes, due_date
                    FROM tasks
                    WHERE assignee_id = %s
                    AND status = 'planned'
                    """,
                    (user_id,),
                ).fetchall()

                tasks = [
                    {
                        "id": row[0],
                        "estimated_minutes": row[1],
                        "due_date": row[2],
                    }
                    for row in rows
                ]

                # Run scheduling algorithm after reserved tasks
                boxes = schedule_tasks(
                    tasks,
                    daily_capacity_minutes=capacity,
                    start_time=start_time,
                    algo=algo,
                )

                updated = []

                # Update tasks
                for task_id, box_start, box_end in boxes:

                    row = conn.execute(
                        """
                        UPDATE tasks
                        SET box_start = %s,
                            box_end = %s,
                            status = 'in_box',
                            version = version + 1
                        WHERE id = %s
                        AND assignee_id = %s
                        AND status = 'planned'
                        RETURNING id, box_start, box_end, version
                        """,
                        (
                            box_start,
                            box_end,
                            task_id,
                            user_id,
                        ),
                    ).fetchone()

                    if row is not None:
                        updated.append({
                            "task_id": str(row[0]),
                            "box_start": row[1].isoformat(),
                            "box_end": row[2].isoformat(),
                            "version": row[3],
                        })

                return {
                    "user_id": str(user_id),
                    "algo": algo,
                    "scheduled_count": len(updated),
                    "tasks": updated,
                }

    try:
        return run_with_retry(attempt)

    except ValueError as exc:
        raise HTTPException(
            status_code=422,
            detail=str(exc)
        )

    except errors.ForeignKeyViolation:
        raise HTTPException(
            status_code=404,
            detail="User or task not found"
        )

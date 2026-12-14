
from uuid import UUID

from fastapi import APIRouter, HTTPException

from database import pool


router = APIRouter(
    prefix="/projects",
    tags=["analytics"]
)


@router.get("/{project_id}/analytics")
def get_project_analytics(project_id: UUID):

    with pool.connection() as conn:

        # Check project exists
        project = conn.execute(
            """
            SELECT id, name
            FROM projects
            WHERE id = %s
            """,
            (project_id,),
        ).fetchone()

        if project is None:
            raise HTTPException(
                status_code=404,
                detail="Project not found"
            )

        # Calculate analytics
        row = conn.execute(
            """
            SELECT
                COUNT(*) AS total_tasks,

                COUNT(*) FILTER (
                    WHERE status = 'planned'
                ) AS planned,

                COUNT(*) FILTER (
                    WHERE status = 'in_box'
                ) AS in_box,

                COUNT(*) FILTER (
                    WHERE status = 'completed'
                ) AS completed,

                COALESCE(
                    SUM(estimated_minutes), 0
                ) AS total_estimated_minutes,

                COALESCE(
                    SUM(actual_minutes), 0
                ) AS total_actual_minutes

            FROM tasks
            WHERE project_id = %s
            """,
            (project_id,),
        ).fetchone()

    (
        total,
        planned,
        in_box,
        completed,
        estimated,
        actual,
    ) = row

    completion = (
        round((completed / total) * 100, 2)
        if total else 0.0
    )

    return {
        "project_id": str(project[0]),
        "project_name": project[1],

        "tasks_per_status": {
            "planned": planned,
            "in_box": in_box,
            "completed": completed,
        },

        "total_tasks": total,
        "total_estimated_minutes": estimated,
        "total_actual_minutes": actual,
        "completion_percentage": completion,
    }

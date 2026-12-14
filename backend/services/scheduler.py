
from datetime import datetime, timedelta
from typing import Literal, Sequence


def schedule_tasks(
    tasks: Sequence[dict],
    daily_capacity_minutes: int,
    start_time: datetime,
    algo: Literal["edf", "sjf"] = "edf",
) -> list[tuple[object, datetime, datetime]]:
    """
    Schedule tasks without overlapping.
    If daily capacity is reached, continue on the next day.
    """

    if daily_capacity_minutes <= 0:
        raise ValueError("Daily capacity must be positive")

    if algo not in ("edf", "sjf"):
        raise ValueError("Algorithm must be edf or sjf")

    # EDF: Earliest Due Date First
    if algo == "edf":
        ordered = sorted(
            tasks,
            key=lambda task: (
                task["due_date"],
                str(task["id"])
            )
        )

    # SJF: Shortest Job First
    else:
        ordered = sorted(
            tasks,
            key=lambda task: (
                task["estimated_minutes"],
                str(task["id"])
            )
        )

    result = []

    day_start = start_time
    cursor = start_time
    used_today = 0

    for task in ordered:

        duration = int(task["estimated_minutes"])

        if duration <= 0:
            raise ValueError(
                f"Task {task['id']} must have positive duration"
            )

        if duration > daily_capacity_minutes:
            raise ValueError(
                f"Task {task['id']} exceeds daily capacity"
            )

        # Move to the next day if capacity is exceeded
        if used_today + duration > daily_capacity_minutes:

            day_start = day_start + timedelta(days=1)

            cursor = day_start
            used_today = 0

        box_start = cursor

        box_end = box_start + timedelta(minutes=duration)

        result.append(
            (task["id"], box_start, box_end)
        )

        cursor = box_end

        used_today += duration

    return result


# Alias for compatibility
schedule = schedule_tasks

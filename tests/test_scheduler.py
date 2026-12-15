"""Unit tests for the pure scheduling engine (no database needed)."""

from datetime import datetime, timedelta, timezone

import pytest

from services.scheduler import schedule_tasks

START = datetime(2026, 12, 15, 9, 0, tzinfo=timezone.utc)


def _t(i, minutes, due_days):
    return {
        "id": f"00000000-0000-0000-0000-00000000000{i}",
        "estimated_minutes": minutes,
        "due_date": START + timedelta(days=due_days),
    }


def _ids(result):
    return [r[0][-1] for r in result]


def test_edf_orders_by_due_date():
    tasks = [_t(1, 30, 5), _t(2, 30, 1), _t(3, 30, 3)]
    result = schedule_tasks(tasks, 240, START, "edf")
    assert _ids(result) == ["2", "3", "1"]


def test_sjf_orders_by_duration():
    tasks = [_t(1, 90, 1), _t(2, 15, 9), _t(3, 45, 5)]
    result = schedule_tasks(tasks, 240, START, "sjf")
    assert _ids(result) == ["2", "3", "1"]


@pytest.mark.parametrize("algo", ["edf", "sjf"])
def test_boxes_never_overlap_and_match_duration(algo):
    tasks = [_t(i, m, i) for i, m in enumerate([30, 60, 45, 20, 90, 15], start=1)]
    result = schedule_tasks(tasks, 120, START, algo)
    result.sort(key=lambda r: r[1])
    for (_, _, prev_end), (_, next_start, _) in zip(result, result[1:]):
        assert next_start >= prev_end
    durations = {t["id"]: t["estimated_minutes"] for t in tasks}
    for tid, start, end in result:
        assert end - start == timedelta(minutes=durations[tid])


def test_overflow_moves_to_next_day():
    tasks = [_t(1, 100, 1), _t(2, 100, 2)]  # 200 min > capacity 120
    (_, s1, _), (_, s2, _) = schedule_tasks(tasks, 120, START, "edf")
    assert s1 == START
    assert s2 == START + timedelta(days=1)


def test_is_deterministic():
    tasks = [_t(1, 30, 1), _t(2, 30, 1), _t(3, 30, 1)]  # all ties
    assert schedule_tasks(tasks, 240, START, "edf") == schedule_tasks(
        list(reversed(tasks)), 240, START, "edf"
    )


def test_task_larger_than_capacity_is_rejected():
    with pytest.raises(ValueError):
        schedule_tasks([_t(1, 300, 1)], 240, START, "edf")


def test_invalid_algorithm_and_capacity():
    with pytest.raises(ValueError):
        schedule_tasks([_t(1, 30, 1)], 240, START, "fifo")
    with pytest.raises(ValueError):
        schedule_tasks([_t(1, 30, 1)], 0, START, "edf")


def test_empty_list():
    assert schedule_tasks([], 240, START, "edf") == []
"""Multiple simultaneous requests (needs the API + cluster running)."""

import uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime

from conftest import create_task, post_task, task_body


def run_parallel(fn, n):
    with ThreadPoolExecutor(max_workers=n) as ex:
        return list(ex.map(fn, range(n)))


def _failures(results, expected):
    return [(r.status_code, r.text) for r in results if r.status_code != expected]


def test_20_parallel_inserts_all_succeed(client, world):
    pid, uid = world["project"]["id"], world["user"]["id"]
    results = run_parallel(
        lambda i: post_task(client, task_body(pid, uid, title=f"parallel-{i}")), 20
    )
    assert not _failures(results, 201)
    assert len({r.json()["id"] for r in results}) == 20
    assert client.get(f"/projects/{pid}/analytics").json()["total_tasks"] == 20


def test_parallel_requests_with_same_key_create_one_task(client, world):
    pid, uid = world["project"]["id"], world["user"]["id"]
    body = task_body(pid, uid)
    key = uuid.uuid4().hex
    results = run_parallel(lambda i: post_task(client, body, key), 10)
    assert not _failures(results, 201)
    assert len({r.json()["id"] for r in results}) == 1
    assert client.get(f"/projects/{pid}/analytics").json()["total_tasks"] == 1


def _timeline_for_user(client, project_id, user_id):
    tasks = client.get(f"/projects/{project_id}/timeline").json()["tasks"]
    mine = [t for t in tasks if t["assignee_id"] == user_id]
    mine.sort(key=lambda t: datetime.fromisoformat(t["box_start"]))
    for a, b in zip(mine, mine[1:]):
        assert datetime.fromisoformat(b["box_start"]) >= datetime.fromisoformat(a["box_end"]), (
            f"overlap: {a} and {b}"
        )
    return mine


def test_parallel_auto_schedule_never_overlaps(client, world):
    pid, uid = world["project"]["id"], world["user"]["id"]
    for i in range(8):
        create_task(client, pid, uid, minutes=30 + 10 * i)

    results = run_parallel(
        lambda i: client.post(
            f"/users/{uid}/auto-schedule", params={"algo": "edf" if i % 2 == 0 else "sjf"}
        ),
        5,
    )
    assert not _failures(results, 200)
    assert len(_timeline_for_user(client, pid, uid)) == 8

    # new tasks + re-plan: old and new boxes must still not overlap
    for _ in range(3):
        create_task(client, pid, uid, minutes=45)
    assert client.post(f"/users/{uid}/auto-schedule").status_code == 200
    assert len(_timeline_for_user(client, pid, uid)) == 11


def test_parallel_patch_with_same_version_only_one_wins(client, world):
    task = create_task(client, world["project"]["id"], world["user"]["id"])
    results = run_parallel(
        lambda i: client.patch(
            f"/tasks/{task['id']}", json={"version": task["version"], "title": f"edit-{i}"}
        ),
        5,
    )
    assert sorted(r.status_code for r in results) == [200, 409, 409, 409, 409]
    assert client.get(f"/tasks/{task['id']}").json()["version"] == task["version"] + 1


def test_parallel_completion_counts_focus_minutes_once(client, world):
    task = create_task(client, world["project"]["id"], world["user"]["id"])

    def attach(i):
        return client.post(
            f"/tasks/{task['id']}/attachments",
            json={"file_name": "a.md", "file_url_or_path": "x", "actual_minutes": 25},
            headers={"Idempotency-Key": uuid.uuid4().hex},  # different keys = different requests
        )

    results = run_parallel(attach, 5)
    assert sorted(r.status_code for r in results) == [201, 409, 409, 409, 409]
    assert client.get(f"/users/{world['user']['id']}").json()["total_focus_minutes"] == 25
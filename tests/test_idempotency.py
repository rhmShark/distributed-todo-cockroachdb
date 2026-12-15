"""Idempotent sends (needs the API + cluster running)."""

import uuid

from conftest import create_task, post_task, task_body


def test_same_key_same_body_creates_one_task(client, world):
    body = task_body(world["project"]["id"], world["user"]["id"])
    key = uuid.uuid4().hex

    r1 = post_task(client, body, key)
    r2 = post_task(client, body, key)

    assert r1.status_code == 201 and r2.status_code == 201
    assert r1.json()["id"] == r2.json()["id"]

    analytics = client.get(f"/projects/{world['project']['id']}/analytics").json()
    assert analytics["total_tasks"] == 1


def test_same_key_different_body_is_rejected(client, world):
    key = uuid.uuid4().hex
    b1 = task_body(world["project"]["id"], world["user"]["id"], title="first")
    b2 = task_body(world["project"]["id"], world["user"]["id"], title="second")

    assert post_task(client, b1, key).status_code == 201
    assert post_task(client, b2, key).status_code == 409


def test_missing_idempotency_key_is_rejected(client, world):
    body = task_body(world["project"]["id"], world["user"]["id"])
    assert client.post("/tasks", json=body).status_code == 422


def _attach(client, task_id, key, minutes=40):
    return client.post(
        f"/tasks/{task_id}/attachments",
        json={
            "file_name": "notes.md",
            "file_url_or_path": "https://example.com/notes.md",
            "finding_note": "done",
            "actual_minutes": minutes,
        },
        headers={"Idempotency-Key": key},
    )


def test_attachment_retry_does_not_double_count_focus_minutes(client, world):
    task = create_task(client, world["project"]["id"], world["user"]["id"])
    key = uuid.uuid4().hex

    r1 = _attach(client, task["id"], key, 40)
    r2 = _attach(client, task["id"], key, 40)  # client retry
    assert r1.status_code == 201 and r2.status_code == 201
    assert r1.json()["id"] == r2.json()["id"]

    user = client.get(f"/users/{world['user']['id']}").json()
    assert user["total_focus_minutes"] == 40  # counted once

    analytics = client.get(f"/projects/{world['project']['id']}/analytics").json()
    assert analytics["deliverables_count"] == 1


def test_completed_task_cannot_be_completed_again(client, world):
    task = create_task(client, world["project"]["id"], world["user"]["id"])
    assert _attach(client, task["id"], uuid.uuid4().hex).status_code == 201
    assert _attach(client, task["id"], uuid.uuid4().hex).status_code == 409


def test_attachment_key_reused_on_another_task_is_rejected(client, world):
    t1 = create_task(client, world["project"]["id"], world["user"]["id"])
    t2 = create_task(client, world["project"]["id"], world["user"]["id"])
    key = uuid.uuid4().hex
    assert _attach(client, t1["id"], key).status_code == 201
    assert _attach(client, t2["id"], key).status_code == 409


def test_patch_cannot_complete_a_task(client, world):
    task = create_task(client, world["project"]["id"], world["user"]["id"])
    r = client.patch(
        f"/tasks/{task['id']}",
        json={"version": task["version"], "title": "renamed", "status": "completed"},
    )
    assert r.status_code == 200
    assert r.json()["status"] == "planned"  # status is not editable through PATCH
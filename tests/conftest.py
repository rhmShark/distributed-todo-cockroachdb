"""Shared fixtures and helpers.

Unit tests (test_scheduler.py, test_retry.py) need nothing running.
Integration tests need the cluster + API running:
    docker compose -f infrastructure/docker-compose.yml up -d
    (load schema.sql / seed.sql)  and  cd backend && uvicorn main:app --port 8000
Set API_URL if the API is not on http://127.0.0.1:8000.
"""

import os
import sys
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

import httpx
import pytest

# make `services.*` importable (the backend uses top-level imports)
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "backend"))

BASE_URL = os.getenv("API_URL", "http://127.0.0.1:8000")


@pytest.fixture(scope="session")
def client():
    with httpx.Client(base_url=BASE_URL, timeout=60) as c:
        try:
            c.get("/health").raise_for_status()
        except Exception as exc:  # noqa: BLE001
            pytest.skip(f"API not reachable at {BASE_URL}: {exc}")
        yield c


def new_user(client, capacity=240):
    r = client.post(
        "/users",
        json={"username": f"u-{uuid.uuid4().hex[:12]}", "daily_capacity_minutes": capacity},
    )
    assert r.status_code == 201, r.text
    return r.json()


def new_project(client):
    deadline = (datetime.now(timezone.utc) + timedelta(days=7)).isoformat()
    r = client.post("/projects", json={"name": f"p-{uuid.uuid4().hex[:8]}", "deadline": deadline})
    assert r.status_code == 201, r.text
    return r.json()


def task_body(project_id, user_id, minutes=30, days=3, title=None):
    return {
        "project_id": project_id,
        "assignee_id": user_id,
        "title": title or f"task-{uuid.uuid4().hex[:6]}",
        "estimated_minutes": minutes,
        "priority": 2,
        "due_date": (datetime.now(timezone.utc) + timedelta(days=days)).isoformat(),
    }


def post_task(client, body, key=None):
    return client.post("/tasks", json=body, headers={"Idempotency-Key": key or uuid.uuid4().hex})


def create_task(client, project_id, user_id, **kwargs):
    r = post_task(client, task_body(project_id, user_id, **kwargs))
    assert r.status_code == 201, r.text
    return r.json()


@pytest.fixture()
def world(client):
    """A fresh user + project so tests never see each other's data."""
    return {"user": new_user(client), "project": new_project(client)}
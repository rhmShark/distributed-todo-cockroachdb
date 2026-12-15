"""Kill a node while requests are flowing (needs Docker + API + cluster).

Run:   $env:RUN_FAILOVER="1"; pytest tests/test_failover.py -s     (PowerShell)
       RUN_FAILOVER=1 pytest tests/test_failover.py -s              (bash)
"""

import os
import subprocess
import threading
import time
import uuid

import httpx
import pytest

from conftest import BASE_URL, new_project, new_user, task_body

pytestmark = pytest.mark.skipif(
    os.getenv("RUN_FAILOVER") != "1", reason="set RUN_FAILOVER=1 to run (it kills a node)"
)

NODE = os.getenv("FAILOVER_NODE", "node2")


def docker(*args):
    subprocess.run(["docker", *args], check=True, capture_output=True)


def rate(samples):
    return sum(ok for _, ok in samples) / len(samples) if samples else 1.0


def test_requests_keep_succeeding_when_a_node_is_killed(client):
    user, project = new_user(client), new_project(client)
    stop = threading.Event()
    samples, lock = [], threading.Lock()

    def worker():
        with httpx.Client(base_url=BASE_URL, timeout=30) as c:
            while not stop.is_set():
                body = task_body(project["id"], user["id"])
                try:
                    r = c.post("/tasks", json=body, headers={"Idempotency-Key": uuid.uuid4().hex})
                    ok = r.status_code == 201
                except httpx.HTTPError:
                    ok = False
                with lock:
                    samples.append((time.time(), ok))

    threads = [threading.Thread(target=worker) for _ in range(4)]
    for t in threads:
        t.start()

    try:
        time.sleep(5)
        t_kill = time.time()
        docker("kill", NODE)          # abrupt crash, not a graceful stop
        time.sleep(15)
    finally:
        docker("start", NODE)
        t_start = time.time()
    time.sleep(15)
    stop.set()
    for t in threads:
        t.join()

    before = [s for s in samples if s[0] < t_kill]
    during = [s for s in samples if t_kill <= s[0] < t_start]
    after = [s for s in samples if s[0] >= t_start + 5]
    print(
        f"\nbefore: {len(before)} req, {rate(before):.1%} ok | "
        f"during outage: {len(during)} req, {rate(during):.1%} ok | "
        f"after restart: {len(after)} req, {rate(after):.1%} ok"
    )

    assert rate(before) == 1.0
    assert rate(during) >= 0.9, "requests should keep succeeding while 1 of 3 nodes is down"
    assert rate(after) >= 0.99
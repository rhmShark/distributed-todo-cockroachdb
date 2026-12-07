# Distributed Auto-Scheduling & Time-Boxed Productivity API

![CockroachDB](https://img.shields.io/badge/CockroachDB-v23.1-6933FF?style=for-the-badge&logo=cockroachlabs&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-Python_3.12-009688?style=for-the-badge&logo=fastapi&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-Compose-2496ED?style=for-the-badge&logo=docker&logoColor=white)
![HAProxy](https://img.shields.io/badge/HAProxy-Load_Balancer-000000?style=for-the-badge)

A fault-tolerant, distributed collaborative task-management REST API built on a **3-node CockroachDB (v23.1) cluster**, **FastAPI (`psycopg3`)**, and **HAProxy**.

Unlike traditional to-do apps that leave users overwhelmed by unscheduled lists, this system combats decision fatigue by combining **Automated Time-Boxing**, **Classical Scheduling Algorithms (EDF & SJF)**, and **Evidence-Based Task Deliverables (Findings Attachments)**—all backed by strongly consistent distributed transactions.

---

## Core Features

* **Automated Time-Box Scheduling Engine:** Automatically allocates non-overlapping focus blocks (`box_start`, `box_end`) within a user's daily capacity using selectable scheduling policies:
  * **Earliest Deadline First (`EDF`):** Prioritizes tasks with the nearest `due_date` to prevent project bottlenecks.
  * **Shortest Job First (`SJF`):** Prioritizes quick-win tasks (`estimated_minutes`) to build momentum and reduce cognitive overload.
* **Shared Project Timelines:** Team members share project milestones with strict database-level constraints preventing overlapping time-boxes and lost updates.
* **Deliverables & Findings Attachments:** Tasks require tangible proof of completion (`task_attachments`) linking artifacts, PRs, or research notes (`finding_note`) alongside actual focus time tracking.
* **Fault-Tolerant Distributed Architecture:** Survives single-node failures seamlessly via Raft consensus (quorum 2 of 3) and HAProxy active health checks (`/health?ready=1`).

---

## System Architecture

```text
Clients (Postman / Locust / Pytest)
        │
        ▼
FastAPI Backend (Python + psycopg3 Pool + Retry on 40001 + Idempotency)
        │
        ▼
HAProxy (:26260 ──► TCP Load Balancing + /health?ready=1)
        │
        ├──► CockroachDB node1 (:26257 | Admin UI :8080)
        ├──► CockroachDB node2 (:26258 | Admin UI :8081)
        └──► CockroachDB node3 (:26259 | Admin UI :8082)
```

---

## Engineering Decisions & Distributed Design

| Design Choice | Technical Rationale |
| :--- | :--- |
| **UUIDv4 Primary Keys (`gen_random_uuid()`)** | Eliminates sequential write hotspots and distributes Raft range leases evenly across all 3 CockroachDB nodes. |
| **Atomic Idempotency (`SHA-256` + `JSONB`)** | Validates `Idempotency-Key` headers and caches responses inside the same ACID database transaction to prevent duplicate task creation on client retries. |
| **Optimistic Concurrency (`version` column)** | Protects shared tasks against lost updates during concurrent edits by enforcing atomic version increments. |
| **Client-Side Retry on `40001`** | Automatically catches CockroachDB `SerializationFailure` errors during concurrent auto-scheduling runs and retries with exponential backoff. |
| **Decoupled Idempotency Ledger** | Keeps `idempotency_keys` free of foreign-key locks to support cross-endpoint deduplication with minimal write contention. |

---

## Repository Structure

```text
distributed-todo-cockroachdb/
├── database/
│   ├── schema.sql              # Distributed relational schema (UUIDs, CHECK constraints)
│   └── seed.sql                # Sample team workspace, projects, time-boxed tasks & findings
├── infrastructure/
│   ├── docker-compose.yml      # 3-node CockroachDB v23.1 cluster, auto-init & HAProxy
│   ├── haproxy.cfg             # Round-robin TCP routing & node readiness health checks
│   └── scripts/                # Failover simulation scripts (stop-node / start-node)
├── backend/
│   ├── Dockerfile              # Containerized FastAPI runtime
│   ├── requirements.txt        # FastAPI, Uvicorn, psycopg3 & connection pool dependencies
│   ├── main.py                 # FastAPI application entrypoint
│   ├── database.py             # psycopg_pool connection manager via HAProxy
│   ├── routes/                 # REST endpoints (users, projects, tasks, scheduling, analytics)
│   └── services/
│       ├── idempotency.py      # Transactional request hashing & deduplication logic
│       ├── scheduler.py        # EDF & SJF auto-scheduling engine
│       └── retry.py            # Exponential backoff handler for SQLSTATE 40001
├── tests/                      # Pytest suites (concurrency, serialization retry, failover)
├── load_testing/               # Locust load-testing scenarios across cluster nodes
└── docs/
    ├── ERD.png                 # Entity-Relationship Diagram
    ├── ARCHITECTURE_AND_DESIGN.md
    └── report.pdf              # Comprehensive technical & experimental report
```

---

## Quick Start Guide

### 1. Clone & Configure Environment
```bash
git clone https://github.com/rhmShark/distributed-todo-cockroachdb.git
cd distributed-todo-cockroachdb
cp .env.example .env
```

### 2. Spin Up the 3-Node Cluster & HAProxy
```bash
docker compose -f infrastructure/docker-compose.yml up -d
```
* **CockroachDB Admin UIs:** `http://localhost:8080` (node1), `http://localhost:8081` (node2), `http://localhost:8082` (node3)
* **HAProxy Stats Dashboard:** `http://localhost:8404/stats`

### 3. Initialize Schema & Seed Data
```bash
docker exec -i node1 ./cockroach sql --insecure < database/schema.sql
docker exec -i node1 ./cockroach sql --insecure < database/seed.sql
```

### 4. Verify Data Distribution Across Nodes
```bash
docker exec -it node1 ./cockroach sql --insecure -e "SHOW RANGES FROM TABLE tasks;"
```

### 5. Run the FastAPI Backend
```bash
pip install -r backend/requirements.txt
uvicorn backend.main:app --reload --port 8000
```
Explore interactive API documentation at **`http://localhost:8000/docs`**.

---

## Team & Git Workflow

All features are developed on dedicated branches and merged into `main` via reviewed Pull Requests:

* **`feature/database-schema` (Member 1):** Distributed Schema Design, ERD, Seed Data, Atomic Idempotency Service, Repository Management & Report Assembly.
* **`feature/infrastructure` (Member 2):** 3-Node CockroachDB Cluster, Docker Compose, HAProxy Load Balancing & Node Failover Scripts.
* **`feature/backend-api` (Member 3):** FastAPI REST Endpoints, `psycopg3` Connection Pooling & Auto-Scheduling Transaction Logic.
* **`feature/reliability-testing` (Member 4):** `40001` Retry Handler, Concurrency/Failover Pytest Suites & Locust Load Testing.

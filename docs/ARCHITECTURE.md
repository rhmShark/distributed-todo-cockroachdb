# Database Schema & API Design Specification

## 1. Relational Schema Rationale

The database schema consists of four domain tables (`users`, `projects`, `tasks`, `task_attachments`) and one infrastructure ledger (`idempotency_keys`):

1. **`users`**: Stores team members along with `daily_capacity_minutes` (upper bound for daily auto-scheduling) and `total_focus_minutes` (updated atomically upon task completion).
2. **`projects`**: Represents shared team workspaces with strict `deadline` timestamps.
3. **`tasks`**: The core scheduling entity. Combines scheduling inputs (`priority`, `estimated_minutes`, `due_date`) with computed time-box boundaries (`box_start`, `box_end`) enforced by `CHECK (box_end IS NULL OR box_end > box_start)`. Includes a `version` counter for optimistic concurrency control.
4. **`task_attachments`**: Stores verifiable deliverables (`file_name`, `file_url_or_path`, `finding_note`) attached to completed tasks.
5. **`idempotency_keys`**: A decoupled lookup table storing `key`, SHA-256 `request_hash`, and `JSONB` `response_body` to guarantee at-most-once execution for mutating endpoints.

---

## 2. REST API Endpoints Contract

| Method | Endpoint | Description | Transactional Guarantees |
| :--- | :--- | :--- | :--- |
| `POST` | `/users` | Register a user with daily focus capacity | Unique username constraint |
| `POST` | `/projects` | Create a shared project with deadline | UUID generation across nodes |
| `POST` | `/tasks` | Create a task (requires `Idempotency-Key` header) | Atomic idempotency check + insert |
| `POST` | `/users/{id}/auto-schedule` | Run `EDF` or `SJF` scheduling algorithm (`?algo=edf\|sjf`) | Single ACID transaction updating all user time-boxes; retries on `40001` |
| `GET` | `/projects/{id}/timeline` | Retrieve chronological project schedule | Ordered by `box_start ASC` |
| `POST` | `/tasks/{id}/attachments` | Attach deliverable/finding & mark task completed | Atomic insert + task status update + user `total_focus_minutes` increment |
| `GET` | `/projects/{id}/analytics` | View planned vs. actual focus efficiency metrics | Aggregated progress & deliverable counts |

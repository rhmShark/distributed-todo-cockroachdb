# Backend (FastAPI + psycopg3)

REST API for the Time-Boxed Productivity system, running on a 3-node CockroachDB cluster through HAProxy.

## Setup
1. Start the cluster and load `database/schema.sql` + `seed.sql` (see main README).
2. In the project root create `.env` (copy `.env.example`):
   ```
   DATABASE_URL=postgresql://root@localhost:26260/defaultdb?sslmode=disable
   ```
3. From the `backend` folder:
   ```
   py -3.11 -m venv .venv
   .\.venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   ```

## Run (from the `backend` folder)
```
uvicorn main:app --reload
```
Swagger docs: http://127.0.0.1:8000/docs

## Endpoints
| Method | Path | Description |
|---|---|---|
| GET | `/health` | DB health check |
| POST | `/users` | Create user |
| GET | `/users/{id}` | View user |
| POST | `/projects` | Create project |
| GET | `/projects/{id}/timeline` | Time-boxed tasks of a project |
| POST | `/tasks` | Create task (optional `Idempotency-Key` header) |
| GET | `/tasks/{id}` | View task |
| PATCH | `/tasks/{id}` | Update task (requires current `version`) |

## Notes
- Task creation: idempotency check, insert and key save run in ONE transaction.
- Same `Idempotency-Key` + same body returns the saved result; same key + different body returns `409`.
- PATCH uses optimistic concurrency: a wrong `version` returns `409`.
- Writes are wrapped in `run_with_retry` (retries on error 40001).
- Errors: `404` not found, `409` conflict, `422` invalid input.
- The connection pool checks each connection before use, so it survives HAProxy closing idle connections.
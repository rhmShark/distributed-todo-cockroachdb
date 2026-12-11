from contextlib import asynccontextmanager

from fastapi import FastAPI

from database import open_pool, close_pool, pool
from routes import users, projects, tasks, scheduling, attachments, analytics


@asynccontextmanager
async def lifespan(app: FastAPI):
    open_pool()
    yield
    close_pool()


app = FastAPI(title="Time-Boxed Productivity API", lifespan=lifespan)

for module in (users, projects, tasks, scheduling, attachments, analytics):
    app.include_router(module.router)


@app.get("/health")
def health():
    with pool.connection() as conn:
        conn.execute("SELECT 1")
    return {"status": "ok"}
"""FlowDesk REST API. PostgreSQL is reachable by its Compose service name."""

import os
from contextlib import asynccontextmanager
from datetime import date
from typing import Annotated, Literal

import psycopg
from fastapi import FastAPI, HTTPException, Path, Query, Response
from fastapi.responses import JSONResponse
from psycopg.rows import dict_row
from pydantic import BaseModel, ConfigDict, Field, field_validator


def connect():
    return psycopg.connect(
        host=os.environ.get("DB_HOST", "db"),
        port=5432,
        dbname=os.environ["DB_NAME"],
        user=os.environ["DB_USER"],
        password=os.environ["DB_PASSWORD"],
        connect_timeout=5,
        row_factory=dict_row,
    )


@asynccontextmanager
async def lifespan(app):
    with connect() as db:
        db.execute("""CREATE TABLE IF NOT EXISTS tasks(
          id BIGSERIAL PRIMARY KEY,title VARCHAR(120) NOT NULL,description TEXT NOT NULL DEFAULT '',
          status VARCHAR(12) NOT NULL DEFAULT 'todo' CHECK(status IN ('todo','doing','done')),
          priority VARCHAR(8) NOT NULL DEFAULT 'medium' CHECK(priority IN ('low','medium','high')),
          due_date DATE,version INTEGER NOT NULL DEFAULT 1,
          created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW())""")
    yield


# Nginx removes the public /api prefix before forwarding requests.
app = FastAPI(title="FlowDesk API", version="1.0.0", lifespan=lifespan, root_path="/api")


class TaskInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    title: str = Field(min_length=1, max_length=120)
    description: str = Field(default="", max_length=2000)
    status: Literal["todo", "doing", "done"] = "todo"
    priority: Literal["low", "medium", "high"] = "medium"
    due_date: date | None = None

    @field_validator("title")
    @classmethod
    def trim_title(cls, value):
        value = value.strip()
        if not value:
            raise ValueError("Enter a task title.")
        return value


class TaskUpdate(TaskInput):
    version: int = Field(ge=1)


@app.exception_handler(psycopg.OperationalError)
async def database_error(request, exc):
    return JSONResponse(
        status_code=503, content={"detail": "Database temporarily unavailable. Please try again."}
    )


@app.get("/health")
def health():
    with connect() as db:
        db.execute("SELECT 1")
    return {"status": "ok", "database": "connected"}


@app.get("/tasks")
def list_tasks(
    q: str = Query(default="", max_length=120),
    status: Literal["all", "todo", "doing", "done"] = "all",
):
    with connect() as db:
        # Parameters keep user text out of SQL syntax; cap the browser result set.
        rows = db.execute(
            """SELECT * FROM tasks WHERE (title ILIKE %s OR description ILIKE %s)
         AND (%s='all' OR status=%s) ORDER BY created_at DESC,id DESC LIMIT 500""",
            ("%" + q + "%", "%" + q + "%", status, status),
        ).fetchall()
        counts = db.execute(
            "SELECT status,COUNT(*)::integer AS count FROM tasks GROUP BY status"
        ).fetchall()
    return {"tasks": rows, "counts": {r["status"]: r["count"] for r in counts}, "limit": 500}


@app.post("/tasks", status_code=201)
def add_task(data: TaskInput):
    with connect() as db:
        return db.execute(
            """INSERT INTO tasks(title,description,status,priority,due_date)
          VALUES(%s,%s,%s,%s,%s) RETURNING *""",
            (data.title, data.description, data.status, data.priority, data.due_date),
        ).fetchone()


@app.put("/tasks/{task_id}")
def update_task(task_id: Annotated[int, Path(ge=1, le=9223372036854775807)], data: TaskUpdate):
    with connect() as db:
        row = db.execute(
            """UPDATE tasks SET title=%s,description=%s,status=%s,priority=%s,
        due_date=%s,version=version+1,updated_at=NOW() WHERE id=%s AND version=%s RETURNING *""",
            (
                data.title,
                data.description,
                data.status,
                data.priority,
                data.due_date,
                task_id,
                data.version,
            ),
        ).fetchone()
        if not row:
            exists = db.execute("SELECT id FROM tasks WHERE id=%s", (task_id,)).fetchone()
            raise HTTPException(
                409 if exists else 404,
                "Task changed elsewhere. Refresh and try again." if exists else "Task not found.",
            )
        return row


@app.delete("/tasks/{task_id}", status_code=204)
def delete_task(
    task_id: Annotated[int, Path(ge=1, le=9223372036854775807)], version: int = Query(ge=1)
):
    with connect() as db:
        row = db.execute(
            "DELETE FROM tasks WHERE id=%s AND version=%s RETURNING id", (task_id, version)
        ).fetchone()
        if not row:
            exists = db.execute("SELECT id FROM tasks WHERE id=%s", (task_id,)).fetchone()
            raise HTTPException(
                409 if exists else 404,
                "Task changed elsewhere. Refresh before deleting." if exists else "Task not found.",
            )
    return Response(status_code=204)

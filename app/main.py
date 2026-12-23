import sqlite3
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, Request
from fastapi.responses import JSONResponse

from app.database import get_db, init_db
from app.schemas import Task, TaskCreate, TaskUpdate


class TaskNotFoundError(Exception):
    def __init__(self, task_id: int):
        self.task_id = task_id


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(title="Task Management API", lifespan=lifespan)


@app.exception_handler(TaskNotFoundError)
def task_not_found_handler(request: Request, exc: TaskNotFoundError):
    return JSONResponse(
        status_code=404,
        content={"message": f"Task with ID {exc.task_id} does not exist"},
    )


def get_task_or_404(db: sqlite3.Connection, task_id: int) -> dict:
    row = db.execute("SELECT * FROM tasks WHERE id = ?", (task_id,)).fetchone()
    if row is None:
        raise TaskNotFoundError(task_id)
    return dict(row)


@app.post("/tasks", response_model=Task, status_code=201)
def create_task(task: TaskCreate, db: sqlite3.Connection = Depends(get_db)):
    cursor = db.execute(
        "INSERT INTO tasks (title, description, status) VALUES (?, ?, ?)",
        (task.title, task.description, task.status.value),
    )
    db.commit()
    return get_task_or_404(db, cursor.lastrowid)


@app.get("/tasks", response_model=list[Task])
def list_tasks(db: sqlite3.Connection = Depends(get_db)):
    rows = db.execute("SELECT * FROM tasks ORDER BY id").fetchall()
    return [dict(row) for row in rows]


@app.get("/tasks/{task_id}", response_model=Task)
def get_task(task_id: int, db: sqlite3.Connection = Depends(get_db)):
    return get_task_or_404(db, task_id)


@app.patch("/tasks/{task_id}", response_model=Task)
def update_task(
    task_id: int, update: TaskUpdate, db: sqlite3.Connection = Depends(get_db)
):
    get_task_or_404(db, task_id)
    fields = update.model_dump(exclude_none=True)
    if fields:
        if "status" in fields:
            fields["status"] = fields["status"].value
        assignments = ", ".join(f"{name} = ?" for name in fields)
        db.execute(
            f"UPDATE tasks SET {assignments} WHERE id = ?",
            (*fields.values(), task_id),
        )
        db.commit()
    return get_task_or_404(db, task_id)


@app.delete("/tasks/{task_id}")
def delete_task(task_id: int, db: sqlite3.Connection = Depends(get_db)):
    get_task_or_404(db, task_id)
    db.execute("DELETE FROM tasks WHERE id = ?", (task_id,))
    db.commit()
    return {"message": f"Task with ID {task_id} deleted"}

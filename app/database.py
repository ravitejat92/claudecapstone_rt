import os
import sqlite3

CREATE_TABLE = """
CREATE TABLE IF NOT EXISTS tasks (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    title       TEXT NOT NULL,
    description TEXT NOT NULL,
    status      TEXT NOT NULL DEFAULT 'todo'
                CHECK (status IN ('todo', 'in_progress', 'done'))
)
"""


def get_db_path() -> str:
    return os.environ.get("TASKS_DB_PATH", "tasks.db")


def init_db() -> None:
    connection = sqlite3.connect(get_db_path())
    try:
        connection.execute(CREATE_TABLE)
        connection.commit()
    finally:
        connection.close()


def get_db():
    connection = sqlite3.connect(get_db_path(), check_same_thread=False)
    connection.row_factory = sqlite3.Row
    try:
        yield connection
    finally:
        connection.close()

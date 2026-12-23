# Architecture Document: Task Management REST API

- JIRA Story: SCRUM-5
- Input: docs/plans/SCRUM-5/requirements.md (approved by the user)
- Status: REVIEWED, updated per docs/plans/SCRUM-5/design-review.md (404 body uses `message`; DB path resolved at call time)

## 1. Architecture Overview

A single-process FastAPI application that stores tasks in a local SQLite file. There is no service layer, repository layer, ORM, or background component. The app is small enough (5 endpoints, 1 table) that route handlers call SQLite directly through a thin database module.

Choices and their justification:

| Concern | Decision | Reason |
|---------|----------|--------|
| Web framework | FastAPI, run with uvicorn | NFR-001 |
| Persistence | Python standard-library `sqlite3`, raw SQL | NFR-002, NFR-004. No ORM or extra dependency. |
| Validation | Pydantic models (bundled with FastAPI) | FR-007 yields 422 automatically from the schema |
| Error handling | Small `TaskNotFoundError` exception plus one exception handler for the 404 | FR-008. Only FR-007 and FR-008 are in scope (A-03). |
| Tests | Pytest with FastAPI `TestClient` | Happy path, no running server needed |

Runtime dependencies: `fastapi`, `uvicorn`. Test dependencies: `pytest`, `httpx` (required by `TestClient`).

## 2. Architecture Diagram

```mermaid
flowchart LR
    Client["Client (curl / browser / TestClient)"]

    subgraph App["FastAPI application (single process)"]
        direction TB
        Routes["main.py: route handlers (/tasks)"]
        Schemas["schemas.py: Pydantic models and status validation"]
        DB["database.py: connection, init_db, get_db"]
    end

    File[("SQLite file: tasks.db")]

    Client -- "HTTP / JSON" --> Routes
    Routes -- "validates request, shapes response" --> Schemas
    Routes -- "Depends(get_db)" --> DB
    DB -- "sqlite3" --> File
```

## 3. Project / File Structure

```
ClaudeProject/
  app/
    __init__.py
    main.py          # FastAPI app, startup init, the 5 route handlers
    schemas.py       # TaskStatus enum, TaskCreate, TaskUpdate, Task
    database.py      # DB path, get_db dependency, init_db
  tests/
    conftest.py      # temp-DB fixture and TestClient
    test_tasks.py    # happy-path tests, one or more per AC
  requirements.txt   # fastapi, uvicorn, pytest, httpx
  tasks.db           # created at runtime, git-ignored
```

## 4. Components and Responsibilities

| Component | Responsibility |
|-----------|----------------|
| `app/main.py` | Creates the `FastAPI` app. Calls `init_db()` on startup. Defines the five `/tasks` handlers, runs SQL through the injected connection, raises the 404, and returns the response shapes from the requirements. |
| `app/schemas.py` | Defines `TaskStatus` (`todo`, `in_progress`, `done`) and the Pydantic models for request and response bodies. This is the only place FR-007 is enforced. |
| `app/database.py` | Resolves the DB file path at call time, not import time (default `tasks.db`, overridable by env var `TASKS_DB_PATH`). Provides `init_db()` to create the table, and `get_db()`, a FastAPI dependency that opens a connection per request, sets `row_factory = sqlite3.Row`, yields it, and closes it. |
| `tests/` | Runs the API in-process against a throwaway SQLite file. |

A small private helper in `main.py`, `get_task_or_404(db, id)`, loads a row or raises `TaskNotFoundError(id)`. GET by id, PATCH and DELETE share it. One exception handler registered in `main.py` turns `TaskNotFoundError` into the 404 response `{"message": "Task with ID {id} does not exist"}`, so the text is defined once.

## 5. Data Model

One table, `tasks`.

```sql
CREATE TABLE IF NOT EXISTS tasks (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    title       TEXT NOT NULL,
    description TEXT NOT NULL,
    status      TEXT NOT NULL DEFAULT 'todo'
                CHECK (status IN ('todo', 'in_progress', 'done'))
);
```

| Column | Type | Notes |
|--------|------|-------|
| id | INTEGER PK AUTOINCREMENT | FR-006. `AUTOINCREMENT` guarantees ids are never reused, even after a delete, so two sequential creates always give n and n+1. Immutable: no code path updates it. |
| title | TEXT NOT NULL | Provided by user |
| description | TEXT NOT NULL | Provided by user |
| status | TEXT NOT NULL, default `todo` | FR-007. The CHECK constraint is a second safety net. Pydantic is the primary enforcement. |

### Pydantic models (`schemas.py`)

| Model | Fields | Used for |
|-------|--------|----------|
| `TaskStatus` | `str` Enum: `todo`, `in_progress`, `done` | Status validation (FR-007) |
| `TaskCreate` | `title: str`, `description: str`, `status: TaskStatus = todo` | POST body |
| `TaskUpdate` | `title: str \| None`, `description: str \| None`, `status: TaskStatus \| None`, all default `None` | PATCH body (any subset, A-05). `id` is not a field, so it cannot be changed. Unknown fields are ignored. |
| `Task` | `id: int`, `title: str`, `description: str`, `status: TaskStatus` | Response model |

## 6. REST API

Base path: `/tasks`. All bodies are JSON (NFR-003).

| Method | Path | Request body | Success | Response body | Errors |
|--------|------|--------------|---------|---------------|--------|
| POST | /tasks | `{"title", "description", "status"?}` | 201 Created | Task object | 422 invalid status |
| GET | /tasks | none | 200 OK | JSON array of Task objects (empty array if none) | none |
| GET | /tasks/{id} | none | 200 OK | Task object | 404 unknown id |
| PATCH | /tasks/{id} | any subset of `title`, `description`, `status` | 200 OK | Updated Task object | 404 unknown id, 422 invalid status |
| DELETE | /tasks/{id} | none | 200 OK | `{"message": "Task with ID {id} deleted"}` | 404 unknown id |

Task object:

```json
{"id": 1, "title": "Buy milk", "description": "2 litres", "status": "todo"}
```

Handler behaviour:

- **POST**: `INSERT` with title, description and status (default `todo`). Read the new row by `cursor.lastrowid` and return it with 201.
- **GET /tasks**: `SELECT * FROM tasks ORDER BY id`. Return all rows.
- **GET /tasks/{id}**: `get_task_or_404`, then return the row.
- **PATCH /tasks/{id}**: `get_task_or_404`. Build the update from the supplied fields only (`model_dump(exclude_none=True)`). If at least one field is supplied, run a single `UPDATE ... SET <fields> WHERE id = ?`. Commit, re-read the row and return it. An empty body returns the task unchanged.
- **DELETE /tasks/{id}**: `get_task_or_404`, then `DELETE FROM tasks WHERE id = ?`, commit, and return the confirmation message.

Column names in the dynamic `UPDATE` come only from the fixed `TaskUpdate` field names. Values are always passed as `?` parameters.

## 7. Error Handling (FR-007 and FR-008 only)

| Requirement | Trigger | Mechanism | Response |
|-------------|---------|-----------|----------|
| FR-007 / AC-003 | `status` on POST or PATCH is not `todo`, `in_progress` or `done` | `TaskStatus` enum in the Pydantic request models. FastAPI rejects the request before the handler runs. No custom code. | 422 Unprocessable Entity (FastAPI default validation body) |
| FR-008 / AC-004 | GET, PATCH or DELETE with an id that has no row | `get_task_or_404` raises `TaskNotFoundError(id)`. A handler registered with `@app.exception_handler(TaskNotFoundError)` returns `JSONResponse(status_code=404, content={"message": f"Task with ID {id} does not exist"})`. | 404, body exactly `{"message": "Task with ID {id} does not exist"}` |

Decisions made at design review (see design-review.md):

1. **404 body key.** The 404 body is `{"message": "Task with ID {id} does not exist"}`, matching FR-008 and the DELETE success body key. FastAPI's `{"detail": ...}` is not used for this error. The 422 validation body stays FastAPI's default.
2. **Order of checks on PATCH.** Body validation runs before the handler, so PATCH with an invalid status on an unknown id returns 422, not 404. Accepted, no extra code.
3. **Null values in PATCH.** A field sent as `null` is treated as not supplied (`model_dump(exclude_none=True)`). Accepted, because `title`, `description` and `status` are NOT NULL and cannot be cleared.

Nothing else is handled. Missing title or description (FastAPI's default 422 for a missing required field) and other error cases are out of scope (A-03).

## 8. Data Flow

Example: `PATCH /tasks/3` with `{"status": "done"}`.

```mermaid
sequenceDiagram
    participant C as Client
    participant F as FastAPI (main.py)
    participant S as schemas.py
    participant D as database.py
    participant DB as SQLite (tasks.db)

    C->>F: PATCH /tasks/3 {"status":"done"}
    F->>S: Validate body as TaskUpdate
    alt invalid status (FR-007)
        S-->>C: 422 Unprocessable Entity
    end
    F->>D: Depends(get_db) opens connection
    F->>DB: SELECT * FROM tasks WHERE id = 3
    alt no row (FR-008)
        F-->>C: 404 {"message": "Task with ID 3 does not exist"}
    end
    F->>DB: UPDATE tasks SET status = ? WHERE id = ?
    F->>DB: SELECT * FROM tasks WHERE id = 3
    F-->>C: 200 OK, updated task JSON
    D->>D: close connection (dependency teardown)
```

Other endpoints follow the same shape: validate (POST only), open connection, run one or two SQL statements, commit if it writes, return the response, close the connection.

## 9. SQLite Access Approach

- Standard-library `sqlite3`, no ORM.
- One connection per request through the `get_db` dependency, closed after the response. Use `check_same_thread=False` so the connection works with FastAPI's thread-pool execution of sync handlers.
- Sync (`def`) route handlers. SQLite calls are blocking and quick, and FastAPI runs sync handlers in a thread pool, so `async` adds nothing.
- All SQL uses `?` placeholders.
- `init_db()` runs `CREATE TABLE IF NOT EXISTS` at app startup (lifespan handler).
- Commit explicitly after INSERT, UPDATE and DELETE.

## 10. Testability

- The `conftest.py` fixture uses `monkeypatch.setenv("TASKS_DB_PATH", <tmp_path file>)` before creating the `TestClient` as a context manager (`with TestClient(app)`), so the startup `init_db()` creates the table in the temporary file and no test touches the real `tasks.db`. Each test gets an isolated, empty database. (`get_db` remains a dependency and may alternatively be swapped with `app.dependency_overrides`, but the env var approach is the one to use.) (A file is used rather than `:memory:` because each new connection to `:memory:` is a separate empty database.)
- `TestClient` calls the app in-process, so no server or network is needed (NFR-004).
- Tests are happy-path only and map to the acceptance criteria:

| Test | Covers |
|------|--------|
| Create task returns 201 and task object with `status` `todo` by default | POST, A-04 |
| Two sequential creates return ids n and n+1 | AC-002 / FR-006 |
| List returns 200 and an array of the created tasks | GET /tasks |
| Get by id returns 200 and the task | GET /tasks/{id} |
| PATCH with a subset of fields returns 200 and the updated task, other fields unchanged, id unchanged | PATCH, A-05 |
| DELETE returns 200 and `{"message": "Task with ID {id} deleted"}`, and a follow-up GET returns 404 | AC-001 / FR-005 |
| POST and PATCH with `status: "invalid"` return 422 | AC-003 / FR-007 |
| GET, PATCH and DELETE with an unknown id return 404 and body `{"message": "Task with ID {id} does not exist"}` | AC-004 / FR-008 |

The last two rows are the in-scope error cases from the requirements, not extra scope.

## 11. Requirements Coverage

| Requirement | Satisfied by |
|-------------|--------------|
| FR-005 / AC-001 | DELETE handler, section 6 |
| FR-006 / AC-002 | `INTEGER PRIMARY KEY AUTOINCREMENT`, section 5 |
| FR-007 / AC-003 | `TaskStatus` enum in Pydantic models, plus table CHECK, sections 5 and 7 |
| FR-008 / AC-004 | `get_task_or_404`, section 7 |
| NFR-001 | FastAPI on Python |
| NFR-002 | SQLite via `sqlite3` |
| NFR-003 | JSON request and response bodies |
| NFR-004 | Single local process, local SQLite file, no external services |

## 12. Explicitly Not Included

ORM or migrations, repository or service layers, authentication, pagination, filtering, async DB drivers, Docker or cloud config, and any validation or error handling beyond FR-007 and FR-008.

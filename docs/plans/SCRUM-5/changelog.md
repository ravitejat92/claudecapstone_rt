# Changelog: SCRUM-5 Task Management REST API

- JIRA Story: SCRUM-5 (https://ravitejat92.atlassian.net/jira/browse/SCRUM-5)
- Branch: `feature/SCRUM-5-task-management-api` -> `main`
- Date: 2026-12-22
- Status: DRAFT, awaiting human approval of the PR

## Added

- `POST /tasks`: create a task. Returns 201 and the task object. `status` is optional and defaults to `todo`.
- `GET /tasks`: list all tasks ordered by id. Returns 200 and a JSON array.
- `GET /tasks/{id}`: get one task. Returns 200 and the task object.
- `PATCH /tasks/{id}`: partial update of any subset of `title`, `description`, `status`. Returns 200 and the updated task. `id` cannot be changed.
- `DELETE /tasks/{id}`: delete a task. Returns 200 and `{"message": "Task with ID {id} deleted"}`.
- SQLite persistence through the standard-library `sqlite3` module, one `tasks` table with `INTEGER PRIMARY KEY AUTOINCREMENT` id and a status CHECK constraint.
- Status validation (`todo`, `in_progress`, `done`) through a Pydantic enum. Invalid values return 422 on POST and PATCH.
- Unknown id on GET by id, PATCH and DELETE returns 404 with body `{"message": "Task with ID {id} does not exist"}`.
- 12 happy-path pytest tests using an isolated temporary SQLite file per test.
- SDLC artifacts under `docs/plans/SCRUM-5/`.

## Requirements covered

| Requirement | Acceptance criterion | Delivered by | Test(s) |
|-------------|----------------------|--------------|---------|
| FR-005 | AC-001 | `delete_task` in `app/main.py` | `test_delete_task` |
| FR-006 | AC-002 | `AUTOINCREMENT` id in `app/database.py` | `test_sequential_ids` |
| FR-007 | AC-003 | `TaskStatus` enum in `app/schemas.py` | `test_invalid_status_post`, `test_invalid_status_patch` |
| FR-008 | AC-004 | `TaskNotFoundError` and handler in `app/main.py` | `test_unknown_id_get`, `test_unknown_id_patch`, `test_unknown_id_delete` |

## Code changes summary

| File | Summary |
|------|---------|
| `app/__init__.py` | Empty package marker |
| `app/database.py` | `get_db_path()` (reads `TASKS_DB_PATH` at call time, default `tasks.db`), `init_db()` (creates the table), `get_db()` (one connection per request, closed afterwards) |
| `app/schemas.py` | `TaskStatus`, `TaskCreate`, `TaskUpdate`, `Task` |
| `app/main.py` | FastAPI app with lifespan calling `init_db()`, `TaskNotFoundError` and its 404 handler, `get_task_or_404` helper, five route handlers |
| `requirements.txt` | `fastapi`, `uvicorn`, `pytest`, `httpx` (unpinned) |
| `tests/conftest.py` | `client` fixture: sets `TASKS_DB_PATH` to a temporary file, then runs `TestClient` as a context manager |
| `tests/test_tasks.py` | 12 happy-path tests mapped to AC-001 to AC-004 and the endpoint table |

Project scaffolding (`CLAUDE.md`, `.gitignore`, `.claude/`, `.mcp.json`, `context/`) is also part of the initial project content.

## Test evidence

Source: `docs/plans/SCRUM-5/verification.md` (Stage 7, executed 2026-12-22).

- Command: `.venv/Scripts/python -m pytest -v`
- Interpreter: project `.venv`, Python 3.13.15, pytest 9.2.0
- Result: `12 passed, 1 warning in 0.27s` (collected 12, passed 12, failed 0, errors 0, skipped 0). Exit code 0.
- Warning: `StarletteDeprecationWarning: Using httpx with starlette.testclient is deprecated; install httpx2 instead.` Comes from the installed library versions, not project code.
- Isolation: no `tasks.db` was created in the project root by the test run.

## Reviews

- Design review: APPROVED WITH CHANGES. The 404 body was changed to use the `message` key (FR-008) and the DB path is resolved at call time so tests can use a temporary file.
- Code review (round 1): APPROVED. 0 blocking findings, 4 NITs (N-1 to N-4).

## Known limitations

- Happy-path scope only. The only error cases handled are FR-007 (422 invalid status) and FR-008 (404 unknown id). Missing or empty title/description and non-integer ids fall back to FastAPI's default 422 (A-03, out of scope).
- PATCH with an invalid status on an unknown id returns 422, not 404 (body validation runs first, design decision D-4).
- `null` values in a PATCH body are treated as not supplied. An empty or all-null body returns 200 with the task unchanged (D-5).
- JIRA defines only FR-005 to FR-008. No FRs or ACs exist for create, list, get and update (A-01). `status` is optional on POST although the JIRA data model marks it required (A-04).
- `requirements.txt` is unpinned (code-review N-1), so installs may differ over time.
- Test run shows a Starlette deprecation warning about `httpx` (see above).
- A stray, empty, git-ignored `src/tasks.db` exists in the working tree (code-review N-4, verification section 5). It is not committed.
- No authentication, pagination, filtering or sorting (out of scope).
- This changelog does not claim any test result beyond the 12 tests recorded in `verification.md`. NFR-001 to NFR-004 are satisfied by construction and are not separately tested.

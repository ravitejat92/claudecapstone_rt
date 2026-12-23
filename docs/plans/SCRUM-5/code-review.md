# Code Review: Task Management REST API (Round 1)

- JIRA Story: SCRUM-5
- Reviewer role: Senior Code Reviewer
- Inputs: requirements.md, architecture.md, design-review.md, impl-plan.md, CLAUDE.md
- Files reviewed: `app/__init__.py`, `app/database.py`, `app/schemas.py`, `app/main.py`, `requirements.txt`
- Method: static review only. The reviewer tools available did not allow running code, so no runtime claims are made. Tests are written in Stage 7 and missing tests are not flagged.

## 1. Verdict

**APPROVED.** No BLOCKER or MAJOR findings. The implementation matches the approved requirements, architecture and design-review decisions. Four NIT-level observations are listed for optional cleanup. The developer does not need to return to the code before Stage 7.

## 2. Requirements Compliance

| Requirement | Evidence in code | Result |
|-------------|------------------|--------|
| FR-005 / AC-001 | `delete_task` in `main.py` returns `{"message": f"Task with ID {task_id} deleted"}` with the default 200. It checks existence first, deletes, then commits. | Met |
| FR-006 / AC-002 | `id INTEGER PRIMARY KEY AUTOINCREMENT` in `database.py`. No code path updates `id`. | Met |
| FR-007 / AC-003 | `TaskStatus` enum is used in `TaskCreate` and `TaskUpdate`, so FastAPI returns 422 before the handler runs. The table also has a CHECK constraint. | Met |
| FR-008 / AC-004 | `get_task_or_404` raises `TaskNotFoundError`. The registered handler returns 404 with body `{"message": "Task with ID {id} does not exist"}`. It is used by GET by id, PATCH and DELETE. | Met |
| POST 201, GET 200 (array), GET by id 200, PATCH 200 | `status_code=201` on POST. `response_model=list[Task]` on list. The other routes use the default 200. | Met |
| A-04 status default `todo` | `TaskCreate.status = TaskStatus.todo` and the column default. | Met |
| A-05 PATCH subset, `id` immutable | `TaskUpdate` has no `id`. The UPDATE is built from supplied fields only. | Met |
| NFR-001 to NFR-004 | FastAPI, stdlib `sqlite3`, JSON bodies, local file DB. | Met |

No scope creep found. There is no extra endpoint, layer, dependency or validation.

## 3. Design Compliance

| Design decision | Implementation | Result |
|-----------------|----------------|--------|
| D-1 404 body uses `message` | `task_not_found_handler` returns `{"message": ...}` | Compliant |
| D-2 dedicated `TaskNotFoundError`, not a global `HTTPException` handler | `@app.exception_handler(TaskNotFoundError)` only. Framework errors are not rewritten. | Compliant |
| D-3 default 422 body | No custom validation handler | Compliant |
| D-4 PATCH validates the body before the id check | Body is a typed parameter, so validation runs first | Compliant |
| D-5 `null` in PATCH is ignored | `model_dump(exclude_none=True)`. An empty or all-null body skips the UPDATE and returns the task unchanged. | Compliant |
| D-6 DB path resolved at call time from `TASKS_DB_PATH` | `get_db_path()` reads the env var on every call. `init_db()` and `get_db()` both use it. | Compliant |
| Sync handlers, `?` placeholders, `check_same_thread=False`, `row_factory = sqlite3.Row`, one connection per request closed in `finally` | All present | Compliant |
| `init_db()` at startup via lifespan | Present | Compliant |
| File layout (three files in `app/`, `requirements.txt` with four packages) | Matches architecture section 3 and plan section 2 | Compliant |

## 4. Correctness

- Dynamic UPDATE: column names come only from `TaskUpdate` field names (the `model_dump` keys), never from request keys. Values are bound as `?` parameters. There is no SQL injection path.
- `fields["status"].value` conversion is correct. `model_dump` in Python mode returns the enum member, and the code converts it to a plain string before binding.
- `create_task` re-reads the row by `cursor.lastrowid` after commit, so the response reflects stored values.
- `get_db` is a generator dependency. The `finally` closes the connection even when `TaskNotFoundError` propagates through it.
- Response models: dict rows are validated into `Task`, so the status string is coerced back to the enum and serialized as its value.
- `init_db()` opens its own short-lived connection and closes it in `finally`.
- No hard-coded secrets, no credentials, no path handling from user input.

## 5. Readability, Duplication and Testability

- The code is short, flat and easy to follow. The 404 message text is defined once. Row-to-dict conversion is repeated in two places (`get_task_or_404` and `list_tasks`), which is trivial and acceptable.
- Testability is good. `TASKS_DB_PATH` is read at call time, so the Stage 7 fixture can redirect both the startup `init_db()` and the per-request connections. `get_db` stays an overridable dependency. `app` is importable as `app.main:app`.

## 6. Security

No obvious issues. All SQL values are parameterised, and the only interpolated SQL fragment is built from fixed model field names. No secrets appear in the code or in `requirements.txt`.

## 7. Findings

No BLOCKER, MAJOR or MINOR findings.

| # | Severity | File | Finding | Suggestion |
|---|----------|------|---------|------------|
| N-1 | NIT | `requirements.txt` | Dependencies are unpinned, so installs are not reproducible over time. This matches the plan (which lists names only), so it is not a deviation. | Optional. Pin versions after Stage 7 once a passing set is known. |
| N-2 | NIT | `app/main.py` | `get_task_or_404` is also used to re-read a row after INSERT and UPDATE. The name suggests a lookup that may fail, but the call sites are correct. | Optional. A short comment or a neutral name such as `fetch_task` would help. Not needed for approval. |
| N-3 | NIT | `app/main.py` | The `lifespan(app)` parameter has the same name as the module-level `app`, which is defined later. This is harmless. | None required. |
| N-4 | NIT | `src/tasks.db` | A stray, git-ignored SQLite file exists at `src/tasks.db`. The `src/` directory is not part of the architecture, which uses `app/`. T-07 asked the developer to delete any `tasks.db` created by the smoke check. It is ignored by `*.db` so it will not be committed. | Delete it if it came from the smoke check. Not a code defect. |

## 8. Notes for Stage 7

- Per design-review section 6, the 404 tests must assert the full body, and the invalid-status PATCH test must use an existing task (D-4).
- `TestClient` must be used as a context manager so the lifespan `init_db()` runs against the temporary database.

Blocking findings: 0

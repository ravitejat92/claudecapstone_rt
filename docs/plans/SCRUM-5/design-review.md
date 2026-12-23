# Design Review: Task Management REST API

- JIRA Story: SCRUM-5
- Inputs: docs/plans/SCRUM-5/requirements.md (user-approved), docs/plans/SCRUM-5/architecture.md
- Reviewer role: Senior Solution Engineer

## 1. Review Summary

The architecture is small, simple and fits the scope: one FastAPI process, one SQLite table, three source files, no ORM, no service or repository layers. It covers every requirement and acceptance criterion. Component responsibilities are clear and non-overlapping, the API matches the confirmed response contract, and the data flow is easy to follow.

One finding required a change: the 404 body used FastAPI's `detail` key, which does not match FR-008 ("message"). Architecture.md was edited minimally to fix this. One small testability gap (tests might touch the real `tasks.db` through the startup hook) was also closed with a one-line clarification. No other changes were needed.

## 2. Requirement Coverage

| Requirement | Acceptance criterion | Covered by | Result |
|-------------|----------------------|------------|--------|
| FR-005 | AC-001 | DELETE handler returns 200 and `{"message": "Task with ID {id} deleted"}` | Covered |
| FR-006 | AC-002 | `INTEGER PRIMARY KEY AUTOINCREMENT`, ids never reused | Covered |
| FR-007 | AC-003 | `TaskStatus` enum in Pydantic models (422 on POST and PATCH), plus table CHECK | Covered |
| FR-008 | AC-004 | `get_task_or_404` plus `TaskNotFoundError` handler returning 404 `{"message": ...}` (after update) | Covered |
| NFR-001 to NFR-004 | none | FastAPI, sqlite3, JSON bodies, local single process | Covered |
| A-04 (status defaults to `todo`) | none | `TaskCreate.status = todo` and column default | Covered |
| A-05 (PATCH subset, id immutable) | none | `TaskUpdate` has no `id` field, all fields optional | Covered |
| Endpoint table (POST 201, GET 200, PATCH 200) | none | Section 6 of architecture.md | Covered |

No requirement is missing. No component or feature in the architecture lacks a requirement (the table CHECK is a cheap second safety net and is accepted).

## 3. Findings

| # | Area | Finding | Severity | Resolution |
|---|------|---------|----------|------------|
| F-1 | API design | 404 body used `{"detail": ...}`, but FR-008 and AC-004 say the response carries a "message". The DELETE success body already uses `message`, so `detail` would make the API inconsistent. | Medium | Changed. 404 body is `{"message": "Task with ID {id} does not exist"}`. Implemented with a small `TaskNotFoundError` exception and one `@app.exception_handler`. architecture.md updated. |
| F-2 | API design | PATCH with an invalid status on an unknown id returns 422, not 404. | Low | Accepted. AC-003 and AC-004 do not define precedence. No extra code. |
| F-3 | API design | `null` in a PATCH body is ignored (`model_dump(exclude_none=True)`). | Low | Accepted. All three columns are NOT NULL, so null cannot be applied. Ignoring it avoids a 500 from the DB constraint. |
| F-4 | Testability | The startup `init_db()` would create the real `tasks.db` when tests use `with TestClient(app)`, and a `get_db` override alone does not redirect it. | Low | Changed. Tests set `TASKS_DB_PATH` with `monkeypatch.setenv` to a `tmp_path` file. `database.py` resolves the path at call time. architecture.md updated. |
| F-5 | Simplicity | Design is appropriately minimal. Sync handlers, raw SQL with `?` placeholders, `check_same_thread=False`, one connection per request. | Info | No change. |
| F-6 | Scope | Non-integer ids (`/tasks/abc`) return FastAPI's default 422. Missing title or description also returns the default 422. | Info | No change. Out of scope per A-03. No code is needed. |

## 4. Agreed Design Decisions

| # | Decision | Detail |
|---|----------|--------|
| D-1 | 404 response shape | Status 404. Body exactly `{"message": "Task with ID {id} does not exist"}`, where `{id}` is the id from the request path (for example `{"message": "Task with ID 99 does not exist"}`). Applies to GET /tasks/{id}, PATCH /tasks/{id} and DELETE /tasks/{id}. Not `{"detail": ...}`. |
| D-2 | 404 implementation | A `TaskNotFoundError(id)` exception raised by `get_task_or_404`, with one `@app.exception_handler(TaskNotFoundError)` in `main.py`. A dedicated exception is used instead of a global `HTTPException` handler so framework errors (such as unknown routes) are not rewritten. |
| D-3 | 422 body | FastAPI's default validation response is kept. No custom body is required. |
| D-4 | PATCH check order | Body validation first. PATCH with an invalid status returns 422 even if the id does not exist. Tests for 422 on PATCH should use an existing task. |
| D-5 | PATCH nulls | `null` values are treated as not supplied. An empty or all-null body returns 200 with the task unchanged. |
| D-6 | Test database | Tests use a temporary SQLite file via the `TASKS_DB_PATH` env var, set before the `TestClient` starts. The real `tasks.db` is never touched by tests. |
| D-7 | Everything else | As written in architecture.md: stdlib `sqlite3`, sync handlers, Pydantic enum for FR-007, `AUTOINCREMENT` for FR-006, three source files plus tests. |

## 5. Changes Made to architecture.md

1. Header status changed from DRAFT to REVIEWED.
2. Section 1 error handling row: `TaskNotFoundError` plus one exception handler instead of `HTTPException`.
3. Section 4: `get_task_or_404` raises `TaskNotFoundError`; the handler returns the 404 `message` body. `database.py` resolves the DB path at call time.
4. Section 7: FR-008 row and the "decisions" list rewritten to record D-1, D-4 and D-5.
5. Section 8: sequence diagram 404 label shows the `{"message": ...}` body.
6. Section 10: test fixture uses `TASKS_DB_PATH` via `monkeypatch`; the unknown-id test asserts the `{"message": ...}` body.

## 6. Notes for Implementation Planning

- The 404 test must assert the full body `{"message": "Task with ID {id} does not exist"}`, not just the status code.
- The invalid-status PATCH test must target an existing task (D-4).
- No new dependencies, files or endpoints were added by this review.

## 7. Final Review Status

Status: APPROVED WITH CHANGES (changes already applied to architecture.md). The architecture is ready for implementation planning. No human approval checkpoint is required at this stage under CLAUDE.md. The next mandatory checkpoint is after implementation planning.

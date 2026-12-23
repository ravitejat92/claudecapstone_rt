# SCRUM-5: Task Management REST API (FastAPI + SQLite)

- Head branch: `feature/SCRUM-5-task-management-api`
- Base branch: `main`
- JIRA: https://ravitejat92.atlassian.net/jira/browse/SCRUM-5
- Status: DRAFT. Not created. Awaiting explicit human approval.

## Prerequisites (PR cannot be created until resolved)

The PR was not created. These blockers were checked read-only on 2026-12-22 and must be fixed by the user first:

1. `main` has no commits. `git log` reports: current branch 'main' does not have any commits yet. A PR needs an existing base branch that differs from the head. The initial scaffolding commit (impl-plan C-0) must be made on `main` and pushed, and the feature branch `feature/SCRUM-5-task-management-api` must be created (it does not exist yet).
2. No GitHub remote is configured. `git remote -v` prints nothing. The user must provide the repository owner/name and add `origin`, then push `main` and the feature branch.
3. Git identity is not set. `git config user.name` and `user.email` are both empty, so no commit can be made.
4. The GitHub MCP server must be connected in the Claude Code session (`GITHUB_TOKEN` is read from the environment, never committed). `git push` also needs working git credentials.

## Summary

Implements the Task Management REST API for JIRA SCRUM-5: create, view, update and delete tasks through five `/tasks` endpoints, persisted in a local SQLite file and served by FastAPI. The code is small and direct: three modules in `app/`, raw `sqlite3` with `?` placeholders, sync handlers, no ORM and no extra layers.

Requirements delivered: FR-005 (delete with confirmation), FR-006 (auto-increment integer id), FR-007 (status limited to `todo`, `in_progress`, `done`, otherwise 422), FR-008 (404 with `Task with ID {id} does not exist`).

## Changes Made

| Endpoint | Success | Notes |
|----------|---------|-------|
| `POST /tasks` | 201, task object | `status` optional, defaults to `todo` |
| `GET /tasks` | 200, JSON array | Ordered by id |
| `GET /tasks/{id}` | 200, task object | 404 if unknown id |
| `PATCH /tasks/{id}` | 200, updated task | Any subset of `title`, `description`, `status`. `id` immutable. 404 / 422 as applicable |
| `DELETE /tasks/{id}` | 200, `{"message": "Task with ID {id} deleted"}` | 404 if unknown id |

Files:

- `app/database.py`: DB path resolved at call time from `TASKS_DB_PATH` (default `tasks.db`), `init_db()`, `get_db()` dependency
- `app/schemas.py`: `TaskStatus` enum, `TaskCreate`, `TaskUpdate`, `Task`
- `app/main.py`: app and lifespan, `TaskNotFoundError` with a single 404 handler, `get_task_or_404`, five route handlers
- `requirements.txt`: `fastapi`, `uvicorn`, `pytest`, `httpx`
- `tests/conftest.py`, `tests/test_tasks.py`: 12 happy-path tests on an isolated temporary SQLite file
- `docs/plans/SCRUM-5/`: SDLC artifacts (below)

Design decisions worth a reviewer's attention:

- 404 body uses the key `message` (not FastAPI's `detail`) to match FR-008 and the DELETE body. Only a dedicated `TaskNotFoundError` is rewritten, so framework errors are untouched.
- PATCH validates the body before checking the id, so an invalid status on an unknown id returns 422.
- `null` in a PATCH body is treated as not supplied.
- The dynamic `UPDATE` takes column names only from fixed `TaskUpdate` field names. Values are bound as `?` parameters.

## SDLC Artifacts

| Stage | Artifact |
|-------|----------|
| Requirements | [requirements.md](requirements.md) |
| Architecture | [architecture.md](architecture.md) |
| Design review | [design-review.md](design-review.md) |
| Implementation plan | [impl-plan.md](impl-plan.md) |
| Code review | [code-review.md](code-review.md) |
| Verification | [verification.md](verification.md) |
| Changelog | [changelog.md](changelog.md) |

## Test Evidence

Taken from [verification.md](verification.md). Executed 2026-12-22 with `.venv/Scripts/python -m pytest -v` (Python 3.13.15, pytest 9.2.0). Exit code 0.

```
collected 12 items
...
======================== 12 passed, 1 warning in 0.27s ========================
```

| Collected | Passed | Failed | Errors | Skipped |
|-----------|--------|--------|--------|---------|
| 12 | 12 | 0 | 0 | 0 |

| Acceptance criterion | Test(s) |
|----------------------|---------|
| AC-001 / FR-005 | `test_delete_task` |
| AC-002 / FR-006 | `test_sequential_ids` |
| AC-003 / FR-007 | `test_invalid_status_post`, `test_invalid_status_patch` |
| AC-004 / FR-008 | `test_unknown_id_get`, `test_unknown_id_patch`, `test_unknown_id_delete` |
| Endpoint table | `test_create_task`, `test_create_task_with_status`, `test_list_tasks`, `test_get_task`, `test_patch_subset` |

The single warning is a `StarletteDeprecationWarning` about `httpx` with `starlette.testclient`, from library versions and not project code. The tests did not touch the real `tasks.db`.

Code review (round 1): APPROVED, 0 blocking findings, 4 NITs. Design review: APPROVED WITH CHANGES (changes applied).

## Known Limitations

- Happy-path scope. Only FR-007 (422) and FR-008 (404) are handled as error cases. Missing/empty title or description and non-integer ids get FastAPI's default 422 (out of scope, A-03).
- PATCH with an invalid status on an unknown id returns 422 rather than 404 (D-4). `null` PATCH values are ignored (D-5).
- JIRA defines only FR-005 to FR-008. No FRs/ACs exist for create, list, get and update (A-01). `status` is optional on POST although JIRA marks it required (A-04).
- `requirements.txt` is unpinned (code-review N-1).
- Test run emits one httpx/Starlette deprecation warning.
- A stray empty git-ignored `src/tasks.db` exists locally (code-review N-4). It is not part of the PR.
- NFR-001 to NFR-004 are met by construction and not separately tested. No authentication, pagination, filtering or sorting.

## Reviewer Checklist

- [ ] Prerequisites above are resolved (initial commit on `main`, remote configured, git identity set)
- [ ] Head is `feature/SCRUM-5-task-management-api` and base is `main`
- [ ] Endpoints and status codes match the table in this PR and `requirements.md` section 4.1
- [ ] 404 body is exactly `{"message": "Task with ID {id} does not exist"}`
- [ ] Invalid status returns 422 on POST and PATCH
- [ ] SQL values are all `?` parameters, and only fixed field names are interpolated into the UPDATE
- [ ] Tests use a temporary database and no `tasks.db` is committed
- [ ] No secrets, `.env`, `.venv/` or `*.db` files in the diff
- [ ] `verification.md` shows 12 passed and matches a local re-run (`python -m pytest -v`)
- [ ] Human approval given before merge. Do not merge without it.

🤖 Generated with [Claude Code](https://claude.com/claude-code)

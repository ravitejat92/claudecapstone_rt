# Implementation Plan: Task Management REST API

- JIRA Story: SCRUM-5
- Inputs: docs/plans/SCRUM-5/requirements.md (user-approved), docs/plans/SCRUM-5/architecture.md (REVIEWED), docs/plans/SCRUM-5/design-review.md (APPROVED WITH CHANGES)
- Status: APPROVED (human approval given in workflow session)

## 1. Scope and Ground Rules

- Implement exactly the architecture in architecture.md: three source files under `app/`, one SQLite table, five `/tasks` endpoints. No extra features, layers or dependencies.
- Happy path only. Only FR-007 (422) and FR-008 (404) are in-scope error cases (A-03).
- Stage 5 (developer) writes application code and `requirements.txt` only. Stage 6 reviews testability only. Stage 7 (automation-tester) writes and runs `tests/` and `verification.md`.
- Note on paths: run-sdlc-workflow.md says Stage 5 output is `src/`. The approved architecture places code in `app/`. This plan follows the architecture (`app/`). Flagged for the approver.
- Design-review constraints that carry into the tasks: 404 body is `{"message": "Task with ID {id} does not exist"}` (D-1, D-2); PATCH validates the body before checking the id (D-4); `null` in PATCH is ignored (D-5); DB path is resolved at call time from `TASKS_DB_PATH` (D-6).

## 2. Expected Files

| File | Created in | Purpose |
|------|-----------|---------|
| `requirements.txt` | T-01 | `fastapi`, `uvicorn`, `pytest`, `httpx` |
| `app/__init__.py` | T-01 | Empty package marker |
| `app/database.py` | T-02 | DB path resolution, `init_db()`, `get_db()` dependency |
| `app/schemas.py` | T-03 | `TaskStatus`, `TaskCreate`, `TaskUpdate`, `Task` |
| `app/main.py` | T-04 to T-06 | App, lifespan, `TaskNotFoundError` and handler, `get_task_or_404`, five handlers |
| `tests/conftest.py` | T-08 | Temp-DB fixture and `TestClient` |
| `tests/test_tasks.py` | T-09 | Happy-path tests mapped to ACs |
| `tasks.db` | runtime only | Already git-ignored by `*.db`. Never committed. |
| `docs/plans/SCRUM-5/*.md` | other stages | Stage deliverables (requirements, architecture, design review, this plan, code review, verification, changelog, PR draft) |

`.gitignore` already covers `*.db`, `.venv/`, `__pycache__/`, `.pytest_cache/` and `.env*`. No change needed.

## 3. Ordered Tasks

Order is strictly sequential. Each task lists what it depends on.

### Stage 5: Implementation (developer)

| ID | Task | Depends on | Files | Done when |
|----|------|-----------|-------|-----------|
| T-00 | Environment setup. Create a local virtual environment `.venv` (git-ignored) using the `py` launcher (see prerequisites P-6) and install `requirements.txt` after T-01. | none | `.venv/` (not committed) | `py -m venv .venv` succeeds and packages install |
| T-01 | Create `requirements.txt` (`fastapi`, `uvicorn`, `pytest`, `httpx`) and empty `app/__init__.py`. | T-00 | `requirements.txt`, `app/__init__.py` | `pip install -r requirements.txt` succeeds |
| T-02 | Write `app/database.py`: `get_db_path()` reads `TASKS_DB_PATH` at call time (default `tasks.db`); `init_db()` runs the `CREATE TABLE IF NOT EXISTS tasks` statement from architecture section 5 (AUTOINCREMENT, NOT NULL, status CHECK); `get_db()` yields a `sqlite3` connection per request with `check_same_thread=False` and `row_factory = sqlite3.Row`, closing it afterwards. | T-01 | `app/database.py` | Module imports; `init_db()` creates the table in a given file |
| T-03 | Write `app/schemas.py`: `TaskStatus` str Enum (`todo`, `in_progress`, `done`); `TaskCreate` (title, description, status default `todo`); `TaskUpdate` (all three optional, default None, no `id`); `Task` (id, title, description, status). | T-01 | `app/schemas.py` | Module imports; an invalid status raises a validation error |
| T-04 | Write the `app/main.py` skeleton: `FastAPI` app with lifespan that calls `init_db()`; `TaskNotFoundError(id)`; `@app.exception_handler(TaskNotFoundError)` returning 404 `{"message": "Task with ID {id} does not exist"}`; private helper `get_task_or_404(db, id)`. | T-02, T-03 | `app/main.py` | `uvicorn app.main:app` starts and creates `tasks.db` |
| T-05 | Add to `main.py` the read and create handlers: `POST /tasks` (201, INSERT, re-read by `lastrowid`), `GET /tasks` (`ORDER BY id`), `GET /tasks/{id}` (uses `get_task_or_404`). Sync `def` handlers, `?` placeholders, `response_model=Task`. | T-04 | `app/main.py` | Create, list and get work against a manual run |
| T-06 | Add to `main.py` the write handlers: `PATCH /tasks/{id}` (`get_task_or_404`, dynamic `UPDATE` built from `model_dump(exclude_none=True)` field names only, skip UPDATE if no fields, commit, re-read, return) and `DELETE /tasks/{id}` (`get_task_or_404`, DELETE, commit, return `{"message": "Task with ID {id} deleted"}`). | T-05 | `app/main.py` | All five endpoints work; status codes match the architecture table |
| T-07 | Developer smoke check: start the app once (or import it) and exercise each endpoint manually to confirm the app boots. This is not the test suite and does not count as test evidence. Delete any `tasks.db` created. | T-06 | none | App boots with no errors |

### Stage 7: Verification (automation-tester, after Stage 6 code review passes)

| ID | Task | Depends on | Files | Done when |
|----|------|-----------|-------|-----------|
| T-08 | Write `tests/conftest.py`: fixture that uses `monkeypatch.setenv("TASKS_DB_PATH", str(tmp_path / "test.db"))` before building `with TestClient(app) as client`, yielding the client. Each test gets an empty isolated DB (D-6). | T-06 | `tests/conftest.py` | A trivial test using the fixture passes and the real `tasks.db` is not created |
| T-09 | Write `tests/test_tasks.py` with the tests in section 4. | T-08 | `tests/test_tasks.py` | All tests exist and map to ACs |
| T-10 | Run `pytest` from the venv, record actual output and counts in `docs/plans/SCRUM-5/verification.md`. Do not claim a pass unless it was executed. | T-09 | `docs/plans/SCRUM-5/verification.md` | Real pytest output recorded |

### Stage 8: Release (deploy-build-engineer)

| ID | Task | Depends on | Files | Done when |
|----|------|-----------|-------|-----------|
| T-11 | Prepare `changelog.md` and `pr-draft.md` with actual test evidence. Stop for explicit human approval. Create the PR only after the orchestrator confirms approval (section 6 prerequisites must be met). | T-10, all prerequisites | `docs/plans/SCRUM-5/changelog.md`, `docs/plans/SCRUM-5/pr-draft.md` | PR draft written; PR created only after approval |

Dependency chain: T-00 -> T-01 -> (T-02, T-03) -> T-04 -> T-05 -> T-06 -> T-07 -> [Stage 6 review] -> T-08 -> T-09 -> T-10 -> T-11.

## 4. Tests (written in Stage 7) Mapped to Requirements

All happy path, in `tests/test_tasks.py`, using the `client` fixture.

| Test | Covers | Assertions |
|------|--------|------------|
| `test_create_task` | POST, A-04 | 201; body has integer `id`, given title and description, `status == "todo"` when status omitted |
| `test_create_task_with_status` | POST, FR-007 valid value | 201; supplied valid status (for example `in_progress`) is returned |
| `test_sequential_ids` | AC-002 / FR-006 | Two POSTs return ids n and n+1 |
| `test_list_tasks` | GET /tasks | 200; array contains the created tasks in id order |
| `test_get_task` | GET /tasks/{id} | 200; body equals the created task |
| `test_patch_subset` | PATCH, A-05 | 200; only the sent field changes, other fields and `id` unchanged |
| `test_delete_task` | AC-001 / FR-005 | 200 and body exactly `{"message": "Task with ID {id} deleted"}`; follow-up GET returns 404 |
| `test_invalid_status_post` | AC-003 / FR-007 | POST with `status: "invalid"` returns 422 |
| `test_invalid_status_patch` | AC-003 / FR-007 | PATCH with `status: "invalid"` on an existing task returns 422 (D-4: must use an existing task) |
| `test_unknown_id_get` / `_patch` / `_delete` | AC-004 / FR-008 | Each returns 404 and full body exactly `{"message": "Task with ID 99 does not exist"}` (assert the body, not only the status, per design review section 6) |

Coverage check: AC-001 (delete), AC-002 (sequential ids), AC-003 (422 on POST and PATCH), AC-004 (404 on GET, PATCH, DELETE). Every AC has at least one test. NFR-001 to NFR-004 are satisfied by construction and are not separately tested.

## 5. Branch Strategy

| Item | Decision |
|------|----------|
| Feature branch | `feature/SCRUM-5-task-management-api` |
| Base branch / PR target | `main` |
| Branch created | At the start of Stage 5, after plan approval, and only after main has an initial commit (see P-1). Not created by this stage. |
| Merge | Not merged without explicit human approval. |

### Commit plan

Commits are made on the feature branch, one logical unit each, and only when the orchestrator asks for them. Messages follow a short imperative style prefixed by the story key and end with the attribution line required by the session (`Co-Authored-By: Claude Code <noreply@anthropic.com>`).

| # | Commit | Contents | When |
|---|--------|----------|------|
| C-0 | `chore: initial project scaffolding` (on `main`) | `CLAUDE.md`, `.gitignore`, `.claude/`, `.mcp.json` (after confirming it holds no secrets, see P-5), `context/workflow-context.json` | Before the feature branch is created. See P-1. |
| C-1 | `SCRUM-5: add requirements, architecture, design review and plan` | `docs/plans/SCRUM-5/requirements.md`, `architecture.md`, `design-review.md`, `impl-plan.md` | After plan approval, first commit on the feature branch |
| C-2 | `SCRUM-5: add database and schema modules` | `requirements.txt`, `app/__init__.py`, `app/database.py`, `app/schemas.py` | After T-03 |
| C-3 | `SCRUM-5: implement task endpoints` | `app/main.py` | After T-06 and Stage 6 review passes |
| C-4 | `SCRUM-5: add happy-path tests and verification report` | `tests/`, `docs/plans/SCRUM-5/code-review.md`, `verification.md` | After T-10 passes with real output |
| C-5 | `SCRUM-5: add changelog and PR draft` | `docs/plans/SCRUM-5/changelog.md`, `pr-draft.md`, updated `context/workflow-context.json` | Stage 8, before the PR |

C-3 can be merged into C-2 if the developer prefers fewer commits. Never commit `.env`, `tasks.db`, `.venv/` or any token.

The PR is opened from `feature/SCRUM-5-task-management-api` into `main` through the GitHub MCP server `create_pull_request`, only after explicit human approval.

## 6. Prerequisites for the Release Stage (checked read-only on 2026-12-22)

| # | Finding | Current state | Action required before Stage 8 |
|---|---------|---------------|--------------------------------|
| P-1 | No commits on `main` | `git log` reports: current branch 'main' does not have any commits yet. All project files are untracked (`.claude/`, `.gitignore`, `.mcp.json`, `CLAUDE.md`, `context/`, `docs/`). | A PR needs a base branch that exists and differs from the head. Create the initial commit C-0 on `main` (scaffolding only, no application code) and push it, before creating the feature branch. The user should confirm what goes into C-0. |
| P-2 | No GitHub remote | `git remote -v` and `git branch -a` print nothing. | The user must provide (or create) the GitHub repository, owner/name and URL. Then `git remote add origin <url>` and push `main` and the feature branch. No remote has been added. |
| P-3 | `gh` CLI not installed | `gh` was not found in the Git Bash shell, `where gh` or Program Files. | Not required. The workflow uses the GitHub MCP server (`create_pull_request`), configured in `.mcp.json` as `github`. The MCP server must be connected in the Claude Code session. `git push` itself still needs working git credentials (for example Git Credential Manager sign-in). Never put a token in the remote URL or in a commit. |
| P-4 | Git identity not configured | `git config user.name` and `user.email` both return nothing. | The user must set them (global or repo level) before any commit works. This stage did not change git config. |
| P-5 | `.mcp.json` is untracked and has `env` entries | It is expected to reference environment variable names only. | Before C-0, confirm it contains no literal tokens. If it does, exclude it and tell the user. |
| P-6 | Python launcher | `python` resolves to the Microsoft Store stub and fails. `py --version` reports Python 3.13.15. | Use `py -m venv .venv`, then `.venv\Scripts\python -m pip install -r requirements.txt` and `.venv\Scripts\python -m pytest`. Do not use the bare `python` command. |
| P-7 | Credentials | `GITHUB_TOKEN` is set in the environment (value not read or recorded). `JIRA_API_TOKEN` was not checked. | None. Tokens stay in environment variables and are never committed or echoed. |

If P-1, P-2 or P-4 are not resolved by Stage 8, the release engineer reports it and does not improvise (per run-sdlc-workflow.md and deploy-build-engineer.md).

## 7. Risks and Notes

- Python path: using the wrong interpreter (P-6) is the most likely local failure. Always use the venv interpreter.
- `TestClient` must be used as a context manager so the startup `init_db()` runs against the temp DB.
- `check_same_thread=False` is required because FastAPI runs sync handlers in a thread pool.
- The dynamic UPDATE must take column names only from `TaskUpdate` field names, never from request keys, and values only as `?` parameters.
- `src/` versus `app/` wording mismatch (section 1) should be corrected in the workflow command text after the capstone run if desired. It does not block this plan.

## 8. Approval Status

Status: APPROVED (human approval given in workflow session)

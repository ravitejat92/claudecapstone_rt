# Verification Report: Task Management REST API

- JIRA Story: SCRUM-5
- Stage: 7 (Verification, automation-tester)
- Inputs: requirements.md, architecture.md (section 10), impl-plan.md (T-08 to T-10), code-review.md, `app/`
- Date: 2026-12-22

## Final Status: PASSED

12 of 12 tests were executed and passed. No failures. No application code in `app/` was modified.

## 1. Command Executed

Run from the project root:

```
.venv/Scripts/python -m pytest -v
```

Interpreter: project `.venv`, Python 3.13.15, pytest 9.2.0 (the `py` launcher was not needed). Exit code: 0.

## 2. Actual Results

```
collected 12 items

tests/test_tasks.py::test_create_task PASSED                             [  8%]
tests/test_tasks.py::test_create_task_with_status PASSED                 [ 16%]
tests/test_tasks.py::test_sequential_ids PASSED                          [ 25%]
tests/test_tasks.py::test_list_tasks PASSED                              [ 33%]
tests/test_tasks.py::test_get_task PASSED                                [ 41%]
tests/test_tasks.py::test_patch_subset PASSED                            [ 50%]
tests/test_tasks.py::test_delete_task PASSED                             [ 58%]
tests/test_tasks.py::test_invalid_status_post PASSED                     [ 66%]
tests/test_tasks.py::test_invalid_status_patch PASSED                    [ 75%]
tests/test_tasks.py::test_unknown_id_get PASSED                          [ 83%]
tests/test_tasks.py::test_unknown_id_patch PASSED                        [ 91%]
tests/test_tasks.py::test_unknown_id_delete PASSED                       [100%]

======================== 12 passed, 1 warning in 0.27s ========================
```

| Collected | Passed | Failed | Errors | Skipped |
|-----------|--------|--------|--------|---------|
| 12 | 12 | 0 | 0 | 0 |

Warning (1, not a test failure): `StarletteDeprecationWarning: Using httpx with starlette.testclient is deprecated; install httpx2 instead.` It comes from the installed library versions, not from project code. It does not affect results. Optional follow-up for the developer: consider `httpx2` or pinning versions (see code-review N-1).

## 3. Acceptance Criteria to Test Mapping

| AC / Requirement | Criterion | Test(s) | Key assertions |
|------------------|-----------|---------|----------------|
| AC-001 / FR-005 | DELETE /tasks/{id} returns 200 with confirmation message | `test_delete_task` | 200; body exactly `{"message": "Task with ID {id} deleted"}`; follow-up GET returns 404 |
| AC-002 / FR-006 | Two sequential POSTs give ids n and n+1 | `test_sequential_ids` | second id == first id + 1 |
| AC-003 / FR-007 | POST/PATCH with invalid status returns 422 | `test_invalid_status_post`, `test_invalid_status_patch` | both 422; the PATCH test uses an existing task (D-4) |
| AC-004 / FR-008 | GET/PATCH/DELETE with unknown id returns 404 with message | `test_unknown_id_get`, `test_unknown_id_patch`, `test_unknown_id_delete` | each 404; full body equals `{"message": "Task with ID 99 does not exist"}` |
| POST (endpoint table, A-04) | 201 and task object; status defaults to `todo` | `test_create_task` | 201; integer id; title and description echoed; `status == "todo"` |
| POST with valid status | Valid status value is accepted and returned | `test_create_task_with_status` | 201; `status == "in_progress"` |
| GET /tasks (endpoint table) | 200 and array of tasks | `test_list_tasks` | 200; list equals the two created tasks in id order |
| GET /tasks/{id} (endpoint table) | 200 and task object | `test_get_task` | 200; body equals created task |
| PATCH (endpoint table, A-05) | 200 and updated task; subset update; id unchanged | `test_patch_subset` | 200; only `status` changed to `done`; id, title and description unchanged |

All four acceptance criteria have at least one executed, passing test. NFR-001 to NFR-004 are satisfied by construction and are not separately tested (per impl-plan section 4).

## 4. Test Design Notes

- `tests/conftest.py`: the `client` fixture calls `monkeypatch.setenv("TASKS_DB_PATH", str(tmp_path / "test.db"))` and then yields `with TestClient(app) as test_client`. The lifespan `init_db()` therefore creates the table in the temporary file. Each test gets an empty, isolated database.
- `tests/test_tasks.py`: happy-path tests only, plus the two in-scope error cases (FR-007, FR-008) required by the acceptance criteria.

## 5. Isolation Check

- After the run, `ls *.db` in the project root reports no match, so no `tasks.db` was created in the project root and the real database was not touched.
- Observation (pre-existing, not caused by this run): a 0-byte `src/tasks.db` (modified 2026-12-22 22:36) exists. It predates the test run and is the stray file already noted as NIT N-4 in code-review.md. It is git-ignored by `*.db`. It was not deleted here. The developer or orchestrator may remove it.

## 6. Failures

None.

## 7. Defects for the Developer

None found. No code in `app/` was changed.

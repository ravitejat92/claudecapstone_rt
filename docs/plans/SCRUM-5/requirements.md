# Requirements Document

## 1. JIRA Story Details

- JIRA Story Key: SCRUM-5
- JIRA Story URL: https://ravitejat92.atlassian.net/jira/browse/SCRUM-5
- Summary: RT REST API - Requirements
- Priority: Medium
- Status: To Do
- Issue Type: Task
- Labels: Not provided in JIRA
- Linked Issues: Not provided in JIRA
- Comments: None

## 2. Project Objective

Build a simple Task Management REST API that allows users to create, view, update, and delete tasks. The API must persist tasks using SQLite and expose a clean REST interface via FastAPI. (Source: JIRA SCRUM-5, "Project Objective".)

## 3. Original User Story

> As a user, I want to create, view, update and delete tasks, so that I can manage my daily activities.

## 4. Functional Requirements

Requirement IDs follow the JIRA numbering exactly. JIRA defines only FR-005 to FR-008 (see Assumption A-01). No additional FRs have been invented.

| ID | Requirement | Source |
|----|-------------|--------|
| FR-005 | The system shall allow a user to delete a task by its ID. | JIRA FR-005 |
| FR-006 | Each task shall have an auto-incremented integer ID assigned by the system. | JIRA FR-006 |
| FR-007 | Task status shall be restricted to: `todo`, `in_progress`, `done`. | JIRA FR-007 |
| FR-008 | When a task ID does not exist, the system shall return 404 with the message "Task with ID {id} does not exist". | JIRA FR-008 |

### 4.1 Supporting Specification (from JIRA, not numbered requirements)

**Data model**

| Field | Type | Required | Notes |
|-------|------|----------|-------|
| id | integer | system | Auto-incremented, assigned on create. Immutable. |
| title | string | yes | Provided by user |
| description | string | yes | Provided by user |
| status | string | yes (per JIRA) | `todo` / `in_progress` / `done`. Default: `todo`. Optional on POST (see A-04). |

**API endpoints and confirmed response contract**

The endpoints are from JIRA. The success status codes and response shapes were confirmed by the human during clarification (JIRA specifies only the DELETE status code).

| Method | Path | Description | Success response (confirmed) |
|--------|------|-------------|------------------------------|
| POST | /tasks | Create a new task | 201 Created, task object |
| GET | /tasks | Retrieve all tasks | 200 OK, JSON array of tasks |
| GET | /tasks/{id} | Retrieve a task by ID | 200 OK, task object |
| PATCH | /tasks/{id} | Partially update a task | 200 OK, updated task object |
| DELETE | /tasks/{id} | Delete a task by ID | 200 OK, `{"message": "Task with ID {id} deleted"}` |

**PATCH semantics (confirmed):** the request body may contain any subset of `title`, `description` and `status`. The `id` cannot be changed.

## 5. Non-Functional Requirements

From JIRA:

- NFR-001: Python + FastAPI.
- NFR-002: SQLite persistence.
- NFR-003: JSON responses.
- NFR-004: Runs locally, no external infrastructure.

No additional non-functional requirements have been introduced.

## 6. Acceptance Criteria

The four JIRA acceptance criteria are preserved. The Given/When/Then wording restates them without changing their meaning. No acceptance criteria were added.

- **AC-001** (JIRA FR-005): DELETE /tasks/{id} returns 200 OK with a confirmation message.
  - Given a task with ID {id} exists
  - When the user sends DELETE /tasks/{id}
  - Then the response is 200 OK with a confirmation message (confirmed format: `{"message": "Task with ID {id} deleted"}`)

- **AC-002** (JIRA FR-006): Two sequential POSTs produce ids n and n+1.
  - Given the user creates a task with POST /tasks and receives id n
  - When the user creates a second task with POST /tasks
  - Then the second task's id is n+1

- **AC-003** (JIRA FR-007): POST/PATCH with invalid status returns 422 Unprocessable Entity.
  - Given a POST /tasks or PATCH /tasks/{id} request whose `status` is not one of `todo`, `in_progress`, `done`
  - When the request is submitted
  - Then the response is 422 Unprocessable Entity

- **AC-004** (JIRA FR-008): GET/PATCH/DELETE with unknown id returns 404 with message "Task with ID {id} does not exist".
  - Given no task exists with ID {id}
  - When the user sends GET, PATCH or DELETE to /tasks/{id}
  - Then the response is 404 with the message "Task with ID {id} does not exist"

## 7. Assumptions

These are not confirmed JIRA requirements. All were confirmed or decided by the human during clarification unless noted.

| ID | Assumption | Basis |
|----|------------|-------|
| A-01 | JIRA numbering starts at FR-005. FR-001 to FR-004 (create, list, get, update behaviours) are not defined in JIRA. These behaviours are documented only through the endpoint table and the user story. No FR or AC was invented for them. This is an open item in the JIRA story. | Human decision: keep JIRA only |
| A-02 | Success status codes and response shapes are as listed in section 4.1. | Human-confirmed |
| A-03 | Only FR-007 (422 invalid status) and FR-008 (404 unknown id) are in scope as error cases. Other validation, such as a missing title or description, is not specified. | Human-confirmed |
| A-04 | `status` is optional on POST and defaults to `todo`, although the JIRA data model marks it "Required: yes". | Human-confirmed |
| A-05 | PATCH accepts any subset of title, description and status. `id` is immutable. | Human-confirmed |
| A-06 | The JIRA item is of type Task (not Story). Its content is treated as the user story and requirements. | Analyst observation |

## 8. Dependencies

- Linked issues and dependencies: Not provided in JIRA.
- Technology dependencies from the NFRs: Python, FastAPI, SQLite (local, no external infrastructure).
- Other issues in project SCRUM (SCRUM-1 to SCRUM-4) are unrelated placeholders and are not dependencies.

## 9. Out of Scope

- Error handling beyond FR-007 (422 invalid status) and FR-008 (404 unknown id), for example validation of missing or empty title and description.
- Additional FRs or ACs for create, list, get and update beyond those in JIRA (see A-01).
- Changing a task's `id`.
- Authentication, authorization, pagination, filtering, sorting.
- External infrastructure, cloud deployment, microservices (NFR-004 and project scope).

## 10. Requirements Traceability

| JIRA Story | Requirement ID | Acceptance Criteria | Description |
|------------|----------------|---------------------|-------------|
| SCRUM-5 | FR-005 | AC-001 | Delete a task by ID, returning 200 with a confirmation message |
| SCRUM-5 | FR-006 | AC-002 | System-assigned auto-incremented integer ID; sequential creates yield n and n+1 |
| SCRUM-5 | FR-007 | AC-003 | Status limited to todo / in_progress / done; invalid status returns 422 on POST/PATCH |
| SCRUM-5 | FR-008 | AC-004 | Unknown ID on GET/PATCH/DELETE returns 404 "Task with ID {id} does not exist" |

## 11. Clarification Summary

**Questions asked**

1. FR-001 to FR-004 and ACs for create, list, get and update are missing in JIRA. Should they be defined?
2. What are the success status codes and response shapes for each endpoint (JIRA specifies only DELETE)?
3. Which error cases are in scope, and how should status default and PATCH semantics work?

**Human responses and decisions**

1. Keep JIRA only. Keep FR-005 to FR-008 numbering and only the four explicit JIRA ACs. Do not invent extra FRs or ACs. The create, list, get and update endpoints stay documented in the endpoint table. The gap is noted as assumption A-01.
2. POST returns 201 and the task object. GET /tasks returns 200 and an array. GET /tasks/{id} returns 200 and the task. PATCH returns 200 and the updated task. DELETE returns 200 and `{"message": "Task with ID {id} deleted"}`.
3. Only FR-007 (422 invalid status) and FR-008 (404 unknown id) are in-scope error cases. `status` is optional on POST and defaults to `todo`. PATCH accepts any subset of title, description and status. `id` is immutable.

## 12. Approval Status

Status: APPROVED (human approval given in workflow session)

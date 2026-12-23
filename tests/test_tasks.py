"""Happy-path tests for the Task Management API (SCRUM-5)."""


def create(client, title="Buy milk", description="2 litres", **extra):
    payload = {"title": title, "description": description, **extra}
    return client.post("/tasks", json=payload)


# --- POST /tasks -----------------------------------------------------------


def test_create_task(client):
    response = create(client)

    assert response.status_code == 201
    body = response.json()
    assert isinstance(body["id"], int)
    assert body["title"] == "Buy milk"
    assert body["description"] == "2 litres"
    assert body["status"] == "todo"


def test_create_task_with_status(client):
    response = create(client, status="in_progress")

    assert response.status_code == 201
    assert response.json()["status"] == "in_progress"


# --- AC-002 / FR-006 -------------------------------------------------------


def test_sequential_ids(client):
    first = create(client, title="First").json()
    second = create(client, title="Second").json()

    assert second["id"] == first["id"] + 1


# --- GET /tasks, GET /tasks/{id} ------------------------------------------


def test_list_tasks(client):
    first = create(client, title="First").json()
    second = create(client, title="Second").json()

    response = client.get("/tasks")

    assert response.status_code == 200
    assert response.json() == [first, second]


def test_get_task(client):
    created = create(client).json()

    response = client.get(f"/tasks/{created['id']}")

    assert response.status_code == 200
    assert response.json() == created


# --- PATCH /tasks/{id} -----------------------------------------------------


def test_patch_subset(client):
    created = create(client).json()

    response = client.patch(f"/tasks/{created['id']}", json={"status": "done"})

    assert response.status_code == 200
    assert response.json() == {**created, "status": "done"}


# --- AC-001 / FR-005 -------------------------------------------------------


def test_delete_task(client):
    created = create(client).json()
    task_id = created["id"]

    response = client.delete(f"/tasks/{task_id}")

    assert response.status_code == 200
    assert response.json() == {"message": f"Task with ID {task_id} deleted"}
    assert client.get(f"/tasks/{task_id}").status_code == 404


# --- AC-003 / FR-007 -------------------------------------------------------


def test_invalid_status_post(client):
    response = create(client, status="invalid")

    assert response.status_code == 422


def test_invalid_status_patch(client):
    created = create(client).json()

    response = client.patch(f"/tasks/{created['id']}", json={"status": "invalid"})

    assert response.status_code == 422


# --- AC-004 / FR-008 -------------------------------------------------------

NOT_FOUND_BODY = {"message": "Task with ID 99 does not exist"}


def test_unknown_id_get(client):
    response = client.get("/tasks/99")

    assert response.status_code == 404
    assert response.json() == NOT_FOUND_BODY


def test_unknown_id_patch(client):
    response = client.patch("/tasks/99", json={"title": "New title"})

    assert response.status_code == 404
    assert response.json() == NOT_FOUND_BODY


def test_unknown_id_delete(client):
    response = client.delete("/tasks/99")

    assert response.status_code == 404
    assert response.json() == NOT_FOUND_BODY

import pytest

from tests.helpers import auth_header, create_task, register_and_login


def test_create_task(client):
    token = register_and_login(client)
    response = create_task(
        client,
        token,
        title="  Ship API  ",
        description="  First version  ",
        priority="high",
        status="in_progress",
        due_date="2026-12-01T15:00:00Z",
    )
    body = response.json()
    assert response.status_code == 201
    assert body["title"] == "Ship API"
    assert body["description"] == "First version"
    assert body["priority"] == "high"
    assert body["status"] == "in_progress"
    assert body["due_date"].startswith("2026-12-01T15:00:00")
    assert body["owner_id"] >= 1
    assert body["completed_at"] is None


def test_create_task_defaults(client):
    token = register_and_login(client)
    body = create_task(client, token, title="Inbox").json()
    assert body["status"] == "pending"
    assert body["priority"] == "medium"
    assert body["description"] is None


def test_list_tasks_empty(client):
    token = register_and_login(client)
    response = client.get("/api/v1/tasks", headers=auth_header(token))
    assert response.status_code == 200
    assert response.json() == {"items": [], "total": 0, "page": 1, "page_size": 20, "pages": 0}


def test_list_returns_only_the_current_users_tasks(client):
    ada = register_and_login(client, "ada@example.com")
    grace = register_and_login(client, "grace@example.com", full_name="Grace Hopper")
    create_task(client, ada, title="Ada task")
    create_task(client, grace, title="Grace task")
    response = client.get("/api/v1/tasks", headers=auth_header(ada))
    titles = [item["title"] for item in response.json()["items"]]
    assert titles == ["Ada task"]


@pytest.mark.parametrize("status", ["pending", "in_progress", "completed"])
def test_filter_by_status(client, status):
    token = register_and_login(client)
    for value in ("pending", "in_progress", "completed"):
        create_task(client, token, title=value, status=value)
    response = client.get(f"/api/v1/tasks?status={status}", headers=auth_header(token))
    items = response.json()["items"]
    assert response.status_code == 200
    assert len(items) == 1
    assert items[0]["status"] == status


def test_filter_with_no_matches_returns_an_empty_page(client):
    token = register_and_login(client)
    create_task(client, token, title="Still open", status="pending")
    response = client.get("/api/v1/tasks?status=completed", headers=auth_header(token))
    assert response.status_code == 200
    assert response.json()["items"] == []
    assert response.json()["total"] == 0


def test_pagination_metadata_and_pages(client):
    token = register_and_login(client)
    for number in range(1, 6):
        create_task(client, token, title=f"task-{number}")
    response = client.get(
        "/api/v1/tasks?page=2&page_size=2&sort_by=created_at&order=asc",
        headers=auth_header(token),
    )
    body = response.json()
    assert response.status_code == 200
    assert body["total"] == 5
    assert body["page"] == 2
    assert body["page_size"] == 2
    assert body["pages"] == 3
    assert [item["title"] for item in body["items"]] == ["task-3", "task-4"]


def test_pagination_past_the_end_is_empty(client):
    token = register_and_login(client)
    create_task(client, token, title="only")
    response = client.get("/api/v1/tasks?page=9", headers=auth_header(token))
    body = response.json()
    assert response.status_code == 200
    assert body["items"] == []
    assert body["total"] == 1
    assert body["pages"] == 1


def test_sort_by_title_ascending(client):
    token = register_and_login(client)
    for title in ("c", "a", "b"):
        create_task(client, token, title=title)
    response = client.get("/api/v1/tasks?sort_by=title&order=asc", headers=auth_header(token))
    assert [item["title"] for item in response.json()["items"]] == ["a", "b", "c"]


def test_sort_by_created_at_descending(client):
    token = register_and_login(client)
    for title in ("first", "second", "third"):
        create_task(client, token, title=title)
    response = client.get(
        "/api/v1/tasks?sort_by=created_at&order=desc",
        headers=auth_header(token),
    )
    assert [item["title"] for item in response.json()["items"]] == ["third", "second", "first"]


def test_sort_by_priority_descending(client):
    token = register_and_login(client)
    create_task(client, token, title="low", priority="low")
    create_task(client, token, title="high", priority="high")
    create_task(client, token, title="medium", priority="medium")
    response = client.get("/api/v1/tasks?sort_by=priority&order=desc", headers=auth_header(token))
    assert [item["title"] for item in response.json()["items"]] == ["high", "medium", "low"]


def test_get_task(client):
    token = register_and_login(client)
    created = create_task(client, token, title="Read me").json()
    response = client.get(f"/api/v1/tasks/{created['id']}", headers=auth_header(token))
    assert response.status_code == 200
    assert response.json()["title"] == "Read me"


def test_get_missing_task(client):
    token = register_and_login(client)
    response = client.get("/api/v1/tasks/999", headers=auth_header(token))
    assert response.status_code == 404
    assert response.json()["detail"] == "Task not found"


def test_update_task(client):
    token = register_and_login(client)
    created = create_task(client, token, title="Draft", description="Old", priority="low").json()
    response = client.patch(
        f"/api/v1/tasks/{created['id']}",
        json={"title": "Final", "priority": "high"},
        headers=auth_header(token),
    )
    body = response.json()
    assert response.status_code == 200
    assert body["title"] == "Final"
    assert body["priority"] == "high"
    assert body["description"] == "Old"
    assert body["status"] == "pending"


def test_update_status_to_completed_sets_timestamp(client):
    token = register_and_login(client)
    created = create_task(client, token, title="Finish").json()
    response = client.patch(
        f"/api/v1/tasks/{created['id']}",
        json={"status": "completed"},
        headers=auth_header(token),
    )
    body = response.json()
    assert body["status"] == "completed"
    assert body["completed_at"] is not None


def test_update_status_away_from_completed_clears_timestamp(client):
    token = register_and_login(client)
    created = create_task(client, token, title="Reopen", status="completed").json()
    assert created["completed_at"] is not None
    response = client.patch(
        f"/api/v1/tasks/{created['id']}",
        json={"status": "pending"},
        headers=auth_header(token),
    )
    assert response.json()["status"] == "pending"
    assert response.json()["completed_at"] is None


def test_update_empty_body(client):
    token = register_and_login(client)
    created = create_task(client, token, title="Keep").json()
    response = client.patch(f"/api/v1/tasks/{created['id']}", json={}, headers=auth_header(token))
    assert response.status_code == 422


def test_delete_task(client):
    token = register_and_login(client)
    created = create_task(client, token, title="Gone").json()
    deleted = client.delete(f"/api/v1/tasks/{created['id']}", headers=auth_header(token))
    assert deleted.status_code == 204
    assert deleted.content == b""
    missing = client.get(f"/api/v1/tasks/{created['id']}", headers=auth_header(token))
    assert missing.status_code == 404


def test_delete_missing_task(client):
    token = register_and_login(client)
    response = client.delete("/api/v1/tasks/999", headers=auth_header(token))
    assert response.status_code == 404


def test_complete_task(client):
    token = register_and_login(client)
    created = create_task(client, token, title="Done").json()
    response = client.post(f"/api/v1/tasks/{created['id']}/complete", headers=auth_header(token))
    body = response.json()
    assert response.status_code == 200
    assert body["status"] == "completed"
    assert body["completed_at"] is not None


def test_complete_is_idempotent(client):
    token = register_and_login(client)
    created = create_task(client, token, title="Done").json()
    headers = auth_header(token)
    first = client.post(f"/api/v1/tasks/{created['id']}/complete", headers=headers).json()
    second = client.post(f"/api/v1/tasks/{created['id']}/complete", headers=headers).json()
    assert second["status"] == "completed"
    assert second["completed_at"] == first["completed_at"]


def test_blank_description_is_stored_as_null(client):
    token = register_and_login(client)
    response = create_task(client, token, title="Notes", description="   ")
    assert response.status_code == 201
    assert response.json()["description"] is None

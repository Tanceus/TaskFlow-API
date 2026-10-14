import pytest

from tests.helpers import auth_header, create_task, register_and_login


@pytest.mark.parametrize(
    ("method", "path"),
    [
        ("get", "/api/v1/tasks"),
        ("post", "/api/v1/tasks"),
        ("get", "/api/v1/tasks/1"),
        ("patch", "/api/v1/tasks/1"),
        ("delete", "/api/v1/tasks/1"),
        ("post", "/api/v1/tasks/1/complete"),
        ("get", "/api/v1/auth/me"),
    ],
)
def test_protected_routes_require_a_token(client, method, path):
    kwargs = {}
    if method in {"post", "patch"}:
        kwargs["json"] = {"title": "Nope"}
    response = getattr(client, method)(path, **kwargs)
    assert response.status_code == 401
    assert response.json()["detail"] == "Not authenticated"


def test_cannot_read_another_users_task(client):
    owner = register_and_login(client, "ada@example.com")
    other = register_and_login(client, "grace@example.com", full_name="Grace Hopper")
    created = create_task(client, owner, title="Private").json()
    response = client.get(f"/api/v1/tasks/{created['id']}", headers=auth_header(other))
    assert response.status_code == 404
    assert response.json()["detail"] == "Task not found"


def test_cannot_update_another_users_task(client):
    owner = register_and_login(client, "ada@example.com")
    other = register_and_login(client, "grace@example.com", full_name="Grace Hopper")
    created = create_task(client, owner, title="Private").json()
    response = client.patch(
        f"/api/v1/tasks/{created['id']}",
        json={"title": "Hijacked"},
        headers=auth_header(other),
    )
    assert response.status_code == 404
    unchanged = client.get(f"/api/v1/tasks/{created['id']}", headers=auth_header(owner))
    assert unchanged.json()["title"] == "Private"


def test_cannot_delete_another_users_task(client):
    owner = register_and_login(client, "ada@example.com")
    other = register_and_login(client, "grace@example.com", full_name="Grace Hopper")
    created = create_task(client, owner, title="Private").json()
    response = client.delete(f"/api/v1/tasks/{created['id']}", headers=auth_header(other))
    assert response.status_code == 404
    still_there = client.get(f"/api/v1/tasks/{created['id']}", headers=auth_header(owner))
    assert still_there.status_code == 200


def test_cannot_complete_another_users_task(client):
    owner = register_and_login(client, "ada@example.com")
    other = register_and_login(client, "grace@example.com", full_name="Grace Hopper")
    created = create_task(client, owner, title="Private").json()
    response = client.post(f"/api/v1/tasks/{created['id']}/complete", headers=auth_header(other))
    assert response.status_code == 404
    original = client.get(f"/api/v1/tasks/{created['id']}", headers=auth_header(owner))
    assert original.json()["status"] == "pending"


def test_list_does_not_include_another_users_tasks(client):
    owner = register_and_login(client, "ada@example.com")
    other = register_and_login(client, "grace@example.com", full_name="Grace Hopper")
    create_task(client, owner, title="Mine")
    create_task(client, other, title="Theirs")
    response = client.get("/api/v1/tasks", headers=auth_header(other))
    titles = [item["title"] for item in response.json()["items"]]
    assert titles == ["Theirs"]

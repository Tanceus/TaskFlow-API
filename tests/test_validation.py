import pytest

from tests.helpers import auth_header, create_task, register_and_login


def test_title_is_required(client):
    token = register_and_login(client)
    response = client.post("/api/v1/tasks", json={}, headers=auth_header(token))
    assert response.status_code == 422
    assert any(error["field"] == "title" for error in response.json()["errors"])


def test_blank_title_is_rejected(client):
    token = register_and_login(client)
    response = create_task(client, token, title="   ")
    assert response.status_code == 422


def test_title_too_long(client):
    token = register_and_login(client)
    response = create_task(client, token, title="a" * 201)
    assert response.status_code == 422


def test_description_too_long(client):
    token = register_and_login(client)
    response = create_task(client, token, title="Notes", description="a" * 2001)
    assert response.status_code == 422


def test_invalid_status_on_create(client):
    token = register_and_login(client)
    response = create_task(client, token, title="Bad", status="archived")
    assert response.status_code == 422


def test_invalid_priority(client):
    token = register_and_login(client)
    response = create_task(client, token, title="Bad", priority="urgent")
    assert response.status_code == 422


def test_invalid_status_filter(client):
    token = register_and_login(client)
    response = client.get("/api/v1/tasks?status=archived", headers=auth_header(token))
    assert response.status_code == 422


def test_invalid_sort_field(client):
    token = register_and_login(client)
    response = client.get("/api/v1/tasks?sort_by=password", headers=auth_header(token))
    assert response.status_code == 422


def test_invalid_sort_order(client):
    token = register_and_login(client)
    response = client.get("/api/v1/tasks?order=sideways", headers=auth_header(token))
    assert response.status_code == 422


@pytest.mark.parametrize("query", ["page=0", "page=-1", "page_size=0", "page_size=101"])
def test_invalid_pagination(client, query):
    token = register_and_login(client)
    response = client.get(f"/api/v1/tasks?{query}", headers=auth_header(token))
    assert response.status_code == 422


def test_task_id_must_be_an_integer(client):
    token = register_and_login(client)
    response = client.get("/api/v1/tasks/abc", headers=auth_header(token))
    assert response.status_code == 422


def test_unknown_route_returns_404(client):
    response = client.get("/api/v1/does-not-exist")
    assert response.status_code == 404


@pytest.mark.parametrize("field", ["title", "status", "priority"])
def test_update_rejects_null_for_required_fields(client, field):
    token = register_and_login(client)
    created = create_task(client, token, title="Keep").json()
    response = client.patch(f"/api/v1/tasks/{created['id']}", json={field: None}, headers=auth_header(token))
    assert response.status_code == 422
    assert response.json()["errors"][0]["field"] == field


@pytest.mark.parametrize("field", ["description", "due_date"])
def test_update_can_clear_optional_fields(client, field):
    token = register_and_login(client)
    created = create_task(client, token, description="Old", due_date="2026-12-01T15:00:00Z").json()
    response = client.patch(f"/api/v1/tasks/{created['id']}", json={field: None}, headers=auth_header(token))
    assert response.status_code == 200
    assert response.json()[field] is None


def test_huge_page_number_is_rejected(client):
    token = register_and_login(client)
    response = client.get(f"/api/v1/tasks?page={10**19}", headers=auth_header(token))
    assert response.status_code == 422


@pytest.mark.parametrize(
    ("method", "suffix"), [("get", ""), ("patch", ""), ("delete", ""), ("post", "/complete")]
)
def test_huge_task_id_is_rejected(client, method, suffix):
    token = register_and_login(client)
    body = {"json": {"title": "x"}} if method == "patch" else {}
    response = client.request(method, f"/api/v1/tasks/{2**63}{suffix}", headers=auth_header(token), **body)
    assert response.status_code == 422


@pytest.mark.parametrize("field", ["title", "description"])
def test_nul_characters_in_a_task_are_rejected(client, field):
    token = register_and_login(client)
    created = create_task(client, token).json()
    bad = {field: "a\x00b"}
    patched = client.patch(f"/api/v1/tasks/{created['id']}", json=bad, headers=auth_header(token))
    assert create_task(client, token, **bad).status_code == 422
    assert patched.status_code == 422


@pytest.mark.parametrize("field", ["full_name", "password"])
def test_nul_characters_in_registration_are_rejected(client, field):
    body = {"email": "ada@example.com", "password": "password123", "full_name": "Ada"}
    body[field] = "abc\x00def123"
    assert client.post("/api/v1/auth/register", json=body).status_code == 422

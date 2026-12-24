from sqlalchemy import event

from app.config import get_settings
from tests.helpers import auth_header, create_task, register_and_login


def _task_statements(engine):
    statements: list[str] = []

    def before(conn, cursor, statement, parameters, context, executemany):  # noqa: ARG001
        if "tasks" in statement.lower():
            statements.append(statement)

    event.listen(engine, "before_cursor_execute", before)
    return statements, before


def test_second_list_does_not_query_tasks(client):
    token = register_and_login(client)
    headers = auth_header(token)
    create_task(client, token, title="Cached")
    first = client.get("/api/v1/tasks", headers=headers)
    assert first.status_code == 200

    statements, listener = _task_statements(client.app.state.engine)
    try:
        second = client.get("/api/v1/tasks", headers=headers)
    finally:
        event.remove(client.app.state.engine, "before_cursor_execute", listener)

    assert second.status_code == 200
    assert second.json()["total"] == 1
    assert statements == []


def test_cache_write_uses_configured_ttl(client):
    token = register_and_login(client)
    client.get("/api/v1/tasks", headers=auth_header(token))
    fake = client.app.state.fake_redis
    cache_ttls = [ttl for key, ttl in fake.ttls.items() if key.startswith("taskflow:tasks:")]
    assert cache_ttls
    assert cache_ttls == [get_settings().cache_ttl_seconds]


def test_create_invalidates_the_list_cache(client):
    token = register_and_login(client)
    headers = auth_header(token)
    create_task(client, token, title="One")
    client.get("/api/v1/tasks", headers=headers)
    assert any(key.startswith("taskflow:tasks:") for key in client.app.state.fake_redis.store)
    create_task(client, token, title="Two")
    assert not any(key.startswith("taskflow:tasks:") for key in client.app.state.fake_redis.store)
    listed = client.get("/api/v1/tasks", headers=headers)
    assert listed.json()["total"] == 2


def test_update_invalidates_the_list_cache(client):
    token = register_and_login(client)
    headers = auth_header(token)
    created = create_task(client, token, title="Old").json()
    client.get("/api/v1/tasks", headers=headers)
    updated = client.patch(
        f"/api/v1/tasks/{created['id']}",
        json={"title": "New"},
        headers=headers,
    )
    assert updated.status_code == 200
    listed = client.get("/api/v1/tasks", headers=headers)
    assert listed.json()["items"][0]["title"] == "New"


def test_delete_invalidates_the_list_cache(client):
    token = register_and_login(client)
    headers = auth_header(token)
    created = create_task(client, token, title="Gone").json()
    client.get("/api/v1/tasks", headers=headers)
    deleted = client.delete(f"/api/v1/tasks/{created['id']}", headers=headers)
    assert deleted.status_code == 204
    listed = client.get("/api/v1/tasks", headers=headers)
    assert listed.json()["total"] == 0


def test_complete_invalidates_the_list_cache(client):
    token = register_and_login(client)
    headers = auth_header(token)
    created = create_task(client, token, title="Finish").json()
    client.get("/api/v1/tasks", headers=headers)
    client.post(f"/api/v1/tasks/{created['id']}/complete", headers=headers)
    listed = client.get("/api/v1/tasks?status=completed", headers=headers)
    assert listed.json()["total"] == 1
    assert listed.json()["items"][0]["status"] == "completed"


def test_list_works_when_redis_reads_fail(client):
    token = register_and_login(client)
    create_task(client, token, title="Still here")
    client.app.state.fake_redis.fail_methods.add("get")
    response = client.get("/api/v1/tasks", headers=auth_header(token))
    assert response.status_code == 200
    assert response.json()["total"] == 1


def test_list_works_when_redis_writes_fail(client):
    token = register_and_login(client)
    create_task(client, token, title="Still here")
    client.app.state.fake_redis.fail_methods.add("setex")
    response = client.get("/api/v1/tasks", headers=auth_header(token))
    assert response.status_code == 200
    assert response.json()["items"][0]["title"] == "Still here"


def test_failed_invalidation_can_serve_a_stale_list_until_ttl(client):
    token = register_and_login(client)
    headers = auth_header(token)
    created = create_task(client, token, title="Old").json()
    client.get("/api/v1/tasks", headers=headers)
    client.app.state.fake_redis.fail_methods.add("scan_iter")
    updated = client.patch(
        f"/api/v1/tasks/{created['id']}",
        json={"title": "New"},
        headers=headers,
    )
    assert updated.json()["title"] == "New"
    listed = client.get("/api/v1/tasks", headers=headers)
    assert listed.json()["items"][0]["title"] == "Old"


def test_users_do_not_share_cache_entries(client):
    ada = register_and_login(client, "ada@example.com")
    grace = register_and_login(client, "grace@example.com", full_name="Grace Hopper")
    create_task(client, ada, title="Ada task")
    create_task(client, grace, title="Grace task")
    ada_list = client.get("/api/v1/tasks", headers=auth_header(ada)).json()
    grace_list = client.get("/api/v1/tasks", headers=auth_header(grace)).json()
    ada_again = client.get("/api/v1/tasks", headers=auth_header(ada)).json()
    assert [item["title"] for item in ada_list["items"]] == ["Ada task"]
    assert [item["title"] for item in grace_list["items"]] == ["Grace task"]
    assert [item["title"] for item in ada_again["items"]] == ["Ada task"]


def test_different_page_sizes_do_not_share_a_cache_entry(client):
    token = register_and_login(client)
    headers = auth_header(token)
    for number in range(1, 4):
        create_task(client, token, title=f"task-{number}")
    first = client.get("/api/v1/tasks?page_size=1&sort_by=created_at&order=asc", headers=headers)
    second = client.get("/api/v1/tasks?page_size=2&sort_by=created_at&order=asc", headers=headers)
    assert len(first.json()["items"]) == 1
    assert len(second.json()["items"]) == 2


def test_cache_entry_with_the_wrong_shape_is_ignored(client):
    token = register_and_login(client)
    create_task(client, token, title="Real")
    client.get("/api/v1/tasks", headers=auth_header(token))
    store = client.app.state.fake_redis.store
    key = next(key for key in store if key.startswith("taskflow:tasks:"))
    store[key] = '{"items": 1}'
    response = client.get("/api/v1/tasks", headers=auth_header(token))
    assert response.status_code == 200
    assert response.json()["items"][0]["title"] == "Real"

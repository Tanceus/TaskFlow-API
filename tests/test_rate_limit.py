from app.config import get_settings
from tests.helpers import auth_header, register_and_login


def test_auth_rate_limit_blocks_repeated_logins(client):
    settings = get_settings()
    settings.rate_limit_enabled = True
    settings.auth_rate_limit_requests = 3
    payload = {"email": "ada@example.com", "password": "password123"}
    for _ in range(3):
        response = client.post("/api/v1/auth/login", json=payload)
        assert response.status_code == 401
    blocked = client.post("/api/v1/auth/login", json=payload)
    assert blocked.status_code == 429
    assert blocked.json()["detail"] == "Rate limit exceeded"
    assert blocked.headers["retry-after"] == "60"


def test_auth_rate_limit_falls_back_to_memory_when_redis_fails(client):
    settings = get_settings()
    settings.rate_limit_enabled = True
    settings.auth_rate_limit_requests = 2
    client.app.state.fake_redis.fail_methods.update({"incr", "expire", "ttl"})
    payload = {"email": "ada@example.com", "password": "password123"}
    assert client.post("/api/v1/auth/login", json=payload).status_code == 401
    assert client.post("/api/v1/auth/login", json=payload).status_code == 401
    assert client.post("/api/v1/auth/login", json=payload).status_code == 429


def test_api_rate_limit_blocks_task_reads(client):
    token = register_and_login(client)
    settings = get_settings()
    settings.rate_limit_enabled = True
    settings.rate_limit_requests = 2
    headers = auth_header(token)
    assert client.get("/api/v1/tasks", headers=headers).status_code == 200
    assert client.get("/api/v1/tasks", headers=headers).status_code == 200
    blocked = client.get("/api/v1/tasks", headers=headers)
    assert blocked.status_code == 429


def test_health_is_not_rate_limited(client):
    settings = get_settings()
    settings.rate_limit_enabled = True
    settings.rate_limit_requests = 1
    assert client.get("/health").status_code == 200
    assert client.get("/health").status_code == 200

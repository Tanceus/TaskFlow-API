import pytest
import redis

from app.config import get_settings
from app.services.cache import CacheService, connect_redis
from tests.fakes import FakeRedis
from tests.helpers import auth_header, create_task, register_and_login


class FlakyRedis(FakeRedis):
    """Counts every call, and fails all of them while `down` is set."""

    def __init__(self) -> None:
        super().__init__()
        self.down = False
        self.calls = 0

    def _check(self, method: str) -> None:
        self.calls += 1
        if self.down:
            raise redis.ConnectionError("redis is down")


@pytest.fixture
def flaky(monkeypatch):
    fake = FlakyRedis()
    monkeypatch.setattr(redis.Redis, "from_url", lambda *args, **kwargs: fake)
    return fake


def test_a_request_tries_a_dead_redis_only_once(client, flaky):
    token = register_and_login(client)
    create_task(client, token, title="Still here")
    guarded = connect_redis("redis://ignored")
    client.app.state.redis = guarded
    client.app.state.cache = CacheService(guarded, ttl_seconds=30)
    get_settings().rate_limit_enabled = True
    flaky.down = True
    flaky.calls = 0

    first = client.get("/api/v1/tasks", headers=auth_header(token))
    second = client.get("/api/v1/tasks", headers=auth_header(token))

    assert first.status_code == second.status_code == 200
    assert second.json()["total"] == 1
    assert flaky.calls == 1


def test_redis_is_used_again_after_being_down_at_startup(flaky, monkeypatch):
    now = [1000.0]
    monkeypatch.setattr("time.monotonic", lambda: now[0])
    flaky.down = True
    client = connect_redis("redis://ignored")
    assert client is not None

    flaky.down = False
    with pytest.raises(redis.ConnectionError):
        client.ping()
    now[0] += 31
    assert client.ping() is True
    assert client.ping() is True


def test_command_errors_do_not_pause_redis(flaky, monkeypatch):
    client = connect_redis("redis://ignored")

    def bad_command(key):
        raise redis.ResponseError("wrong type")

    monkeypatch.setattr(flaky, "get", bad_command)
    with pytest.raises(redis.ResponseError):
        client.get("key")
    assert client.ping() is True

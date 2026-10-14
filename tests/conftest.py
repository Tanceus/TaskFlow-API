import os

os.environ["ENVIRONMENT"] = "test"
os.environ["DATABASE_URL"] = os.environ.get("TASKFLOW_TEST_DATABASE_URL", "sqlite://")
os.environ["JWT_SECRET"] = "test-secret-key-for-taskflow-suite"
os.environ["RATE_LIMIT_ENABLED"] = "false"
os.environ["REDIS_URL"] = "redis://localhost:6399/0"
os.environ["CACHE_TTL_SECONDS"] = "30"

import pytest
from fastapi.testclient import TestClient

from app.config import get_settings
from app.database import Base
from app.main import app
from app.services.cache import CacheService
from app.services.rate_limiter import RateLimiter
from tests.fakes import FakeRedis


@pytest.fixture
def client():
    settings = get_settings()
    settings.rate_limit_enabled = False
    settings.rate_limit_requests = 100
    settings.auth_rate_limit_requests = 10
    settings.rate_limit_window_seconds = 60
    settings.auth_rate_limit_window_seconds = 60
    with TestClient(app) as test_client:
        Base.metadata.drop_all(bind=app.state.engine)
        Base.metadata.create_all(bind=app.state.engine)
        fake = FakeRedis()
        app.state.redis = fake
        app.state.fake_redis = fake
        app.state.cache = CacheService(fake, ttl_seconds=settings.cache_ttl_seconds)
        app.state.rate_limiter = RateLimiter()
        yield test_client
        Base.metadata.drop_all(bind=app.state.engine)

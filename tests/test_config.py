import pytest

from app.config import Settings, assert_runtime_safety


def test_production_rejects_the_placeholder_secret():
    settings = Settings(
        environment="production",
        jwt_secret="change-me-to-a-long-random-string",
        database_url="sqlite://",
    )
    with pytest.raises(RuntimeError):
        assert_runtime_safety(settings)


def test_production_rejects_a_short_secret():
    settings = Settings(
        environment="production",
        jwt_secret="short-but-not-placeholder",
        database_url="sqlite://",
    )
    with pytest.raises(RuntimeError):
        assert_runtime_safety(settings)


def test_production_accepts_a_long_secret():
    settings = Settings(environment="production", jwt_secret="x" * 48, database_url="sqlite://")
    assert_runtime_safety(settings)


def test_unsupported_jwt_algorithm_is_rejected():
    settings = Settings(
        environment="test",
        jwt_secret="x" * 48,
        jwt_algorithm="none",
        database_url="sqlite://",
    )
    with pytest.raises(RuntimeError):
        assert_runtime_safety(settings)

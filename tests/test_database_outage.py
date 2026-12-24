import pytest

from app.database import make_engine, make_session_factory
from tests.helpers import auth_header, login, register, register_and_login


@pytest.fixture
def broken_database(client, tmp_path):
    token = register_and_login(client)
    engine = make_engine(f"sqlite:///{tmp_path.as_posix()}/missing/taskflow.db")
    client.app.state.session_factory = make_session_factory(engine)
    yield token
    engine.dispose()


def test_routes_return_503_when_the_database_is_down(client, broken_database):
    responses = [
        client.get("/api/v1/tasks", headers=auth_header(broken_database)),
        login(client, "ada@example.com"),
        register(client, "grace@example.com"),
    ]
    assert [response.status_code for response in responses] == [503, 503, 503]
    assert responses[0].json() == {"detail": "Database is unavailable"}


def test_health_returns_503_when_the_database_is_down(client, broken_database):
    response = client.get("/health")
    assert response.status_code == 503
    assert response.json()["database"] == "down"

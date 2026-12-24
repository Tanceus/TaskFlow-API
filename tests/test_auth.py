from datetime import timedelta

import pytest

from sqlalchemy import delete

from app.config import get_settings
from app.models.user import User
from app.services import auth_service
from app.utils.security import create_access_token, verify_password
from tests.helpers import auth_header, login, register, register_and_login


def test_register_success(client):
    response = register(client, "Ada@Example.com", full_name="  Ada Lovelace  ")
    body = response.json()
    assert response.status_code == 201
    assert body["email"] == "ada@example.com"
    assert body["full_name"] == "Ada Lovelace"
    assert "password" not in body
    assert "hashed_password" not in body
    assert body["id"] >= 1

    session = client.app.state.session_factory()
    user = session.get(User, body["id"])
    assert user.hashed_password != "password123"
    assert user.hashed_password.startswith("$2")
    session.close()


def test_register_duplicate_email(client):
    register(client, "ada@example.com")
    again = register(client, "ada@example.com")
    assert again.status_code == 409
    assert again.json()["detail"] == "Email already registered"


def test_register_duplicate_email_is_case_insensitive(client):
    register(client, "ada@example.com")
    again = register(client, "ADA@example.com")
    assert again.status_code == 409


def test_register_invalid_email(client):
    response = register(client, "not-an-email")
    assert response.status_code == 422
    assert response.json()["detail"] == "Validation error"


def test_register_short_password(client):
    response = register(client, "ada@example.com", password="abc123")
    assert response.status_code == 422


def test_register_password_must_include_a_letter_and_number(client):
    letters = register(client, "ada@example.com", password="longpassword")
    digits = register(client, "ada@example.com", password="12345678")
    assert letters.status_code == 422
    assert digits.status_code == 422


def test_register_blank_name(client):
    response = register(client, "ada@example.com", full_name="   ")
    assert response.status_code == 422


def test_register_missing_password(client):
    response = client.post(
        "/api/v1/auth/register",
        json={"email": "ada@example.com", "full_name": "Ada"},
    )
    assert response.status_code == 422
    assert any(error["field"] == "password" for error in response.json()["errors"])


def test_login_success(client):
    register(client, "ada@example.com")
    response = login(client, "ada@example.com")
    body = response.json()
    assert response.status_code == 200
    assert body["token_type"] == "bearer"
    assert body["access_token"]
    assert response.headers["cache-control"] == "no-store"


def test_login_errors_do_not_reveal_which_field_was_wrong(client):
    register(client, "ada@example.com")
    wrong_password = login(client, "ada@example.com", "wrongpass1")
    unknown = login(client, "missing@example.com", "wrongpass1")
    assert wrong_password.status_code == 401
    assert unknown.status_code == 401
    assert wrong_password.json()["detail"] == unknown.json()["detail"] == "Invalid email or password"


def test_login_is_case_insensitive(client):
    register(client, "ada@example.com")
    response = login(client, "Ada@Example.com")
    assert response.status_code == 200


def test_me_returns_current_user(client):
    token = register_and_login(client, "ada@example.com", full_name="Ada Lovelace")
    response = client.get("/api/v1/auth/me", headers=auth_header(token))
    assert response.status_code == 200
    assert response.json()["email"] == "ada@example.com"
    assert response.json()["full_name"] == "Ada Lovelace"


@pytest.mark.parametrize(
    "header",
    [
        None,
        {"Authorization": "Bearer not-a-token"},
        {"Authorization": "Basic abcdef"},
        {"Authorization": "Bearer"},
    ],
)
def test_me_rejects_missing_or_invalid_credentials(client, header):
    response = client.get("/api/v1/auth/me", headers=header)
    assert response.status_code == 401


def test_me_rejects_expired_token(client):
    register(client, "ada@example.com")
    settings = get_settings()
    token = create_access_token(
        subject="1",
        secret=settings.jwt_secret,
        algorithm=settings.jwt_algorithm,
        expires_delta=timedelta(seconds=-30),
    )
    response = client.get("/api/v1/auth/me", headers=auth_header(token))
    assert response.status_code == 401
    assert response.json()["detail"] == "Invalid or expired token"


def test_me_rejects_token_for_removed_user(client):
    token = register_and_login(client)
    session = client.app.state.session_factory()
    session.execute(delete(User))
    session.commit()
    session.close()
    response = client.get("/api/v1/auth/me", headers=auth_header(token))
    assert response.status_code == 401


@pytest.mark.parametrize("email", ["ada@example.com", "missing@example.com"])
def test_failed_login_always_does_one_password_check(client, monkeypatch, email):
    register(client, "ada@example.com")
    costs = []

    def spy(password, hashed_password):
        costs.append(hashed_password.split("$")[2])
        return verify_password(password, hashed_password)

    monkeypatch.setattr(auth_service, "verify_password", spy)
    assert login(client, email, "wrongpass1").status_code == 401
    assert costs == ["04"]


def test_register_rejects_a_password_over_72_bytes(client):
    response = register(client, "ada@example.com", password="é" * 71 + "1")
    assert response.status_code == 422
    assert response.json()["errors"][0]["field"] == "password"


def test_register_accepts_a_password_of_exactly_72_bytes(client):
    password = "é" * 35 + "a1"
    assert register(client, "ada@example.com", password=password).status_code == 201
    assert login(client, "ada@example.com", password).status_code == 200

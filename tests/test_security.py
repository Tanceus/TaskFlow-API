from datetime import timedelta

import jwt
import pytest

from app.config import get_settings
from app.utils.security import create_access_token, decode_access_token, hash_password, verify_password


def test_hash_password_verifies_and_is_not_plaintext():
    hashed = hash_password("password123")
    assert hashed != "password123"
    assert hashed.startswith("$2")
    assert verify_password("password123", hashed)
    assert not verify_password("password124", hashed)


def test_verify_password_rejects_a_corrupt_hash():
    assert verify_password("password123", "not-a-hash") is False


def test_access_token_round_trip():
    settings = get_settings()
    token = create_access_token(
        subject="7",
        secret=settings.jwt_secret,
        algorithm=settings.jwt_algorithm,
        expires_delta=timedelta(minutes=5),
    )
    payload = decode_access_token(token, settings.jwt_secret, settings.jwt_algorithm)
    assert payload["sub"] == "7"
    assert payload["type"] == "access"


def test_access_token_rejects_the_wrong_secret():
    settings = get_settings()
    token = create_access_token(
        subject="7",
        secret=settings.jwt_secret,
        algorithm=settings.jwt_algorithm,
        expires_delta=timedelta(minutes=5),
    )
    with pytest.raises(jwt.PyJWTError):
        decode_access_token(token, "a-different-secret-value-32chars", settings.jwt_algorithm)

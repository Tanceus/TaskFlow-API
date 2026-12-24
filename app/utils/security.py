from datetime import datetime, timedelta, timezone
from functools import lru_cache

import bcrypt
import jwt

from app.config import get_settings


def hash_password(password: str) -> str:
    # Tests create many users. A lower cost keeps the suite fast.
    # Development and production keep the library default of 12.
    rounds = 4 if get_settings().environment == "test" else 12
    hashed = bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt(rounds=rounds))
    return hashed.decode("utf-8")


@lru_cache
def dummy_password_hash() -> str:
    """A hash with the normal cost, checked when a login email does not exist."""
    return hash_password("not-a-real-password")


def verify_password(password: str, hashed_password: str) -> bool:
    try:
        return bcrypt.checkpw(password.encode("utf-8"), hashed_password.encode("utf-8"))
    except ValueError:
        return False


def create_access_token(
    *,
    subject: str,
    secret: str,
    algorithm: str,
    expires_delta: timedelta,
) -> str:
    now = datetime.now(timezone.utc)
    payload = {
        "sub": subject,
        "type": "access",
        "iat": now,
        "exp": now + expires_delta,
    }
    token = jwt.encode(payload, secret, algorithm=algorithm)
    if isinstance(token, bytes):
        return token.decode("utf-8")
    return token


def decode_access_token(token: str, secret: str, algorithm: str) -> dict:
    payload = jwt.decode(token, secret, algorithms=[algorithm])
    if payload.get("type") != "access" or payload.get("sub") is None:
        raise jwt.InvalidTokenError("Invalid token payload")
    return payload

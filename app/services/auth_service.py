from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.exceptions import ConflictError, UnauthorizedError
from app.models.user import User
from app.schemas.auth import RegisterRequest
from app.utils.security import dummy_password_hash, hash_password, verify_password
from app.utils.time import utcnow


def register_user(db: Session, data: RegisterRequest) -> User:
    existing = db.scalar(select(User).where(User.email == data.email))
    if existing is not None:
        raise ConflictError("Email already registered")

    now = utcnow()
    user = User(
        email=str(data.email),
        full_name=data.full_name,
        hashed_password=hash_password(data.password),
        created_at=now,
        updated_at=now,
    )
    db.add(user)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise ConflictError("Email already registered") from None
    db.refresh(user)
    return user


def authenticate_user(db: Session, email: str, password: str) -> User:
    user = db.scalar(select(User).where(User.email == email.strip().lower()))
    # Always run bcrypt, so response time does not reveal whether the email exists.
    hashed_password = user.hashed_password if user is not None else dummy_password_hash()
    password_ok = verify_password(password, hashed_password)
    if user is None or not password_ok:
        raise UnauthorizedError("Invalid email or password")
    return user

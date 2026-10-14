from datetime import timedelta

from fastapi import APIRouter, Depends, Response
from sqlalchemy.orm import Session

from app.config import Settings, get_settings
from app.dependencies.auth import get_current_user
from app.dependencies.database import get_db
from app.dependencies.rate_limit import enforce_auth_rate_limit, enforce_rate_limit
from app.models.user import User
from app.schemas.auth import LoginRequest, RegisterRequest, Token, UserRead
from app.services import auth_service
from app.utils.security import create_access_token

router = APIRouter(
    prefix="/auth",
    tags=["Authentication"],
    dependencies=[Depends(enforce_rate_limit)],
)


@router.post("/register", response_model=UserRead, status_code=201)
def register(
    payload: RegisterRequest,
    db: Session = Depends(get_db),
    _: None = Depends(enforce_auth_rate_limit),
) -> User:
    return auth_service.register_user(db, payload)


@router.post("/login", response_model=Token)
def login(
    payload: LoginRequest,
    response: Response,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
    _: None = Depends(enforce_auth_rate_limit),
) -> Token:
    user = auth_service.authenticate_user(db, payload.email, payload.password)
    token = create_access_token(
        subject=str(user.id),
        secret=settings.jwt_secret,
        algorithm=settings.jwt_algorithm,
        expires_delta=timedelta(minutes=settings.access_token_expire_minutes),
    )
    response.headers["Cache-Control"] = "no-store"
    return Token(access_token=token)


@router.get("/me", response_model=UserRead)
def me(current_user: User = Depends(get_current_user)) -> User:
    return current_user
